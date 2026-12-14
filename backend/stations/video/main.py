"""Command line entry point for the video station."""

from __future__ import annotations

import argparse
import json
import random
import shutil
import sys
from datetime import datetime, timezone
from pathlib import Path

from .ass import write_ass
from .planner import choose_segment
from .runner import build_command, probe, run_process
from .validator import validate_render, validate_words

VIDEO_EXTENSIONS = {".mp4", ".mov", ".mkv"}


def _asset_folder(name: str, code_file: Path = Path(__file__)) -> Path:
    repo_root = Path(code_file).resolve().parents[3]
    return repo_root / "assets" / name


def _read_json(path: Path) -> dict:
    try:
        with path.open(encoding="utf-8") as file:
            return json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise ValueError(f"Cannot read {path.name}: {exc}") from exc


def _duration(data: dict, media: Path, project: Path, ffprobe: str) -> float:
    for key in ("duration", "duration_sec", "audio_duration"):
        value = data.get(key)
        if value is not None:
            try:
                return float(value)
            except (TypeError, ValueError):
                pass
    return float(probe(media.name, project, ffprobe).get("format", {}).get("duration", 0))


def _words(data: dict) -> list[dict]:
    words = data.get("words")
    if not isinstance(words, list):
        raise ValueError("captions.json must contain a words list")
    return words


def _recent(project: Path) -> list[tuple[str, float, float]]:
    history: list[dict] = []
    for folder in project.parent.iterdir():
        if folder.is_dir() and folder != project and (folder / "video.json").is_file():
            try:
                entry = _read_json(folder / "video.json")
                if entry.get("chosen_clip") is not None:
                    history.append(entry)
            except ValueError:
                continue
    history.sort(key=lambda item: str(item.get("created_at", "")), reverse=True)
    return [(str(item["chosen_clip"]), float(item.get("start", 0)),
             float(item.get("start", 0)) + float(item.get("duration", 0)))
            for item in history[:5]]


def _encoders(ffmpeg: str, cwd: Path) -> set[str]:
    output = run_process([ffmpeg, "-hide_banner", "-encoders"], cwd, 30)
    return {name for name in ("h264_nvenc", "libx264") if name in output}


