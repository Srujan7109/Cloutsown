"""Dashboard API tests; all stations and model calls are mocked."""

import json
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from api import main
from stations.llm import _provider_error


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PROJECTS", tmp_path / "projects")
    main.PROJECTS.mkdir()
    monkeypatch.setattr(main, "SUGGESTIONS_PATH", tmp_path / "data" / "suggestions.json")
    main.JOB.update(state="idle", project=None, action=None, step=None, started_at=None,
                    finished_at=None, error=None, failed_station=None)
    for name in ("run_voice", "run_captions", "run_station", "approve_video_station"):
        if hasattr(main.controller, name):
            monkeypatch.setattr(main.controller, name, lambda *args, **kwargs: None)
    monkeypatch.setattr("stations.script.generator.generate_text", lambda *args, **kwargs: ("{}", "mock"))
    return TestClient(main.app)


def add_project(root: Path, name="sample", status="script_pending", *, final=False):
    folder = root / name
    folder.mkdir(parents=True)
    script = {"hook": "A quiet knock came from inside the wall", "narration": " ".join(["word"] * 105),
              "caption_text": "Caption", "hashtags": ["#story"], "genre": "Mystery", "idea": "A room calls",
              "status": status, "created_at": "2026-12-14T12:00:00+05:30", "provider": "gemini"}
    (folder / "script.json").write_text(json.dumps(script), encoding="utf-8")
    if final:
        (folder / "final.mp4").write_bytes(b"0123456789")
    return folder


def wait_job(client):
    for _ in range(100):
        result = client.get("/api/jobs/current").json()
        if result["state"] != "running":
            return result
        time.sleep(0.01)
    raise AssertionError("background job did not finish")


def test_list_and_detail(client):
    add_project(main.PROJECTS, "first")
    later = add_project(main.PROJECTS, "later")
    newer = json.loads((later / "script.json").read_text())
    newer["created_at"] = "2026-12-15T12:00:00+05:30"
    (later / "script.json").write_text(json.dumps(newer))
    response = client.get("/api/projects")
    assert [item["id"] for item in response.json()] == ["later", "first"]
    detail = client.get("/api/projects/first").json()
    assert detail["script"]["hook"].startswith("A quiet")
    assert "script.json" in detail["files"]


def test_invalid_project_is_listed_last_and_detail_is_200(client):
    valid = add_project(main.PROJECTS, "valid")
    invalid = main.PROJECTS / "broken"
    invalid.mkdir()
    response = client.get("/api/projects")
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == ["valid", "broken"]
    assert response.json()[1]["status"] == "invalid"
    assert response.json()[1]["reason"]
    detail = client.get("/api/projects/broken")
    assert detail.status_code == 200
    assert detail.json()["status"] == "invalid"
    assert detail.json()["reason"]


def test_missing_projects_directory_lists_empty(client):
    main.PROJECTS.rmdir()
    assert client.get("/api/projects").json() == []


def test_path_traversal_rejected(client):
    assert client.get("/api/projects/%2e%2e").status_code in (400, 404)
    assert client.get("/api/projects/%2e%2e%2fsecret").status_code in (400, 404)


def test_create_starts_job(client, monkeypatch):
    def create(*args, **kwargs):
        folder = add_project(main.PROJECTS, "created")
        return folder, json.loads((folder / "script.json").read_text())
    monkeypatch.setattr("stations.script.generator.generate_script", create)
    response = client.post("/api/projects", json={"genre": "Mystery", "idea": "A locked door", "provider": "gemini"})
    assert response.status_code == 202
    assert wait_job(client)["state"] == "done"


@pytest.mark.parametrize("with_file", [False, True])
def test_failed_creation_only_removes_empty_new_folder(client, monkeypatch, with_file):
    created = main.PROJECTS / "partial"
    def fail(*args, **kwargs):
        created.mkdir()
        if with_file:
            (created / "work.tmp").write_text("keep")
        raise RuntimeError("generation failed")
    monkeypatch.setattr("stations.script.generator.generate_script", fail)
    client.post("/api/projects", json={"genre": "Mystery", "idea": "Door"})
    assert wait_job(client)["state"] == "failed"
    assert created.exists() is with_file
    if with_file:
        assert (created / "work.tmp").read_text() == "keep"


def test_second_job_returns_409(client):
    with main.JOB_LOCK:
        main.JOB["state"] = "running"
    assert client.post("/api/projects", json={"genre": "Mystery", "idea": "Door"}).status_code == 409


def test_failed_job_leaves_status_unchanged(client, monkeypatch):
    folder = add_project(main.PROJECTS, status="script_approved")
    monkeypatch.setattr(main.controller, "advance_non_gate_step", lambda *_: (_ for _ in ()).throw(RuntimeError("voice failed")))
    client.post(f"/api/projects/{folder.name}/advance")
    result = wait_job(client)
    assert result["state"] == "failed"
    assert result["failed_station"] == "voice"
    assert json.loads((folder / "script.json").read_text())["status"] == "script_approved"


