"""Ideas API tests using a temporary store and mocked project creation."""

import json
import time

import pytest
from fastapi.testclient import TestClient

from api import ideas, main


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(ideas, "IDEAS_PATH", tmp_path / "data" / "ideas.json")
    monkeypatch.setattr(main, "PROJECTS", tmp_path / "projects")
    main.PROJECTS.mkdir()
    main.JOB.update(state="idle", project=None, action=None, step=None, started_at=None,
                    finished_at=None, error=None, failed_station=None)
    return TestClient(main.app)


def wait_job(client):
    for _ in range(100):
        result = client.get("/api/jobs/current").json()
        if result["state"] != "running":
            return result
        time.sleep(0.01)
    raise AssertionError("background job did not finish")


def create(client, idea="A locked door"):
    return client.post("/api/ideas", json={"genre": "Mystery", "idea": idea})


def test_ideas_crud_and_newest_first(client):
    first = create(client).json()
    second = create(client, "A silent room").json()
    assert client.get("/api/ideas").json()[0]["id"] == second["id"]
    updated = client.put(f"/api/ideas/{first['id']}", json={"genre": "Drama", "idea": "New idea"})
    assert updated.json()["genre"] == "Drama"
    assert client.delete(f"/api/ideas/{first['id']}").json()["id"] == first["id"]
    assert [item["id"] for item in client.get("/api/ideas").json()] == [second["id"]]


def test_idea_validation_and_limit(client):
    assert create(client, "").status_code == 422
    assert create(client, "x" * 501).status_code == 422
    ideas.IDEAS_PATH.parent.mkdir(parents=True, exist_ok=True)
    ideas.IDEAS_PATH.write_text(json.dumps([{"id": str(index), "created_at": ""} for index in range(200)]))
    assert create(client).status_code == 409


def test_corrupt_file_is_backed_up(client):
    ideas.IDEAS_PATH.parent.mkdir(parents=True, exist_ok=True)
    ideas.IDEAS_PATH.write_text("{broken")
    assert client.get("/api/ideas").json() == []
    assert ideas.IDEAS_PATH.with_name("ideas.json.bak").read_text() == "{broken"
    assert create(client).status_code == 201
    assert ideas.IDEAS_PATH.with_name("ideas.json.bak").read_text() == "{broken"


def mock_create(monkeypatch):
    def generate(*args, **kwargs):
        folder = main.PROJECTS / "created"
        folder.mkdir()
        (folder / "script.json").write_text(json.dumps({"status": "script_pending"}))
        return folder, {}
    monkeypatch.setattr("stations.script.generator.generate_script", generate)
    monkeypatch.setattr(main, "_run_until_gate", lambda folder: None)


def test_start_removes_idea_after_success(client, monkeypatch):
    mock_create(monkeypatch)
    item = create(client).json()
    response = client.post(f"/api/ideas/{item['id']}/start", json={"provider": "groq"})
    assert response.status_code == 202
    assert wait_job(client)["state"] == "done"
    assert client.get("/api/ideas").json() == []


def test_start_keeps_idea_when_job_fails(client, monkeypatch):
    mock_create(monkeypatch)
    monkeypatch.setattr(main, "_run_until_gate", lambda folder: (_ for _ in ()).throw(RuntimeError("failed")))
    item = create(client).json()
    response = client.post(f"/api/ideas/{item['id']}/start", json={})
    assert response.status_code == 202
    assert wait_job(client)["state"] == "failed"
    assert client.get("/api/ideas").json()[0]["id"] == item["id"]


def test_idea_id_validation_and_unknown(client):
    assert client.put("/api/ideas/not-a-uuid", json={"genre": "Mystery", "idea": "Door"}).status_code == 400
    missing = "00000000-0000-4000-8000-000000000000"
    assert client.delete(f"/api/ideas/{missing}").status_code == 404
