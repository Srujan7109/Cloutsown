"""Suggestion response and prompt resilience tests; provider calls are mocked."""

import json

import pytest
from fastapi.testclient import TestClient

from api import main
from stations.llm import LLMError, _provider_error


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "PROJECTS", tmp_path / "projects")
    main.PROJECTS.mkdir()
    monkeypatch.setattr(main, "SUGGESTIONS_PATH", tmp_path / "data" / "suggestions.json")
    main.JOB.update(state="idle", project=None, action=None, step=None, started_at=None,
                    finished_at=None, error=None, failed_station=None)
    return TestClient(main.app)


def ideas(count=5):
    return [{"genre": "Mystery", "idea": f"A fresh story {index}"} for index in range(count)]


def test_fenced_json_is_accepted(client, monkeypatch):
    monkeypatch.setattr(main, "generate_text", lambda *_: ("```json\n" + json.dumps(ideas()) + "\n```", "mock"))
    assert len(client.post("/api/suggestions/generate", json={}).json()["ideas"]) == 5


def test_object_wrapped_list_is_accepted(client, monkeypatch):
    monkeypatch.setattr(main, "generate_text", lambda *_: ("Here you go: " + json.dumps({"ideas": ideas()}), "mock"))
    assert len(client.post("/api/suggestions/generate", json={}).json()["ideas"]) == 5


def test_three_to_eight_items_are_valid_and_wrong_count_is_repaired(client, monkeypatch):
    calls = []
    monkeypatch.setattr(main, "generate_text", lambda *_: (calls.append(True) or (json.dumps(ideas(2 if len(calls) == 1 else 6)), "mock")))
    response = client.post("/api/suggestions/generate", json={})
    assert response.status_code == 200 and len(response.json()["ideas"]) == 6
    assert len(calls) == 2


def test_invalid_then_valid_retries_once(client, monkeypatch):
    replies = iter(["not json", json.dumps(ideas(3))])
    calls = []
    monkeypatch.setattr(main, "generate_text", lambda *_: (calls.append(True) or (next(replies), "mock")))
    assert client.post("/api/suggestions/generate", json={}).status_code == 200
    assert len(calls) == 2


def test_invalid_twice_returns_clear_failure(client, monkeypatch):
    monkeypatch.setattr(main, "generate_text", lambda *_: ("[]", "mock"))
    response = client.post("/api/suggestions/generate", json={})
    assert response.status_code == 502
    assert "after repair" in response.json()["detail"]["message"]


def test_null_views_and_empty_history_do_not_break_prompt(client, monkeypatch):
    folder = main.PROJECTS / "empty"
    folder.mkdir()
    (folder / "script.json").write_text(json.dumps({"genre": "Mystery", "hook": None}))
    prompts = []
    monkeypatch.setattr(main, "generate_text", lambda _, prompt: (prompts.append(prompt) or (json.dumps(ideas()), "mock")))
    response = client.post("/api/suggestions/generate", json={})
    assert response.status_code == 200
    assert '"latest_views": null' in prompts[0]
    assert '"hook": ""' in prompts[0]


def test_corrupt_saved_suggestions_are_backed_up_and_treated_as_empty(client):
    main.SUGGESTIONS_PATH.parent.mkdir(parents=True)
    main.SUGGESTIONS_PATH.write_text("{broken", encoding="utf-8")
    assert client.get("/api/suggestions").json() == {"generated_at": None, "provider": None, "ideas": []}
    assert main.SUGGESTIONS_PATH.with_suffix(".json.bak").read_text(encoding="utf-8") == "{broken"


@pytest.mark.parametrize(("status", "provider_message"), [(429, "Quota is used up"), (404, "model not found")])
def test_provider_errors_include_status_and_message(client, monkeypatch, status, provider_message):
    class ProviderFailure(Exception):
        status_code = status
        message = "model not found" if status == 404 else "rate limit"

    monkeypatch.setattr(main, "generate_text", lambda *_: (_ for _ in ()).throw(LLMError(
        _provider_error("gemini", "test-model", "hidden-token", ProviderFailure()))))
    response = client.post("/api/suggestions/generate", json={})
    detail = response.json()["detail"]
    assert response.status_code == 502
    assert detail["provider"] == "gemini" and detail["model"] == "test-model"
    assert detail["status"] == status and detail["http_status"] == 502
    assert provider_message in detail["message"]


def test_provider_error_does_not_leak_key_or_token(client, monkeypatch):
    class ProviderFailure(Exception):
        status_code = 403
        message = "API key=hidden-token rejected; Bearer hidden-token; access_token=another-secret"

    monkeypatch.setattr(main, "generate_text", lambda *_: (_ for _ in ()).throw(LLMError(
        _provider_error("gemini", "test-model", "hidden-token", ProviderFailure()))))
    response = client.post("/api/suggestions/generate", json={})
    assert "hidden-token" not in response.text
    assert "another-secret" not in response.text
