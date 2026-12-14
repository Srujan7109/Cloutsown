import argparse
import asyncio
import json
import sys
import tempfile
from pathlib import Path

from .engines.edge import english_voices
from .engines.kokoro import synthesize as kokoro_synthesize
from .runner import VoiceError, require_ffmpeg, run_voice


BACKEND_DIR = Path(__file__).resolve().parents[2]
CONFIG_DIR = BACKEND_DIR / "config"
SAMPLES_DIR = BACKEND_DIR.parent / "assets" / "voice_samples"
SAMPLE_TEXT = (
    "AITA for keeping a strange promise after the storm? I found a note under the door, "
    "and every word pointed back to the locked room."
)


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m stations.voice")
    subparsers = parser.add_subparsers(dest="command", required=True)
    run_parser = subparsers.add_parser("run", help="Generate narration audio for a project")
    run_parser.add_argument("project_folder", type=Path)
    run_parser.add_argument("--engine", choices=["kokoro", "edge", "auto"])
    run_parser.add_argument("--voice")
    run_parser.add_argument("--force", action="store_true")
    sample_parser = subparsers.add_parser("samples", help="Save voice listening samples")
    sample_parser.add_argument("--engine", choices=["kokoro", "edge"], default="kokoro")
    args = parser.parse_args()
    try:
        if args.command == "run":
            project = args.project_folder
            if not project.is_absolute():
                project = (Path.cwd() / project).resolve()
            mp3, metadata, duration, engine_name = run_voice(
                project,
                CONFIG_DIR / "voice.json",
                CONFIG_DIR / "pronunciations.json",
                args.engine,
                args.voice,
                args.force,
            )
            print(f"Created {mp3} ({duration:.1f}s, engine: {engine_name}); metadata: {metadata}")
        else:
            ffmpeg, ffprobe = require_ffmpeg()
            SAMPLES_DIR.mkdir(parents=True, exist_ok=True)
            if args.engine == "kokoro":
                voices = ["af_heart", "af_bella", "af_nicole", "am_michael"]
            else:
                voices = asyncio.run(english_voices())[:4]
                if len(voices) < 3:
                    raise VoiceError("Edge TTS returned fewer than three English voices.")
            for voice_name in voices:
                safe_name = voice_name.replace("/", "_")
                output = SAMPLES_DIR / f"{args.engine}-{safe_name}.mp3"
                with tempfile.TemporaryDirectory(prefix="reelflow-sample-") as temp:
                    raw = Path(temp) / ("speech.wav" if args.engine == "kokoro" else "speech.mp3")
                    if args.engine == "kokoro":
                        kokoro_synthesize(SAMPLE_TEXT, voice_name, 1.0, raw)
                    else:
                        from .engines.edge import synthesize as edge_synthesize
                        edge_synthesize(SAMPLE_TEXT, voice_name, 1.0, raw)
                    import subprocess
                    subprocess.run([ffmpeg, "-y", "-v", "error", "-i", str(raw), "-codec:a", "libmp3lame", "-q:a", "2", str(output)], check=True, timeout=120)
                seconds = __import__("stations.voice.runner", fromlist=["measure_duration"]).measure_duration(ffprobe, output)
                print(f"Saved {output} ({seconds:.1f}s)")
    except (VoiceError, RuntimeError, OSError, json.JSONDecodeError) as exc:
        print(f"Voice station error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
