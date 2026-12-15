"""Build and validate local post kits without contacting Instagram."""

from __future__ import annotations

import json
import math
import shutil
import subprocess
from fractions import Fraction
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
from stations.video.main import _asset_folder

REPO_ROOT = _asset_folder("..").resolve()
BACKEND = REPO_ROOT / "backend"
CONFIG_PATH = BACKEND / "config" / "postkit.json"
POST_STATES = {"kit_ready", "scheduled_in_instagram", "posted", "skipped"}
RESULT_FIELDS = {"logged_at", "label", "views", "likes", "comments", "shares", "saves", "avg_watch_sec", "follows"}


def config() -> dict:
    return json.loads(CONFIG_PATH.read_text(encoding="utf-8"))


def build_caption(script: dict, settings: dict | None = None) -> str:
    settings = settings or config()
    chunks = [str(script.get("caption_text", "")).strip()]
    if script.get("ai_label_needed"):
        chunks.append(str(settings["caption_ai_note"]).strip())
    tags = script.get("hashtags", [])
    tags = [str(tag).strip() for tag in tags if str(tag).strip()]
    chunks.append(" ".join(tags[:int(settings["max_hashtags"])]))
    return "\n\n".join(part for part in chunks if part)


def _valid_time(value: str | None, timezone_name: str) -> bool:
    if value is None:
        return True
    try:
        ZoneInfo(timezone_name)
        parsed = datetime.fromisoformat(value)
        return parsed.tzinfo is not None and parsed.utcoffset() is not None
    except (ValueError, TypeError, ZoneInfoNotFoundError):
        return False


def validate_post(post: dict, settings: dict | None = None) -> None:
    settings = settings or config()
    if not isinstance(post, dict) or post.get("state") not in POST_STATES:
        raise ValueError("post state is invalid")
    for key in ("planned_at", "instagram_scheduled_at", "posted_at"):
        if not _valid_time(post.get(key), settings["timezone"]):
            raise ValueError(f"{key} must be ISO 8601 with an offset and valid {settings['timezone']} timezone")
    url = post.get("instagram_url")
    if url is not None and not (isinstance(url, str) and url.startswith(("https://www.instagram.com/", "https://instagram.com/"))):
        raise ValueError("instagram_url must start with https://www.instagram.com/ or https://instagram.com/")
    if not isinstance(post.get("caption"), str) or len(post["caption"]) > int(settings["max_caption_chars"]):
        raise ValueError("caption exceeds the configured character limit")
    if not isinstance(post.get("account"), str) or not isinstance(post.get("notes"), str):
        raise ValueError("account and notes must be strings")
    if not isinstance(post.get("checklist", {}), dict) or any(type(value) is not bool for value in post.get("checklist", {}).values()):
        raise ValueError("checklist values must be booleans")


def validate_results(entries: list) -> None:
    if not isinstance(entries, list):
        raise ValueError("results must be a list")
    for entry in entries:
        if not isinstance(entry, dict) or not isinstance(entry.get("label"), str) or not entry["label"].strip():
            raise ValueError("each result requires a label")
        if not isinstance(entry.get("logged_at"), str) or not _valid_time(entry["logged_at"], "UTC"):
            raise ValueError("logged_at must be ISO 8601 with an offset")
        for key in ("views", "likes", "comments", "shares", "saves"):
            if key not in entry:
                raise ValueError(f"{key} is required")
        for key in ("views", "likes", "comments", "shares", "saves", "follows"):
            if key in entry and entry[key] is not None and (type(entry[key]) is not int or entry[key] < 0):
                raise ValueError(f"{key} must be a non-negative integer")
        value = entry.get("avg_watch_sec")
        if value is not None and (type(value) not in (int, float) or not math.isfinite(value) or value < 0):
            raise ValueError("avg_watch_sec must be a non-negative number")


