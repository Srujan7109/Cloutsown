"""FFmpeg process helpers and filter construction."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path


def run_process(command: list[str], cwd: Path, timeout: int = 1800) -> str:
    try:
        result = subprocess.run(command, cwd=cwd, capture_output=True, text=True,
                                timeout=timeout, check=False)
    except subprocess.TimeoutExpired as exc:
        tail = (exc.stderr or b"").decode(errors="replace") if isinstance(exc.stderr, bytes) else (exc.stderr or "")
        raise RuntimeError(f"Command timed out after {timeout}s: {' '.join(command[:3])}\n{tail.splitlines()[-8:]}") from exc
    if result.returncode:
        tail = "\n".join((result.stderr or "").splitlines()[-12:])
        raise RuntimeError(f"Command failed ({result.returncode}): {' '.join(command[:3])}\n{tail}")
    return result.stdout


def probe(path: str, cwd: Path, ffprobe: str) -> dict:
    output = run_process([ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", path], cwd, 60)
    try:
        return json.loads(output)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"ffprobe returned invalid JSON for {path}") from exc


def build_command(*, ffmpeg: str, duration: float, gameplay: str, start: float,
                  music: str | None, use_music: bool, ass_file: str, fonts_dir: str | None,
                  settings: dict, encoder: str, preview: bool) -> list[str]:
    width, height = settings["width"], settings["height"]
    command = [ffmpeg, "-hide_banner", "-y", "-i", "voice.mp3", "-ss", f"{start:.6f}",
               "-i", gameplay]
    if music and use_music:
        command += ["-stream_loop", "-1", "-i", music]
    crop = (f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},setsar=1,fps={settings['fps']}")
    subtitle = f"subtitles=filename='{ass_file}'"
    if fonts_dir:
        subtitle += f":fontsdir='{fonts_dir}'"
    filters = [f"[1:v]{crop},{subtitle}[v]"]
    if music and use_music:
        fade_in = float(settings["music"]["fade_in_sec"])
        fade_out = float(settings["music"]["fade_out_sec"])
        out_at = max(0, duration - fade_out)
        filters += [f"[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[voice]",
                    f"[2:a]volume={settings['music']['volume']},afade=t=in:st=0:d={fade_in},afade=t=out:st={out_at}:d={fade_out}[music]",
                    "[voice][music]amix=inputs=2:duration=first:dropout_transition=0[a]"]
    else:
        filters += ["[0:a]loudnorm=I=-16:TP=-1.5:LRA=11[a]"]
    command += ["-filter_complex", ";".join(filters), "-map", "[v]", "-map", "[a]",
                "-t", f"{duration:.6f}", "-c:v", encoder]
    if encoder == "libx264":
        command += ["-preset", "veryfast", "-crf", str(settings["quality"])]
    else:
        command += ["-cq", str(settings["quality"]), "-b:v", "0"]
    command += ["-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", settings["audio_bitrate"],
                "-movflags", "+faststart"]
    if preview:
        command += ["-t", "8"]
    command += ["preview.mp4" if preview else "final.mp4"]
    return command
