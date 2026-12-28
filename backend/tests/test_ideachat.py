"""Idea Chat parser, generator, API, and series store coverage."""

import json
import uuid

import pytest
from fastapi.testclient import TestClient

from api import main
from stations.ideachat import generator, parser, store
from stations.ideachat.settings import validate_settings


def valid_idea(title="A Quiet Door", parts=2):
    rows = []
    for n in range(1, parts + 1):
        row = {"n": n, "title": f"Part {n}", "beats": "I hear a knock. I open the door slowly.",
               "resolution" if n == parts else "cliffhanger": "The visitor knows my name."}
        rows.append(row)
    return {"title": title, "hook": "Someone knocked from inside my locked room.", "genre": "Suspense",
            "summary": "A tenant discovers a secret door.", "bible": {"logline": "A tenant investigates.", "setting": "An old apartment.",
            "characters": [{"name": "Mara", "role": "tenant", "traits": "curious and careful"}], "facts_to_keep": ["The door is locked"]}, "parts": rows}


def test_parser_numbers_commands_and_leftover_notes():
    got = parser.parse_brief("make five stories, four-part creepy series at 40s per part, with an unreliable neighbor")
    assert got["settings"]["count"] == 5
    assert got["settings"]["parts"] == 4
    assert got["settings"]["seconds_per_part"] == 40
    assert got["wants_generate"] is True
    assert "unreliable neighbor" in got["notes"]
    assert got["settings"]["genre"] == "Creepy"


def test_parser_conflict_out_of_range_and_number_words():
    got = parser.parse_brief("2 ideas then 20 ideas, 9 parts, five seconds")
    assert got["settings"]["count"] == 10 and got["settings"]["parts"] == 8
    assert any("Conflicting" in warning for warning in got["warnings"])
    assert any("1 to 10" in warning for warning in got["warnings"])


def test_settings_clamp_and_script_word_range():
    value = validate_settings({"count": 90, "parts": 0, "seconds_per_part": 34})
    assert (value["count"], value["parts"]) == (10, 1)
    assert 100 <= value["words_per_part"] <= 150


def test_generator_rejects_wrong_count_and_parts():
    settings = {**validate_settings({}), "count": 1, "parts": 2}
    with pytest.raises(ValueError, match="exactly 1"):
        generator.validate_ideas([], settings)
    bad = valid_idea(parts=1)
    with pytest.raises(ValueError, match="exactly 2 parts"):
        generator.validate_ideas([bad], settings)


def test_generator_rejects_missing_cliffhanger():
    idea = valid_idea()
    del idea["parts"][0]["cliffhanger"]
    with pytest.raises(ValueError, match="cliffhanger"):
        generator.validate_ideas([idea], {**validate_settings({}), "count": 1, "parts": 2})


def test_generator_accepts_fenced_json_and_retries_once(monkeypatch):
    settings = {**validate_settings({}), "count": 1, "parts": 2}
    raw = "```json\n" + json.dumps({"ideas": [valid_idea()]}) + "\n```"
    monkeypatch.setattr(generator, "generate_text", lambda provider, prompt: (raw, "mock"))
    assert len(generator.generate_ideas("groq", settings)) == 1
    calls = []
    monkeypatch.setattr(generator, "generate_text", lambda provider, prompt: (calls.append(prompt) or ("{}", "mock")))
    with pytest.raises(ValueError, match="after one repair"):
        generator.generate_ideas("groq", settings)
    assert len(calls) == 2


def test_refine_uses_one_validated_request(monkeypatch):
    settings = {**validate_settings({}), "count": 1, "parts": 2}
    raw = json.dumps({"ideas": [valid_idea()]})
    calls = []
    monkeypatch.setattr(generator, "generate_text", lambda provider, prompt: (calls.append(prompt) or (raw, "mock")))
    result = generator.refine_ideas("gemini", settings, [valid_idea()], "Make the ending warmer")
    assert result[0]["title"] == "A Quiet Door" and len(calls) == 1


def test_series_atomic_write_corruption_backup_and_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(store, "ROOT", tmp_path / "series")
    monkeypatch.setitem(store.CONFIG["limits"], "max_series", 1)
    one = store.save_series(valid_idea(), validate_settings({}))
    assert (tmp_path / "series" / (one["id"] + ".json")).exists()
    corrupt = tmp_path / "series" / (str(uuid.uuid4()) + ".json")
    corrupt.write_text("not json", encoding="utf-8")
    assert store.list_series() == [one]
    assert corrupt.with_suffix(".json.bak").exists()
    two = store.save_series(valid_idea("Another Door"), validate_settings({}))
    assert len(store.list_series()) == 1 and store.get_series(two["id"])
    assert not list((tmp_path / "series").glob("*.tmp"))


def test_series_api_rejects_invalid_ids(monkeypatch):
    monkeypatch.setattr(main, "IDEACHAT_LAST_CALL", 0)
    client = TestClient(main.app)
    assert client.get("/api/series/not-a-uuid").status_code == 400


def test_provider_errors_do_not_expose_secret(monkeypatch):
    secret = "never-secret-token"
    def fail(provider, prompt):
        raise main.LLMError("groq: model 'm' request failed (401): API key " + secret)
    monkeypatch.setattr(generator, "generate_text", fail)
    monkeypatch.setattr(main, "IDEACHAT_LAST_CALL", 0)
    client = TestClient(main.app)
    response = client.post("/api/ideachat/generate", json={"provider": "groq", "settings": {}})
    assert response.status_code == 502
    assert secret not in response.text
    assert "groq" in response.text and "model" in response.text
