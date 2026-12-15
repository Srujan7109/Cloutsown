"""Run station functions in order and stop for owner approval."""

from __future__ import annotations

import json
import os
import random
import shutil
import sys
import time
from argparse import Namespace
from pathlib import Path

from dotenv import dotenv_values

from stations.script.generator import generate_script, regenerate_script as regenerate_script_station
from stations.video.main import _asset_folder, approve as approve_video_station, run_station
from stations.voice.runner import run_voice
from stations.captions.runner import run_captions
from .steps import STEPS

BACKEND = Path(__file__).resolve().parents[1]
PROJECTS = _asset_folder("../projects").resolve()
REPO_ROOT = _asset_folder("..").resolve()
VOICE_CONFIG = BACKEND / "config" / "voice.json"
PRONUNCIATIONS = BACKEND / "config" / "pronunciations.json"
CAPTIONS_CONFIG = BACKEND / "config" / "captions.json"


class PipelineError(RuntimeError):
    """A clear controller or prerequisite error."""


def project_path(value: str | Path) -> Path:
    """Resolve project arguments before any station receives them."""
    return Path(value).expanduser().resolve()


def _read_script(project: Path) -> dict:
    try:
        data = json.loads((project / "script.json").read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise PipelineError(f"Cannot read script.json in {project}: {exc}") from exc
    if not isinstance(data, dict):
        raise PipelineError(f"script.json in {project} must contain an object.")
    return data


def _write_script(project: Path, script: dict) -> None:
    (project / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def _provider_key(provider: str) -> str:
    try:
        config = json.loads((BACKEND / "config" / "models.json").read_text(encoding="utf-8"))
        return config["providers"][provider]["key_env"]
    except (OSError, json.JSONDecodeError, KeyError, TypeError) as exc:
        raise PipelineError(f"Could not read API key setting for provider {provider}.") from exc


def preflight(provider: str) -> None:
    missing = [name for name in ("ffmpeg", "ffprobe") if not shutil.which(name)]
    if missing:
        raise PipelineError(f"Required media tools missing from PATH: {', '.join(missing)}. Install FFmpeg and reopen the terminal.")
    key = _provider_key(provider)
    values = dotenv_values(REPO_ROOT / ".env")
    if not os.environ.get(key) and not values.get(key):
        raise PipelineError(f"Missing {key}. Add it to {REPO_ROOT / '.env'}.")


def _timed(name: str, function, *args, project: Path | None = None,
           retry_command: str | None = None, **kwargs):
    started = time.monotonic()
    print(f"{name}: started", flush=True)
    try:
        result = function(*args, **kwargs)
    except Exception as exc:
        print(f"{name}: failed after {time.monotonic() - started:.1f}s: {exc}", file=sys.stderr)
        if retry_command:
            print(f"Retry with: {retry_command}", file=sys.stderr)
        elif project is not None:
            print(f"Retry with: python -m pipeline next \"{project}\"", file=sys.stderr)
        raise
    print(f"{name}: finished in {time.monotonic() - started:.1f}s", flush=True)
    return result


def _gate1(project: Path) -> bool:
    script = _read_script(project)
    words = len(str(script.get("narration", "")).split())
    print(f"Hook: {script.get('hook', '')}\nNarration:\n{script.get('narration', '')}\nWord count: {words}\nEstimated seconds: {script.get('estimated_duration_sec', '')}")
    if not sys.stdin.isatty():
        print(f"Non-interactive gate. Continue with: python -m pipeline next \"{project}\"")
        return False
    while True:
        choice = input("[a]pprove / [r]egenerate / [q]uit: ").strip().lower()
        if choice == "a":
            approve_script(project)
            return True
        if choice == "r":
            provider = script.get("provider", "gemini")
            preflight(provider)
            regenerate_script(project, provider)
            return _gate1(project)
        if choice == "q":
            return False
        print("Choose a, r, or q.")


def _gate2(project: Path) -> bool:
    metadata = json.loads((project / "video.json").read_text(encoding="utf-8"))
    length = metadata.get("duration", metadata.get("duration_sec", "unknown"))
    print(f"Final video: {project / 'final.mp4'}\nVideo length: {length}")
    if not sys.stdin.isatty():
        print(f"Non-interactive gate. Continue with: python -m pipeline next \"{project}\"")
        return False
    while True:
        choice = input("[a]pprove / [r]e-render with a new random clip / [q]uit: ").strip().lower()
        if choice == "a":
            approve_video(project)
            return True
        if choice == "r":
            rerender_video(project)
            metadata = json.loads((project / "video.json").read_text(encoding="utf-8"))
            print(f"Final video: {project / 'final.mp4'}\nVideo length: {metadata.get('duration', 'unknown')}")
            continue
        if choice == "q":
            return False
        print("Choose a, r, or q.")


def detect_gate(project: str | Path) -> str | None:
    """Return the approval gate at this project, if any."""
    status = _read_script(project_path(project)).get("status")
    return {"script_pending": "script", "video_pending_approval": "video"}.get(status)


def advance_non_gate_step(project: str | Path) -> str:
    """Run one station step; approval gates are left untouched."""
    folder = project_path(project)
    script = _read_script(folder)
    status = script.get("status")
    if status in {"script_pending", "video_pending_approval", "video_approved", "scheduled", "posted"}:
        return status
    step = STEPS.get(status)
    if step is None:
        raise PipelineError(f"No next pipeline step for status {status!r}.")
    if step == "voice":
        _timed("voice", run_voice, folder, VOICE_CONFIG, PRONUNCIATIONS, project=folder)
    elif step == "captions":
        _timed("captions", run_captions, folder, CAPTIONS_CONFIG, project=folder)
    else:
        args = Namespace(project=str(folder), preview=False, clip=None, start=None,
                         seed=None, no_music=False, force=False)
        _timed("video", run_station, args, project=folder)
    return _read_script(folder).get("status", status)


def approve_script(project: str | Path) -> dict:
    folder = project_path(project)
    script = _read_script(folder)
    if script.get("status") != "script_pending":
        raise PipelineError("Script can only be approved while status is script_pending.")
    script["status"] = "script_approved"
    _write_script(folder, script)
    return script


def regenerate_script(project: str | Path, provider: str | None = None) -> dict:
    folder = project_path(project)
    script = _read_script(folder)
    if script.get("status") != "script_pending":
        raise PipelineError("Script can only be regenerated while status is script_pending.")
    selected = provider or script.get("provider", "gemini")
    return _timed("script regenerate", regenerate_script_station, folder, selected, project=folder,
                  retry_command=f'python -m stations.script regenerate "{folder}" --provider {selected}')


def approve_video(project: str | Path) -> dict:
    folder = project_path(project)
    if detect_gate(folder) != "video":
        raise PipelineError("Video can only be approved while status is video_pending_approval.")
    def approve_and_confirm(project_arg: str) -> None:
        approve_video_station(project_arg)
        if _read_script(folder).get("status") != "video_approved":
            raise PipelineError("Video approval did not update script.json to video_approved.")
    _timed("video approve", approve_and_confirm, str(folder), project=folder)
    return _read_script(folder)


def rerender_video(project: str | Path) -> str:
    folder = project_path(project)
    if detect_gate(folder) != "video":
        raise PipelineError("Video can only be re-rendered while status is video_pending_approval.")
    args = Namespace(project=str(folder), preview=False, clip=None, start=None,
                     seed=random.SystemRandom().randint(0, 2**32 - 1), no_music=False, force=False)
    _timed("video re-render", run_station, args, project=folder)
    return _read_script(folder).get("status", "video_pending_approval")


def _advance(project: Path) -> str:
    script = _read_script(project)
    status = script.get("status")
    if status == "script_pending":
        _gate1(project)
        return _read_script(project).get("status", status)
    if status == "video_pending_approval":
        _gate2(project)
        return _read_script(project).get("status", status)
    if status == "video_approved":
        print("Pipeline complete: video_approved")
        return status
    return advance_non_gate_step(project)


def next_step(project: str | Path, provider: str | None = None) -> str:
    folder = project_path(project)
    script = _read_script(folder)
    preflight(provider or script.get("provider", "gemini"))
    started = time.monotonic()
    status = _advance(folder)
    print(f"Total time: {time.monotonic() - started:.1f}s")
    return status


def run_pipeline(project: str | Path, provider: str | None = None) -> str:
    folder = project_path(project)
    script = _read_script(folder)
    preflight(provider or script.get("provider", "gemini"))
    started = time.monotonic()
    while True:
        before = _read_script(folder).get("status")
        after = _advance(folder)
        if after in {"script_pending", "video_pending_approval", "video_approved"} or after == before:
            break
    print(f"Total time: {time.monotonic() - started:.1f}s")
    return after


def create_and_run(genre: str, idea: str, summary: str | None = None, provider: str = "gemini") -> tuple[Path, str]:
    preflight(provider)
    retry = f'python -m pipeline new --genre "{genre}" --idea "{idea}" --provider {provider}'
    if summary:
        retry += f' --summary "{summary}"'
    project, _script = _timed("script", generate_script, genre, idea, summary, provider,
                             retry_command=retry)
    return project, run_pipeline(project, provider)


def project_status(project: str | Path) -> dict:
    folder = project_path(project)
    script = _read_script(folder)
    files = sorted(path.name for path in folder.iterdir() if path.is_file())
    status = script.get("status", "unknown")
    action = {"script_pending": "approve or regenerate script", "script_approved": "run voice",
              "voice_done": "run captions", "captions_done": "render video",
              "video_pending_approval": "approve or re-render video", "video_approved": "prepare post kit",
              "scheduled": "post at the time you chose", "posted": "track results"}.get(status, "inspect project")
    return {"project": folder, "status": status, "files": files, "next_action": action}


def all_projects() -> list[tuple[str, str, str, bool]]:
    result = []
    if not PROJECTS.is_dir():
        return result
    for folder in sorted((path for path in PROJECTS.iterdir() if path.is_dir()), key=lambda path: path.name):
        try:
            script = _read_script(folder)
        except PipelineError:
            continue
        result.append((folder.name, script.get("status", "unknown"), str(script.get("created_at", "")), (folder / "final.mp4").is_file()))
    return result
