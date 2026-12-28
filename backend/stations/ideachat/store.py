"""Locked, atomic local storage for serialized idea series."""

import json
import shutil
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path

from .settings import CONFIG, validate_settings

ROOT = Path(__file__).resolve().parents[3] / "data" / "series"
LOCK = threading.Lock()


def valid_id(value: str) -> bool:
    try:
        parsed = uuid.UUID(value)
    except (ValueError, TypeError, AttributeError):
        return False
    return str(parsed) == value.lower()


def path_for(series_id: str) -> Path:
    if not valid_id(series_id): raise ValueError("Invalid series id")
    return ROOT / (series_id + ".json")


def _read(path: Path) -> dict | None:
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
        if not isinstance(value, dict): raise ValueError("not an object")
        return value
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        if path.exists(): shutil.copy2(path, path.with_suffix(path.suffix + ".bak"))
        return None


def list_series() -> list[dict]:
    with LOCK:
        if not ROOT.is_dir(): return []
        values = [value for path in ROOT.glob("*.json") if (value := _read(path)) is not None]
        return sorted(values, key=lambda item: item.get("created_at", ""), reverse=True)


def save_series(idea: dict, settings: dict) -> dict:
    settings = validate_settings(settings)
    parts = []
    for part in idea["parts"]:
        row = {"n": part["n"], "title": part["title"], "beats": part["beats"], "project_id": None, "status": "planned"}
        row["resolution" if part.get("resolution") else "cliffhanger"] = part.get("resolution") or part["cliffhanger"]
        parts.append(row)
    result = {"id": str(uuid.uuid4()), "title": idea["title"], "genre": idea["genre"], "account": settings["account"], "tone": settings["tone"], "parts_total": len(parts), "seconds_per_part": settings["seconds_per_part"], "bible": idea["bible"], "parts": parts, "created_at": datetime.now(timezone.utc).isoformat()}
    with LOCK:
        ROOT.mkdir(parents=True, exist_ok=True)
        existing = [path for path in ROOT.glob("*.json") if _read(path) is not None]
        max_series = CONFIG["limits"]["max_series"]
        while len(existing) >= max_series:
            oldest = min(existing, key=lambda path: path.stat().st_mtime)
            oldest.unlink()
            existing.remove(oldest)
        target = path_for(result["id"])
        temporary = target.with_suffix(".tmp")
        temporary.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        temporary.replace(target)
    return result


def get_series(series_id: str) -> dict | None:
    target = path_for(series_id)
    with LOCK: return _read(target) if target.exists() else None


def delete_series(series_id: str) -> bool:
    target = path_for(series_id)
    with LOCK:
        if not target.exists(): return False
        target.unlink()
        return True
