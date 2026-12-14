import json
from pathlib import Path

import pytest

from stations.captions import runner
from stations.captions.validator import CaptionsValidationError, count_words, validate_words


def test_validator_fixes_tiny_overlap_and_checks_order_and_duration():
    words = validate_words(
        [{"word": "hello", "start": 0, "end": 0.4}, {"word": "world", "start": 0.38, "end": 1.0}],
        1.1,
    )
    assert words[1]["start"] == 0.4


@pytest.mark.parametrize(
    "words,duration,error",
    [
        ([], 1.0, "no words"),
        ([{"word": "hi", "start": -0.1, "end": 0.2}], 0.2, "invalid times"),
        ([{"word": "one", "start": 0, "end": 0.5}, {"word": "two", "start": 0.4, "end": 0.8}], 0.8, "overlaps"),
        ([{"word": "hi", "start": 0, "end": 0.2}], 2.0, "difference"),
    ],
)
def test_validator_rejects_bad_words(words, duration, error):
    with pytest.raises(CaptionsValidationError, match=error):
        validate_words(words, duration)


def test_transcript_word_count_warns_over_fifteen_percent(tmp_path, monkeypatch, capsys):
    project = tmp_path / "project"
    project.mkdir()
    (project / "script.json").write_text(json.dumps({"status": "voice_done", "narration": "one two three four five"}), encoding="utf-8")
    (project / "voice.mp3").write_bytes(b"audio")
    (project / "voice.json").write_text(json.dumps({"duration_sec": 1.0}), encoding="utf-8")
    words = [{"word": "one", "start": 0, "end": 0.3}, {"word": "two", "start": 0.3, "end": 0.6}, {"word": "three", "start": 0.6, "end": 1.0}]
    monkeypatch.setattr(runner, "transcribe_audio", lambda *_args: words)
    runner.run_captions(project, Path(__file__).parents[1] / "config" / "captions.json")
    assert "difference is greater than 15%" in capsys.readouterr().out
    assert count_words("one two three four five") == 5


@pytest.mark.parametrize("status,force,ok", [("voice_done", False, True), ("script_pending", False, False), ("script_pending", True, True), ("captions_done", False, False)])
def test_status_checks(status, force, ok):
    if ok:
        runner.check_status({"status": status}, force)
    else:
        with pytest.raises(runner.CaptionsError, match="voice_done"):
            runner.check_status({"status": status}, force)


def test_run_prompts_transcriber_and_marks_captions_done(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    script = {"status": "voice_done", "narration": "Hello world."}
    script_path = project / "script.json"
    script_path.write_text(json.dumps(script), encoding="utf-8")
    (project / "voice.mp3").write_bytes(b"audio")
    (project / "voice.json").write_text(json.dumps({"duration_sec": 0.8}), encoding="utf-8")
    seen = []

    def fake_transcriber(*args):
        seen.extend(args[1:])
        return [{"word": "Hello", "start": 0, "end": 0.4}, {"word": "world.", "start": 0.4, "end": 0.8}]

    output, count, _ = runner.run_captions(project, Path(__file__).parents[1] / "config" / "captions.json", transcriber=fake_transcriber)
    assert output.name == "captions.json"
    assert count == 2
    assert seen[0] == "Hello world."
    assert json.loads(script_path.read_text(encoding="utf-8"))["status"] == "captions_done"