def run_station(args: argparse.Namespace) -> None:
    project = Path(args.project).resolve()
    config_path = Path(__file__).resolve().parents[2] / "config" / "video.json"
    config = _read_json(config_path)
    ffmpeg, ffprobe = shutil.which("ffmpeg"), shutil.which("ffprobe")
    if not ffmpeg or not ffprobe:
        raise RuntimeError("FFmpeg and ffprobe must be installed and available on PATH")

    script_path = project / "script.json"
    script = _read_json(script_path)
    if not args.force and script.get("status") not in {"captions_done", "video_pending_approval"}:
        raise ValueError('Video run requires script.json status "captions_done" or "video_pending_approval" (or use --force for testing)')
    voice = project / "voice.mp3"
    voice_json = project / "voice.json"
    captions_path = project / "captions.json"
    for required in (voice, captions_path):
        if not required.is_file():
            raise ValueError(f"Required input is missing: {required}")
    voice_data = _read_json(voice_json) if voice_json.is_file() else {}
    captions = _read_json(captions_path)
    words = _words(captions)
    validate_words(words)

    voice_duration = _duration(voice_data, voice, project, ffprobe)
    if voice_duration <= 0:
        raise ValueError("Could not determine a positive voice duration")
    render_duration = voice_duration + float(config["tail_sec"])
    if render_duration >= 90:
        raise ValueError(f"Voice plus tail is {render_duration:.2f}s; output must be under 90 seconds")
    if args.preview:
        render_duration = min(8.0, render_duration)

    gameplay_dir = _asset_folder("gameplay")
    if not gameplay_dir.is_dir():
        raise ValueError(f"No gameplay found; expected folder: {gameplay_dir}")
    clips = sorted((p for p in gameplay_dir.iterdir() if p.suffix.lower() in VIDEO_EXTENSIONS), key=lambda p: p.name.lower())
    if not clips:
        raise ValueError(f"No gameplay clips found in expected folder: {gameplay_dir}")
    measured = []
    for clip in clips:
        info = probe(str(clip), project, ffprobe)
        length = float(info.get("format", {}).get("duration", 0))
        if length > 0:
            measured.append((clip.name, length))
    seed = args.seed if args.seed is not None else random.SystemRandom().randint(0, 2**32 - 1)
    if args.clip:
        chosen = (gameplay_dir / args.clip).resolve()
        if chosen.parent != gameplay_dir.resolve() or not chosen.is_file():
            raise ValueError("--clip must name an existing file directly inside assets/gameplay")
        length = next((length for name, length in measured if name == chosen.name), None)
        if length is None or length < render_duration:
            raise ValueError("Selected gameplay clip is too short for the requested segment")
        start = args.start if args.start is not None else random.Random(seed).uniform(0, max(0, length - render_duration))
        if start < 0 or start + render_duration > length:
            raise ValueError("Selected gameplay start and duration do not fit in the clip")
        warning = False
    else:
        if args.start is not None:
            raise ValueError("--start requires --clip")
        try:
            clip_name, start, warning = choose_segment(measured, render_duration, _recent(project), seed)
        except ValueError as exc:
            raise ValueError(f"No gameplay clip in {gameplay_dir} can fit the requested segment") from exc
        chosen = gameplay_dir / clip_name
    if warning:
        print("Warning: all candidate gameplay segments overlap one of the last five project segments.", file=sys.stderr)

    music_dir = _asset_folder("music")
    tracks = sorted((p for p in music_dir.iterdir() if p.suffix.lower() in {".mp3", ".wav", ".m4a", ".aac", ".flac"}), key=lambda p: p.name.lower()) if music_dir.is_dir() else []
    music = tracks[random.Random(seed).randrange(len(tracks))].name if tracks and not args.no_music else None
    music_path = str(music_dir / music) if music else None
    if not tracks and not args.no_music:
        print(f"Warning: no music file found in {music_dir}; continuing with voice only.", file=sys.stderr)

    write_ass(words, config, str(project / "captions.ass"))
    fonts = project / "assets" / "fonts"
    command = build_command(ffmpeg=ffmpeg, duration=render_duration, gameplay=str(chosen),
                            start=start, music=music_path, use_music=not args.no_music, ass_file="captions.ass",
                            fonts_dir=fonts.relative_to(project).as_posix() if fonts.is_dir() else None,
                            settings=config, encoder="libx264", preview=args.preview)
    available = _encoders(ffmpeg, project)
    preferred = [name for name in config["encoder_preference"] if name in available]
    if not preferred:
        raise RuntimeError("FFmpeg has neither configured H.264 encoder (h264_nvenc or libx264)")
    encoder = preferred[0]
    command = build_command(ffmpeg=ffmpeg, duration=render_duration, gameplay=str(chosen),
                            start=start, music=music_path, use_music=not args.no_music, ass_file="captions.ass",
                            fonts_dir=fonts.relative_to(project).as_posix() if fonts.is_dir() else None,
                            settings=config, encoder=encoder, preview=args.preview)
    try:
        run_process(command, project)
    except RuntimeError:
        if encoder != "h264_nvenc" or "libx264" not in available:
            raise
        print("NVENC failed; retrying once with libx264.", file=sys.stderr)
        encoder = "libx264"
        command = build_command(ffmpeg=ffmpeg, duration=render_duration, gameplay=str(chosen),
                                start=start, music=music_path, use_music=not args.no_music, ass_file="captions.ass",
                                fonts_dir=fonts.relative_to(project).as_posix() if fonts.is_dir() else None,
                                settings=config, encoder=encoder, preview=args.preview)
        run_process(command, project)
    output = "preview.mp4" if args.preview else "final.mp4"
    if args.preview:
        validate_render(probe(output, project, ffprobe), render_duration)
    else:
        validate_render(probe(output, project, ffprobe), voice_duration + float(config["tail_sec"]))
        script["status"] = "video_pending_approval"
        (project / "script.json").write_text(json.dumps(script, indent=2) + "\n", encoding="utf-8")
        metadata = {"chosen_clip": chosen.name, "start": start, "duration": voice_duration + float(config["tail_sec"]),
                    "music_track": music, "encoder": encoder, "seed": seed, "settings": config,
                    "created_at": datetime.now(timezone.utc).isoformat()}
        (project / "video.json").write_text(json.dumps(metadata, indent=2) + "\n", encoding="utf-8")
    print(f"Created {output} using {encoder}.")


def approve(project_arg: str) -> None:
    project = Path(project_arg).resolve()
    script_path = project / "script.json"
    script = _read_json(script_path)
    if script.get("status") != "video_pending_approval":
        raise ValueError('Approve requires script.json status "video_pending_approval"')
    script["status"] = "video_approved"
    script_path.write_text(json.dumps(script, indent=2) + "\n", encoding="utf-8")
    print("Video approved.")


def main() -> int:
    parser = argparse.ArgumentParser(prog="python -m stations.video")
    commands = parser.add_subparsers(dest="command", required=True)
    run = commands.add_parser("run")
    run.add_argument("project")
    run.add_argument("--preview", action="store_true")
    run.add_argument("--clip")
    run.add_argument("--start", type=float)
    run.add_argument("--seed", type=int)
    run.add_argument("--no-music", action="store_true")
    run.add_argument("--force", action="store_true")
    approval = commands.add_parser("approve")
    approval.add_argument("project")
    args = parser.parse_args()
    try:
        if args.command == "run":
            run_station(args)
        else:
            approve(args.project)
    except (ValueError, RuntimeError, OSError) as exc:
        print(f"Video station error: {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
