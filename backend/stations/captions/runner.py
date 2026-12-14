import json
import shutil
import subprocess
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .transcriber import TranscriptionError, transcribe_audio
from .validator import CaptionsValidationError, count_words, validate_words


class CaptionsError(RuntimeError):
    """A clear, user-facing captions station failure."""


def _read_json(path: Path, label: str) -> dict:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CaptionsError(f"Could not read {label} at {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise CaptionsError(f"{label} must contain a JSON object.")
    return value


def _voice_duration(project: Path) -> float:
    metadata_path = project / "voice.json"
    if metadata_path.exists():
        metadata = _read_json(metadata_path, "voice.json")
        duration = metadata.get("duration_sec")
        if isinstance(duration, (int, float)) and not isinstance(duration, bool) and duration > 0:
            return float(duration)
        raise CaptionsError('voice.json must contain a positive "duration_sec".')
    ffprobe = shutil.which("ffprobe")
    if not ffprobe:
        raise CaptionsError("voice.json is missing and ffprobe is not on PATH, so audio duration cannot be measured.")
    try:
        result = subprocess.run(
            [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(project / "voice.mp3")],
            capture_output=True, text=True, check=True, timeout=15,
        )
        duration = float(result.stdout.strip())
    except (OSError, subprocess.SubprocessError, ValueError) as exc:
        raise CaptionsError(f"ffprobe could not measure voice.mp3: {exc}") from exc
    if duration <= 0:
        raise CaptionsError("ffprobe returned a non-positive voice duration.")
    return duration


def check_status(script: dict, force: bool = False) -> None:
    if not isinstance(script, dict):
        raise CaptionsError("script.json must contain a JSON object.")
    if not force and script.get("status") != "voice_done":
        raise CaptionsError('Script status must be "voice_done". Complete the voice station first or use --force for testing.')


def run_captions(
    project_folder: Path,
    config_path: Path,
    model_override: str | None = None,
    device_override: str | None = None,
    force: bool = False,
    transcriber: Callable | None = None,
) -> tuple[Path, int, int]:
    project = project_folder.resolve()
    script_path = project / "script.json"
    script = _read_json(script_path, "script.json")
    check_status(script, force)
    narration = script.get("narration")
    if not isinstance(narration, str) or not narration.strip():
        raise CaptionsError('script.json must contain non-empty "narration".')
    audio_path = project / "voice.mp3"
    if not audio_path.is_file():
        raise CaptionsError(f"Required audio file is missing: {audio_path}")
    config = _read_json(config_path, "captions.json config")
    model_name = model_override or config.get("model")
    device = device_override or config.get("device", "cpu")
    compute_type = config.get("compute_type", "int8")
    language = config.get("language", "en")
    if not all(isinstance(value, str) and value.strip() for value in (model_name, device, compute_type, language)):
        raise CaptionsError("Caption model, device, compute_type, and language settings must be non-empty strings.")
    if device not in {"cpu", "cuda"}:
        raise CaptionsError('Device must be "cpu" or "cuda".')

    duration = _voice_duration(project)
    print(f"Loading {model_name} for transcription; the first run may download the model.", flush=True)
    try:
        raw_words = (transcriber or transcribe_audio)(audio_path, narration, model_name, device, compute_type, language)
        words = validate_words(raw_words, duration)
    except (TranscriptionError, CaptionsValidationError) as exc:
        raise CaptionsError(str(exc)) from exc

    narration_count = count_words(narration)
    transcript_count = len(words)
    if narration_count and abs(transcript_count - narration_count) / narration_count > 0.15:
        print(
            f"WARNING: transcript has {transcript_count} words; narration has {narration_count} "
            "(difference is greater than 15%).",
            flush=True,
        )
    output_path = project / "captions.json"
    payload = {
        "words": words,
        "model": model_name,
        "device": device,
        "audio_duration_sec": duration,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    try:
        output_path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        script["status"] = "captions_done"
        script_path.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    except OSError as exc:
        raise CaptionsError(f"Could not save caption output: {exc}") from exc
    return output_path, transcript_count, words[-1]["end"]
