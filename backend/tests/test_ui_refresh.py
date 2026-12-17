import json

from api import main


def test_health_reports_asset_counts_without_names_or_keys(tmp_path, monkeypatch):
    root = tmp_path
    gameplay = root / "assets" / "gameplay"
    music = root / "assets" / "music"
    gameplay.mkdir(parents=True)
    music.mkdir(parents=True)
    (gameplay / "clip.mp4").write_bytes(b"")
    (gameplay / "clip.txt").write_text("x")
    (music / "track.wav").write_bytes(b"")
    monkeypatch.setattr(main.controller, "REPO_ROOT", root)

    response = main.health()

    assert response["gameplay_clips"] == 1
    assert response["music_tracks"] == 1
    assert "clip.mp4" not in json.dumps(response)
    assert "track.wav" not in json.dumps(response)
    assert isinstance(response["gemini_key"], bool)
    assert isinstance(response["groq_key"], bool)
    assert "key_env" not in json.dumps(response)


def test_health_asset_counts_are_zero_when_folders_are_missing(tmp_path, monkeypatch):
    monkeypatch.setattr(main.controller, "REPO_ROOT", tmp_path)

    response = main.health()

    assert response["gameplay_clips"] == 0
    assert response["music_tracks"] == 0


def test_calendar_filters_in_kolkata_and_skips_invalid_projects(tmp_path, monkeypatch):
    projects = tmp_path / "projects"
    valid = projects / "valid"
    invalid = projects / "invalid"
    valid.mkdir(parents=True)
    invalid.mkdir()
    (valid / "script.json").write_text(json.dumps({"hook": "Boundary", "status": "scheduled"}))
    (valid / "post.json").write_text(json.dumps({
        "planned_at": "2099-12-31T18:29:00Z",
        "instagram_scheduled_at": "2100-01-01T00:20:00+05:30",
        "posted_at": None,
        "state": "scheduled_in_instagram",
    }))
    (invalid / "post.json").write_text(json.dumps({"planned_at": "2026-12-31T12:00:00+05:30"}))
    monkeypatch.setattr(main, "PROJECTS", projects)

    december = main.calendar("2099-12")
    january = main.calendar("2100-01")

    assert [(item["kind"], item["project_id"]) for item in december] == [("planned", "valid")]
    assert [(item["kind"], item["project_id"]) for item in january] == [("scheduled", "valid")]
    assert december[0]["at"].startswith("2099-12-31T")


def test_calendar_rejects_bad_month():
    from fastapi import HTTPException

    try:
        main.calendar("2026-13")
    except HTTPException as error:
        assert error.status_code == 400
    else:
        raise AssertionError("bad month should return HTTP 400")
