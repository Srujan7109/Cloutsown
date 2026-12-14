import json
from pathlib import Path

import pytest

from stations.voice import runner
from stations.voice.preparation import prepare_text


BACKEND = Path(__file__).resolve().parents[1]


def test_prepare_text_normalizes_spacing_and_pronounces_terms():
    result = prepare_text(
        "  AITA   when OP called MIL? TIFU!  ",
        BACKEND / "config" / "pronunciations.json",
    )
    assert result == "A I T A when original poster called mother-in-law? T I F U!"


def test_pronunciation_replacement_respects_word_boundaries(tmp_path):
    mapping = tmp_path / "pronunciations.json"
    mapping.write_text(json.dumps({"OP": "original poster"}), encoding="utf-8")
    assert prepare_text("OP and STOP", mapping) == "original poster and STOP"


def test_status_requires_approval_unless_forced():
    with pytest.raises(runner.VoiceError, match="script_approved"):
        runner.check_status({"status": "script_pending"})
    runner.check_status({"status": "script_pending"}, force=True)
    runner.check_status({"status": "script_approved"})


def test_run_voice_warns_when_real_duration_is_over_limit(tmp_path, monkeypatch, capsys):
    project = tmp_path / "project"
    project.mkdir()
    script_path = project / "script.json"
    script_path.write_text(
        json.dumps({"status": "script_approved", "narration": "A short story."}),
        encoding="utf-8",
    )
    monkeypatch.setattr(runner, "require_ffmpeg", lambda: ("ffmpeg", "ffprobe"))

    def fake_synthesize(_text, _voice, _speed, output_path):
        output_path.write_bytes(b"wav")

    monkeypatch.setattr(runner.kokoro, "synthesize", fake_synthesize)

    class Result:
        returncode = 0
        stderr = ""

    def fake_ffmpeg(command, **_kwargs):
        Path(command[-1]).write_bytes(b"mp3")
        return Result()

    monkeypatch.setattr(runner.subprocess, "run", fake_ffmpeg)
    monkeypatch.setattr(runner, "measure_duration", lambda _probe, _audio: 91.2)
    mp3, metadata, seconds, engine = runner.run_voice(
        project,
        BACKEND / "config" / "voice.json",
        BACKEND / "config" / "pronunciations.json",
    )
    assert mp3.name == "voice.mp3"
    assert metadata.name == "voice.json"
    assert seconds == 91.2
    assert engine == "kokoro"
    assert "over the 90-second limit" in capsys.readouterr().out
    assert json.loads(script_path.read_text(encoding="utf-8"))["status"] == "voice_done"
    assert set(path.name for path in project.iterdir()) == {"script.json", "voice.mp3", "voice.json"}


def test_run_voice_needs_approval_before_touching_engine(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    (project / "script.json").write_text(
        json.dumps({"status": "script_pending", "narration": "Story."}),
        encoding="utf-8",
    )
    monkeypatch.setattr(runner, "require_ffmpeg", lambda: ("ffmpeg", "ffprobe"))
    with pytest.raises(runner.VoiceError, match="script_approved"):
        runner.run_voice(
            project,
            BACKEND / "config" / "voice.json",
            BACKEND / "config" / "pronunciations.json",
        )