def preflight(folder: Path) -> list[str]:
    """Report every publishing failure. A missing video is the only kit blocker."""
    errors = []
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    if script.get("status") not in {"video_approved", "scheduled", "posted"}:
        errors.append("Video must be approved before preparing a post kit")
    video = folder / "final.mp4"
    if not video.is_file():
        errors.append("final.mp4 is missing")
    else:
        if video.stat().st_size >= 1_000_000_000:
            errors.append("Video must be under 1 GB")
    ffprobe = shutil.which("ffprobe") if video.is_file() else None
    if video.is_file() and not ffprobe:
        errors.append("ffprobe is not available on PATH")
    elif video.is_file():
        try:
            run = subprocess.run([ffprobe, "-v", "error", "-show_streams", "-show_format", "-of", "json", str(video)],
                                 capture_output=True, text=True, timeout=60, check=False)
            if run.returncode:
                errors.append("ffprobe could not inspect final.mp4")
            else:
                data = json.loads(run.stdout)
                streams = data.get("streams", [])
                v = next((s for s in streams if s.get("codec_type") == "video"), {})
                a = next((s for s in streams if s.get("codec_type") == "audio"), {})
                fmt = data.get("format", {}).get("format_name", "")
                if not any(name in fmt.split(",") for name in ("mp4", "mov")): errors.append("Video container must be MP4 or MOV")
                if v.get("codec_name") not in {"h264", "hevc"}: errors.append("Video codec must be H.264 or HEVC")
                if a.get("codec_name") != "aac": errors.append("Audio codec must be AAC")
                try:
                    width, height = int(v["width"]), int(v["height"])
                    if width * 16 != height * 9: errors.append("Video must be vertical 9:16")
                except (KeyError, TypeError, ValueError): errors.append("Video dimensions could not be verified")
                try:
                    rate = float(Fraction(v.get("avg_frame_rate", "0/1")))
                    if not 23 <= rate <= 60: errors.append("Frame rate must be 23 to 60 fps")
                except (ZeroDivisionError, TypeError, ValueError): errors.append("Frame rate could not be verified")
                try:
                    duration = float(data.get("format", {}).get("duration", 0))
                    if not 3 <= duration <= 900: errors.append("Video duration must be 3 seconds to 15 minutes")
                except (TypeError, ValueError): errors.append("Video duration could not be verified")
        except (OSError, subprocess.TimeoutExpired, json.JSONDecodeError):
            errors.append("ffprobe could not inspect final.mp4")
    try:
        path = folder / "post.json"
        post = json.loads(path.read_text(encoding="utf-8")) if path.exists() else read_post(folder)
        if len(post.get("caption", "")) > int(config()["max_caption_chars"]):
            errors.append("Caption exceeds the configured character limit")
    except (OSError, json.JSONDecodeError, AttributeError, TypeError):
        errors.append("Caption could not be read")
    return errors


def read_post(folder: Path) -> dict:
    path = folder / "post.json"
    if path.exists():
        post = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(post, dict):
            raise ValueError("post.json must contain an object")
        defaults = {"caption": "", "account": "", "planned_at": None, "state": "kit_ready",
                    "instagram_scheduled_at": None, "instagram_url": None, "posted_at": None,
                    "notes": "", "checklist": {}}
        return {**defaults, **post}
    script = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    post = {"caption": build_caption(script), "account": "", "planned_at": None, "state": "kit_ready",
            "instagram_scheduled_at": None, "instagram_url": None, "posted_at": None, "notes": "", "checklist": {}}
    return post


def prepare_kit(folder: Path) -> tuple[dict, list[str]]:
    """Persist the editable kit even when preflight reports fixable issues."""
    post = read_post(folder)
    (folder / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return post, preflight(folder)


def write_post(folder: Path, post: dict) -> dict:
    validate_post(post)
    (folder / "post.json").write_text(json.dumps(post, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return post


def read_results(folder: Path) -> list:
    path = folder / "results.json"
    results = json.loads(path.read_text(encoding="utf-8")) if path.exists() else []
    validate_results(results)
    return results


def write_results(folder: Path, results: list) -> list:
    validate_results(results)
    (folder / "results.json").write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return results