def test_script_edit_allowed_only_pending_and_validated(client):
    folder = add_project(main.PROJECTS)
    body = {"hook": "New hook", "narration": " ".join(["fresh"] * 120), "caption_text": "New caption", "hashtags": ["#new"]}
    response = client.put(f"/api/projects/{folder.name}/script", json=body)
    assert response.status_code == 200
    assert response.json()["estimated_duration_sec"] == 40
    assert client.put(f"/api/projects/{folder.name}/script", json={**body, "narration": "too short"}).status_code == 422
    (folder / "script.json").write_text(json.dumps({**json.loads((folder / "script.json").read_text()), "status": "script_approved"}))
    assert client.put(f"/api/projects/{folder.name}/script", json=body).status_code == 409


def test_gate_actions(client, monkeypatch):
    folder = add_project(main.PROJECTS)
    assert client.post(f"/api/projects/{folder.name}/script/approve").json()["status"] == "script_approved"
    assert client.post(f"/api/projects/{folder.name}/script/approve").status_code == 409
    data = json.loads((folder / "script.json").read_text())
    data["status"] = "video_pending_approval"
    (folder / "script.json").write_text(json.dumps(data))
    (folder / "video.json").write_text(json.dumps({"duration": 30}))
    def approve_video(project_arg):
        script_path = Path(project_arg) / "script.json"
        script_data = json.loads(script_path.read_text())
        script_data["status"] = "video_approved"
        script_path.write_text(json.dumps(script_data))
    monkeypatch.setattr(main.controller, "approve_video_station", approve_video)
    assert client.post(f"/api/projects/{folder.name}/video/approve").json()["status"] == "video_approved"


def test_regenerate_and_rerender_gate_actions(client, monkeypatch):
    folder = add_project(main.PROJECTS)
    monkeypatch.setattr(main.controller, "regenerate_script", lambda *_: {"status": "script_pending"})
    assert client.post(f"/api/projects/{folder.name}/script/regenerate").status_code == 202
    assert wait_job(client)["state"] == "done"
    data = json.loads((folder / "script.json").read_text())
    data["status"] = "video_pending_approval"
    (folder / "script.json").write_text(json.dumps(data))
    monkeypatch.setattr(main.controller, "rerender_video", lambda *_: "video_pending_approval")
    assert client.post(f"/api/projects/{folder.name}/video/rerender").status_code == 202
    assert wait_job(client)["state"] == "done"


def test_video_gate_action_without_status_change_fails(client):
    folder = add_project(main.PROJECTS, status="video_pending_approval")
    response = client.post(f"/api/projects/{folder.name}/video/approve")
    assert response.status_code == 409
    assert response.json()["detail"]["error"] == "Video approval did not update script.json to video_approved."


def test_video_range(client):
    folder = add_project(main.PROJECTS, status="video_pending_approval", final=True)
    response = client.get(f"/api/projects/{folder.name}/video", headers={"Range": "bytes=2-5"})
    assert response.status_code == 206
    assert response.content == b"2345"
    assert response.headers["content-range"] == "bytes 2-5/10"


def test_analytics_numbers(client):
    folder = add_project(main.PROJECTS)
    (folder / "voice.json").write_text(json.dumps({"duration_sec": 20}))
    data = client.get("/api/analytics").json()
    assert data["total"] == 1 and data["by_genre"] == {"Mystery": 1}
    assert data["average_narration_words"] == 105
    assert data["average_voice_duration_sec"] == 20
    assert data["posted"] == 0


def test_analytics_separates_invalid_projects(client):
    add_project(main.PROJECTS, "valid")
    (main.PROJECTS / "broken").mkdir()
    data = client.get("/api/analytics").json()
    assert data["total"] == 1
    assert data["invalid"] == 1
    assert data["by_genre"] == {"Mystery": 1}


def test_suggestions_use_mocked_llm(client, monkeypatch):
    raw = json.dumps([{"genre": "Mystery", "idea": f"Fresh idea {i}"} for i in range(5)])
    monkeypatch.setattr(main, "generate_text", lambda provider, prompt: (raw, "mock-model"))
    response = client.post("/api/suggestions/generate", json={"provider": "groq"})
    assert response.status_code == 200
    assert len(response.json()["ideas"]) == 5
    assert json.loads(main.SUGGESTIONS_PATH.read_text())["provider"] == "groq"


def test_health_never_leaks_keys(client, monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "never-return-this")
    result = client.get("/api/health").json()
    assert set(result) == {"ffmpeg", "ffprobe", "gemini_key", "groq_key", "models"}
    assert all(isinstance(result[key], bool) for key in ("ffmpeg", "ffprobe", "gemini_key", "groq_key"))
    configured = json.loads((main.controller.BACKEND / "config" / "models.json").read_text())["providers"]
    assert result["models"] == {name: value["model"] for name, value in configured.items()}
    assert all(value["key_env"] not in client.get("/api/health").text for value in configured.values())
    assert "never-return-this" not in client.get("/api/health").text


def test_provider_errors_include_model_status_and_redact_key():
    class ProviderError(Exception):
        status_code = 404
        message = "model not found; API key never-secret"
    message = _provider_error("groq", "test-model", "never-secret", ProviderError())
    assert "test-model" in message and "404" in message
    assert "never-secret" not in message
