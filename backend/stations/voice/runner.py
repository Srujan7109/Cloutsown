import json
import shutil
import subprocess
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

from .engines import edge, kokoro
from .preparation import prepare_text


class VoiceError(RuntimeError):
    """A clear, user-facing voice station failure."""


def require_ffmpeg() -> tuple[str, str]:
    ffmpeg = shutil.which("ffmpeg")
    ffprobe = shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise VoiceError(
            "FFmpeg and ffprobe are required but were not found on PATH. "
            "Install FFmpeg (Windows: winget install Gyan.FFmpeg), then reopen the terminal."
        )
    return ffmpeg, ffprobe


def measure_duration(ffprobe: str, audio_path: Path) -> float:
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", str(audio_path)],
        capture_output=True,
        text=True,
        check=True,
        timeout=15,
    )
    try:
        return float(result.stdout.strip())
    except ValueError as exc:
        raise VoiceError("ffprobe could not read the audio duration.") from exc


def _engine_call(engine_name: str) -> Callable:
    return kokoro.synthesize if engine_name == "kokoro" else edge.synthesize


def check_status(script: dict, force: bool = False) -> None:
    if not isinstance(script, dict):
        raise VoiceError("script.json must contain a JSON object.")
    if not force and script.get("status") != "script_approved":
        raise VoiceError('Script status must be "script_approved". Approve it first or use --force for testing.')


def run_voice(
    project_folder: Path,
    config_path: Path,
    pronunciations_path: Path,
    engine_choice: str | None = None,
    voice_override: str | None = None,
    force: bool = False,
) -> tuple[Path, Path, float, str]:
    script_path = project_folder / "script.json"
    try:
        script = json.loads(script_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise VoiceError(f"Could not read {script_path}: {exc}") from exc
    check_status(script, force)
    ffmpeg, ffprobe = require_ffmpeg()
    narration = script.get("narration")
    settings = json.loads(config_path.read_text(encoding="utf-8")).get("stories")
    if not isinstance(settings, dict):
        raise VoiceError('Missing "stories" settings in voice.json.')
    selected = engine_choice or settings.get("engine", "kokoro")
    selected_voice = voice_override or settings.get("voice")
    speed = settings.get("speed", 1.0)
    if selected not in {"kokoro", "edge", "auto"}:
        raise VoiceError(f"Unknown voice engine: {selected}")
    if not isinstance(selected_voice, str) or not selected_voice:
        raise VoiceError("A voice name is required in voice.json or with --voice.")
    if not isinstance(speed, (int, float)) or speed <= 0:
        raise VoiceError("Voice speed must be a positive number.")
    try:
        text = prepare_text(narration, pronunciations_path)
    except ValueError as exc:
        raise VoiceError(str(exc)) from exc
    output_mp3 = project_folder / "voice.mp3"
    output_json = project_folder / "voice.json"
    engines = ["kokoro", "edge"] if selected == "auto" else [selected]
    failures = []
    generated_by = None
    with tempfile.TemporaryDirectory(prefix="reelflow-voice-") as temp:
        temp_path = Path(temp)
        for name in engines:
            raw_path = temp_path / ("speech.wav" if name == "kokoro" else "speech.mp3")
            try:
                actual_voice = selected_voice
                if name == "edge" and not actual_voice.startswith("en-"):
                    available = __import__("asyncio").run(edge.english_voices())
                    actual_voice = next((v for v in available if v.startswith("en-US-")), None)
                    if actual_voice is None:
                        raise RuntimeError("Edge TTS did not return an English US voice.")
                _engine_call(name)(text, actual_voice, float(speed), raw_path)
                generated_by = name
                break
            except Exception as exc:
                failures.append(f"{name}: {exc}")
                if selected != "auto":
                    raise VoiceError(f"{name} failed: {exc}") from exc
        if generated_by is None:
            raise VoiceError("Both TTS engines failed. " + " | ".join(failures))
        convert = subprocess.run(
            [ffmpeg, "-y", "-v", "error", "-i", str(raw_path), "-codec:a", "libmp3lame", "-q:a", "2", str(output_mp3)],
            capture_output=True,
            text=True,
            timeout=120,
        )
        if convert.returncode:
            raise VoiceError(f"FFmpeg could not create voice.mp3: {convert.stderr.strip()}")
    duration = measure_duration(ffprobe, output_mp3)
    metadata = {
        "engine": generated_by,
        "voice": actual_voice,
        "speed": float(speed),
        "duration_sec": duration,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    output_json.write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    script["status"] = "voice_done"
    script_path.write_text(json.dumps(script, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if duration > 90:
        print(f"WARNING: voice audio is {duration:.1f} seconds, over the 90-second limit.")
    return output_mp3, output_json, duration, generated_by
