"""Controller tests: every station is replaced with a harmless stub."""

import json
from argparse import Namespace
from pathlib import Path

import pytest

from pipeline import controller


def project(tmp_path: Path, status: str) -> Path:
    folder = tmp_path / "story"
    folder.mkdir(exist_ok=True)
    (folder / "script.json").write_text(json.dumps({
        "status": status,
        "provider": "gemini",
        "created_at": "today",
        "hook": "A strange call",
        "narration": "one two three",
        "estimated_duration_sec": 1,
    }), encoding="utf-8")
    return folder


def set_status(folder: Path, status: str) -> None:
    data = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    data["status"] = status
    (folder / "script.json").write_text(json.dumps(data), encoding="utf-8")


@pytest.mark.parametrize("status,station,result", [
    ("script_approved", "voice", "voice_done"),
    ("voice_done", "captions", "captions_done"),
    ("captions_done", "video", "video_pending_approval"),
])
def test_next_resumes_from_each_station_status(tmp_path, monkeypatch, status, station, result):
    folder = project(tmp_path, status)
    monkeypatch.setattr(controller, "preflight", lambda _provider: None)

    def complete(*_args, **_kwargs):
        set_status(folder, result)

    monkeypatch.setattr(controller, f"run_{station}" if station != "video" else "run_station", complete)
    if station == "video":
        monkeypatch.setattr(controller, "_timed", lambda _name, fn, *args, **kwargs: fn(*args))
    assert controller.next_step(folder) == result


def test_happy_path_stops_at_both_approval_gates(tmp_path, monkeypatch):
    folder = project(tmp_path, "script_pending")
    monkeypatch.setattr(controller, "preflight", lambda _provider: None)
    monkeypatch.setattr(controller, "_gate1", lambda path: set_status(path, "script_approved") or True)

    def voice(path, *_args):
        set_status(path, "voice_done")

    def captions(path, *_args):
        set_status(path, "captions_done")

    def video(args):
        set_status(Path(args.project), "video_pending_approval")

    monkeypatch.setattr(controller, "run_voice", voice)
    monkeypatch.setattr(controller, "run_captions", captions)
    monkeypatch.setattr(controller, "run_station", video)
    assert controller.run_pipeline(folder) == "video_pending_approval"


def test_gate_one_regenerate_loop(tmp_path, monkeypatch):
    folder = project(tmp_path, "script_pending")
    answers = iter(["r", "a"])
    monkeypatch.setattr(controller, "preflight", lambda _provider: None)
    monkeypatch.setattr(controller.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    regenerated = []

    def regenerate(path, _provider):
        regenerated.append(path)

    monkeypatch.setattr(controller, "regenerate_script", regenerate)
    assert controller._gate1(folder) is True
    assert regenerated == [folder]
    assert controller._read_script(folder)["status"] == "script_approved"


def test_gate_two_rerender_uses_new_seed_then_approve(tmp_path, monkeypatch):
    folder = project(tmp_path, "video_pending_approval")
    (folder / "video.json").write_text(json.dumps({"duration": 44, "seed": 3}), encoding="utf-8")
    answers = iter(["r", "a"])
    monkeypatch.setattr(controller.sys.stdin, "isatty", lambda: True)
    monkeypatch.setattr("builtins.input", lambda _prompt: next(answers))
    seeds = []

    def render(args):
        seeds.append(args.seed)
        set_status(folder, "video_pending_approval")

    monkeypatch.setattr(controller, "run_station", render)
    monkeypatch.setattr(controller, "approve_video", lambda _path: set_status(folder, "video_approved"))
    assert controller._gate2(folder) is True
    assert len(seeds) == 1 and seeds[0] != 3
    assert controller._read_script(folder)["status"] == "video_approved"


def test_failure_keeps_status_and_prints_retry(tmp_path, monkeypatch, capsys):
    folder = project(tmp_path, "script_approved")
    monkeypatch.setattr(controller, "preflight", lambda _provider: None)
    monkeypatch.setattr(controller, "run_voice", lambda *_args, **_kwargs: (_ for _ in ()).throw(RuntimeError("voice broke")))
    with pytest.raises(RuntimeError):
        controller.next_step(folder)
    assert controller._read_script(folder)["status"] == "script_approved"
    assert f'python -m pipeline next "{folder}"' in capsys.readouterr().err


def test_missing_ffmpeg_and_key_fail_early(monkeypatch):
    monkeypatch.setattr(controller.shutil, "which", lambda _name: None)
    with pytest.raises(controller.PipelineError, match="ffmpeg"):
        controller.preflight("gemini")
    monkeypatch.setattr(controller.shutil, "which", lambda _name: "tool")
    monkeypatch.setattr(controller, "_provider_key", lambda _provider: "MISSING_TEST_KEY")
    monkeypatch.setattr(controller, "dotenv_values", lambda _path: {})
    monkeypatch.delenv("MISSING_TEST_KEY", raising=False)
    with pytest.raises(controller.PipelineError, match="MISSING_TEST_KEY"):
        controller.preflight("gemini")


def test_noninteractive_gate_stops_without_approval(tmp_path, monkeypatch, capsys):
    folder = project(tmp_path, "script_pending")
    monkeypatch.setattr(controller.sys.stdin, "isatty", lambda: False)
    assert controller._gate1(folder) is False
    assert controller._read_script(folder)["status"] == "script_pending"
    assert "python -m pipeline next" in capsys.readouterr().out


@pytest.mark.parametrize("value", ["story", str(Path("/tmp/story"))])
def test_project_arguments_resolve_relative_and_absolute(tmp_path, monkeypatch, value):
    monkeypatch.chdir(tmp_path)
    assert controller.project_path(value).is_absolute()


def test_new_project_happy_path_mocks_generation_and_all_stations(tmp_path, monkeypatch):
    folder = project(tmp_path, "script_pending")
    monkeypatch.setattr(controller, "preflight", lambda _provider: None)
    monkeypatch.setattr(controller, "generate_script", lambda *_args: (folder, {}))
    monkeypatch.setattr(controller, "run_pipeline", lambda _folder, _provider: "video_pending_approval")
    assert controller.create_and_run("mystery", "idea")[1] == "video_pending_approval"
