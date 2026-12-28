"""Local dashboard API backed by project folders on disk."""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path
from typing import Literal
from zoneinfo import ZoneInfo

from dotenv import dotenv_values
from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from pipeline import controller
from stations.llm import LLMError, generate_text
from stations.script.generator import edit_script
from stations.script.validator import ScriptValidationError
from stations.postkit import core as postkit
from stations.ideachat import generator as ideachat_generator
from stations.ideachat import parser as ideachat_parser
from stations.ideachat import store as series_store
from stations.ideachat.settings import CONFIG as IDEACHAT_CONFIG, validate_settings as validate_ideachat_settings

app = FastAPI(title="Reelflow local dashboard")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

PROJECTS = controller.PROJECTS.resolve()
JOB_LOCK = threading.Lock()
JOB = {"state": "idle", "project": None, "action": None, "step": None,
       "started_at": None, "finished_at": None, "error": None, "failed_station": None}
SUGGESTIONS_PATH = controller.BACKEND.parent / "data" / "suggestions.json"
IDEACHAT_LAST_CALL = 0.0
IDEACHAT_CALL_LOCK = threading.Lock()



@app.on_event("startup")
def ensure_projects_directory() -> None:
    PROJECTS.mkdir(parents=True, exist_ok=True)


class NewProject(BaseModel):
    genre: str = Field(min_length=1)
    idea: str = Field(min_length=1)
    summary: str | None = None
    provider: Literal["gemini", "groq"] = "gemini"


class EditScript(BaseModel):
    hook: str
    narration: str
    caption_text: str
    hashtags: list[str]


class SuggestRequest(BaseModel):
    provider: Literal["gemini", "groq"] = "gemini"


class PostEdit(BaseModel):
    caption: str | None = None
    planned_at: str | None = None
    notes: str | None = None
    account: str | None = None
    checklist: dict[str, bool] | None = None


class PostMark(BaseModel):
    state: Literal["scheduled", "posted", "skipped", "undo"]
    instagram_scheduled_at: str | None = None
    instagram_url: str | None = None
    posted_at: str | None = None


class ResultEntry(BaseModel):
    label: str
    views: int
    likes: int
    comments: int
    shares: int
    saves: int
    avg_watch_sec: float | None = None
    follows: int | None = None
    logged_at: str | None = None


class IdeaParseRequest(BaseModel):
    text: str = ""
    settings: dict = Field(default_factory=dict)


class IdeaGenerateRequest(BaseModel):
    provider: Literal["gemini", "groq"] = "gemini"
    settings: dict = Field(default_factory=dict)
    notes: str = ""


class IdeaRefineRequest(BaseModel):
    provider: Literal["gemini", "groq"] = "gemini"
    settings: dict = Field(default_factory=dict)
    ideas: list[dict]
    instruction: str


class SeriesRequest(BaseModel):
    idea: dict
    settings: dict = Field(default_factory=dict)


def _script(folder: Path) -> dict:
    try:
        value = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as exc:
        raise HTTPException(404, detail={"error": "script.json is missing or invalid"}) from exc
    if not isinstance(value, dict):
        raise HTTPException(404, detail={"error": "script.json must contain an object"})
    return value


def _script_error(folder: Path) -> str | None:
    try:
        value = json.loads((folder / "script.json").read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return "script.json is missing or invalid"
    if not isinstance(value, dict):
        return "script.json must contain an object"
    return None


def _project_path(project_id: str) -> Path:
    if not project_id or project_id in {".", ".."} or Path(project_id).name != project_id or "/" in project_id or "\\" in project_id:
        raise HTTPException(400, detail={"error": "Invalid project id"})
    target = (PROJECTS / project_id).resolve()
    try:
        target.relative_to(PROJECTS)
    except ValueError as exc:
        raise HTTPException(400, detail={"error": "Invalid project id"}) from exc
    if not target.is_dir():
        raise HTTPException(404, detail={"error": "Project not found"})
    return target


def _read_json(folder: Path, filename: str) -> dict | list | None:
    try:
        return json.loads((folder / filename).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return None


def _project_summary(folder: Path) -> dict:
    reason = _script_error(folder)
    if reason:
        return {"id": folder.name, "status": "invalid", "reason": reason}
    script = _script(folder)
    status = script.get("status", "unknown")
    voice = _read_json(folder, "voice.json")
    video = _read_json(folder, "video.json")
    post = _read_json(folder, "post.json")
    results = _read_json(folder, "results.json")
    latest = results[-1] if isinstance(results, list) and results and isinstance(results[-1], dict) else None
    needs = {"script_pending": "approve_script", "video_pending_approval": "approve_video"}.get(status)
    return {
        "id": folder.name, "genre": script.get("genre", ""), "idea": script.get("idea", ""),
        "status": status, "created_at": script.get("created_at", ""), "hook": script.get("hook", ""),
        "video_duration_sec": (video or {}).get("duration", (video or {}).get("duration_sec")) if isinstance(video, dict) else None,
        "has_video": (folder / "final.mp4").is_file(), "needs_action": needs,
        "post_state": post.get("state", "kit_ready") if isinstance(post, dict) else "kit_ready",
        "planned_at": post.get("planned_at") if isinstance(post, dict) else None,
        "latest_results": latest,
    }


def _all_projects() -> list[Path]:
    if not PROJECTS.is_dir():
        return []
    folders = [p for p in PROJECTS.iterdir() if p.is_dir()]
    valid = [p for p in folders if not _script_error(p)]
    invalid = [p for p in folders if _script_error(p)]
    valid.sort(key=lambda p: str(_script(p).get("created_at", "")), reverse=True)
    return valid + sorted(invalid, key=lambda p: p.name)


def _job_running() -> bool:
    return JOB["state"] == "running"


def _start_job(project: str, action: str, operation) -> None:
    with JOB_LOCK:
        if _job_running():
            raise HTTPException(409, detail={"error": "Another project job is already running"})
        JOB.update(state="running", project=project, action=action, step=action,
                   started_at=datetime.now(timezone.utc).isoformat(), finished_at=None,
                   error=None, failed_station=None)
    threading.Thread(target=_run_job, args=(project, action, operation), daemon=True).start()


def _run_job(project: str, action: str, operation) -> None:
    folder = None
    previous_status = None
    try:
        if project != "new":
            folder = _project_path(project)
            previous_status = _script(folder).get("status")
        operation()
        JOB.update(state="done", step=None)
    except Exception as exc:
        if folder is not None and previous_status is not None:
            try:
                data = _script(folder)
                data["status"] = previous_status
                (folder / "script.json").write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
            except (OSError, HTTPException):
                pass
        JOB.update(state="failed", error=str(exc), failed_station=JOB.get("step") or action, step=None)
    finally:
        JOB["finished_at"] = datetime.now(timezone.utc).isoformat()


def _run_until_gate(folder: Path) -> None:
    while not controller.detect_gate(folder) and _script(folder).get("status") not in {"video_approved", "scheduled", "posted"}:
        JOB["step"] = controller.STEPS.get(_script(folder).get("status"), "pipeline")
        controller.advance_non_gate_step(folder)


@app.get("/api/health")
def health() -> dict:
    config = json.loads((controller.BACKEND / "config" / "models.json").read_text(encoding="utf-8"))
    env = dotenv_values(controller.REPO_ROOT / ".env")
    def has_key(provider: str) -> bool:
        name = config["providers"][provider]["key_env"]
        return bool(os.environ.get(name) or env.get(name))
    def count_assets(folder: Path, extensions: set[str]) -> int:
        if not folder.is_dir():
            return 0
        return sum(1 for path in folder.rglob("*") if path.is_file() and path.suffix.lower() in extensions)
    return {"ffmpeg": bool(shutil.which("ffmpeg")), "ffprobe": bool(shutil.which("ffprobe")),
            "models": {provider: config["providers"][provider]["model"] for provider in ("gemini", "groq")},
            "gemini_key": has_key("gemini"), "groq_key": has_key("groq"),
            "gameplay_clips": count_assets(controller.REPO_ROOT / "assets" / "gameplay", {".mp4", ".mov", ".mkv", ".webm", ".avi"}),
            "music_tracks": count_assets(controller.REPO_ROOT / "assets" / "music", {".mp3", ".wav", ".m4a", ".aac", ".ogg", ".flac"})}


@app.get("/api/projects")
def projects() -> list[dict]:
    return [_project_summary(folder) for folder in _all_projects()]


@app.get("/api/projects/{project_id}")
def project_detail(project_id: str) -> dict:
    folder = _project_path(project_id)
    result = _project_summary(folder)
    if result["status"] == "invalid":
        return result
    result.update({"script": _script(folder), "voice": _read_json(folder, "voice.json"),
                   "video": _read_json(folder, "video.json"),
                   "post": postkit.read_post(folder), "results": postkit.read_results(folder),
                   "postkit_settings": postkit.config(),
                   "files": sorted(p.name for p in folder.iterdir() if p.is_file()),
                   "next_action": {"script_pending": "approve_script", "video_pending_approval": "approve_video"}.get(result["status"], "advance")})
    return result


@app.post("/api/projects", status_code=202)
def create_project(payload: NewProject) -> dict:
    return _start_project(payload)


def _start_project(payload: NewProject, after_success=None) -> dict:
    def operation():
        JOB["step"] = "script"
        before = {p.resolve() for p in PROJECTS.iterdir() if p.is_dir()} if PROJECTS.exists() else set()
        try:
            folder, _ = __import__("stations.script.generator", fromlist=["generate_script"]).generate_script(
                payload.genre, payload.idea, payload.summary, payload.provider)
        except Exception:
            after = [p for p in PROJECTS.iterdir() if p.is_dir() and p.resolve() not in before]
            for created in after:
                try:
                    created.rmdir()
                except OSError:
                    pass
            raise
        JOB["project"] = folder.name
        _run_until_gate(folder)
        if after_success:
            after_success()
    _start_job("new", "create", operation)
    return {"state": "running", "project": "new", "action": "create"}


@app.post("/api/projects/{project_id}/advance", status_code=202)
def advance(project_id: str) -> dict:
    folder = _project_path(project_id)
    _start_job(project_id, "advance", lambda: _run_until_gate(folder))
    return {"state": "running", "project": project_id, "action": "advance"}


@app.post("/api/projects/{project_id}/script/approve")
def script_approve(project_id: str) -> dict:
    _require_idle()
    try:
        return controller.approve_script(_project_path(project_id))
    except controller.PipelineError as exc:
        raise HTTPException(409, detail={"error": str(exc)}) from exc


@app.post("/api/projects/{project_id}/script/regenerate", status_code=202)
def script_regenerate(project_id: str) -> dict:
    folder = _project_path(project_id)
    if _script(folder).get("status") != "script_pending":
        raise HTTPException(409, detail={"error": "Script can only be regenerated while status is script_pending"})
    def operation():
        JOB["step"] = "script"
        controller.regenerate_script(folder)
    _start_job(project_id, "script_regenerate", operation)
    return {"state": "running", "project": project_id, "action": "script_regenerate"}


def _require_idle() -> None:
    if _job_running():
        raise HTTPException(409, detail={"error": "Another project job is already running"})


@app.put("/api/projects/{project_id}/script")
def script_edit(project_id: str, payload: EditScript) -> dict:
    _require_idle()
    folder = _project_path(project_id)
    try:
        edited = edit_script(folder, payload.model_dump())
    except ScriptValidationError as exc:
        raise HTTPException(422, detail={"error": str(exc)}) from exc
    except RuntimeError as exc:
        raise HTTPException(409, detail={"error": str(exc)}) from exc
    return edited


@app.post("/api/projects/{project_id}/video/approve")
def video_approve(project_id: str) -> dict:
    _require_idle()
    try:
        return controller.approve_video(_project_path(project_id))
    except (controller.PipelineError, ValueError) as exc:
        raise HTTPException(409, detail={"error": str(exc)}) from exc


@app.post("/api/projects/{project_id}/video/rerender", status_code=202)
def video_rerender(project_id: str) -> dict:
    folder = _project_path(project_id)
    if controller.detect_gate(folder) != "video":
        raise HTTPException(409, detail={"error": "Video can only be re-rendered while status is video_pending_approval"})
    def operation():
        JOB["step"] = "video"
        controller.rerender_video(folder)
    _start_job(project_id, "video_rerender", operation)
    return {"state": "running", "project": project_id, "action": "video_rerender"}


@app.get("/api/jobs/current")
def current_job() -> dict:
    return dict(JOB)


@app.get("/api/projects/{project_id}/video")
def video(project_id: str, request: Request, download: int = 0):
    folder = _project_path(project_id)
    path = (folder / "final.mp4").resolve()
    if path.parent != folder or not path.is_file():
        raise HTTPException(404, detail={"error": "final.mp4 not found"})
    size = path.stat().st_size
    range_header = request.headers.get("range")
    disposition = {"Content-Disposition": f'attachment; filename="{project_id}.mp4"'} if download else {}
    if not range_header:
        return StreamingResponse(path.open("rb"), media_type="video/mp4", headers={"Accept-Ranges": "bytes", "Content-Length": str(size), **disposition})
    match = re.fullmatch(r"bytes=(\d*)-(\d*)", range_header.strip())
    if not match:
        raise HTTPException(416, detail={"error": "Invalid byte range"}, headers={"Content-Range": f"bytes */{size}"})
    if not match.group(1):
        suffix = int(match.group(2) or 0)
        start = max(0, size - suffix)
        end = size - 1
    else:
        start = int(match.group(1))
        end = min(int(match.group(2) or size - 1), size - 1)
    if start >= size or end < start:
        raise HTTPException(416, detail={"error": "Range not satisfiable"}, headers={"Content-Range": f"bytes */{size}"})
    length = end - start + 1
    def chunks():
        with path.open("rb") as source:
            source.seek(start)
            remaining = length
            while remaining:
                chunk = source.read(min(64 * 1024, remaining))
                if not chunk:
                    break
                remaining -= len(chunk)
                yield chunk
    return StreamingResponse(chunks(), status_code=206, media_type="video/mp4",
                             headers={"Accept-Ranges": "bytes", "Content-Range": f"bytes {start}-{end}/{size}", "Content-Length": str(length), **disposition})


def _postkit_error(exc: Exception):
    raise HTTPException(422, detail={"error": str(exc)}) from exc


@app.get("/api/projects/{project_id}/post")
def get_post(project_id: str) -> dict:
    folder = _project_path(project_id)
    try:
        return postkit.read_post(folder)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        _postkit_error(exc)


@app.put("/api/projects/{project_id}/post")
def put_post(project_id: str, payload: PostEdit) -> dict:
    folder = _project_path(project_id)
    try:
        post = postkit.read_post(folder)
        for key, value in payload.model_dump(exclude_unset=True).items(): post[key] = value
        return postkit.write_post(folder, post)
    except (ValueError, OSError, json.JSONDecodeError) as exc:
        _postkit_error(exc)


@app.post("/api/projects/{project_id}/post/mark")
def mark_post(project_id: str, payload: PostMark) -> dict:
    folder = _project_path(project_id)
    script = _script(folder)
    post = postkit.read_post(folder)
    old_status = script.get("status")
    if payload.state == "undo":
        if old_status == "posted":
            script["status"] = "scheduled"
            post["posted_at"] = None
        elif old_status == "scheduled":
            script["status"] = "video_approved"
            post["instagram_scheduled_at"] = None
        else: raise HTTPException(409, detail={"error": "There is no post status to undo"})
        post["state"] = "scheduled_in_instagram" if script["status"] == "scheduled" else "kit_ready"
    elif payload.state == "scheduled":
        if old_status != "video_approved": raise HTTPException(409, detail={"error": "Only an approved video can be marked scheduled"})
        script["status"], post["state"] = "scheduled", "scheduled_in_instagram"
        post["instagram_scheduled_at"] = payload.instagram_scheduled_at
    elif payload.state == "posted":
        if old_status not in {"video_approved", "scheduled"}: raise HTTPException(409, detail={"error": "Only an approved or scheduled video can be marked posted"})
        script["status"], post["state"] = "posted", "posted"
        post["posted_at"] = payload.posted_at or datetime.now(ZoneInfo(postkit.config()["timezone"])).isoformat()
    else:
        post["state"] = "skipped"
    if payload.instagram_url is not None: post["instagram_url"] = payload.instagram_url
    try:
        postkit.write_post(folder, post)
    except ValueError as exc:
        _postkit_error(exc)
    (folder / "script.json").write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return post


@app.get("/api/projects/{project_id}/results")
def get_results(project_id: str) -> list:
    try: return postkit.read_results(_project_path(project_id))
    except (ValueError, OSError, json.JSONDecodeError) as exc: _postkit_error(exc)


@app.post("/api/projects/{project_id}/results", status_code=201)
def add_result(project_id: str, payload: ResultEntry) -> list:
    try:
        folder = _project_path(project_id)
        entries = postkit.read_results(folder)
        entry = payload.model_dump(exclude_none=True)
        entry.setdefault("logged_at", datetime.now(ZoneInfo(postkit.config()["timezone"])).isoformat())
        entries.append(entry)
        return postkit.write_results(folder, entries)
    except (ValueError, OSError, json.JSONDecodeError) as exc: _postkit_error(exc)


@app.put("/api/projects/{project_id}/results/{index}")
def edit_result(project_id: str, index: int, payload: ResultEntry) -> list:
    try:
        entries = postkit.read_results(_project_path(project_id))
        if index < 0 or index >= len(entries): raise HTTPException(404, detail={"error": "Result entry not found"})
        entries[index] = payload.model_dump(exclude_none=True)
        entries[index].setdefault("logged_at", datetime.now(ZoneInfo(postkit.config()["timezone"])).isoformat())
        return postkit.write_results(_project_path(project_id), entries)
    except (ValueError, OSError, json.JSONDecodeError) as exc: _postkit_error(exc)


@app.delete("/api/projects/{project_id}/results/{index}")
def delete_result(project_id: str, index: int) -> list:
    folder = _project_path(project_id)
    entries = postkit.read_results(folder)
    if index < 0 or index >= len(entries): raise HTTPException(404, detail={"error": "Result entry not found"})
    entries.pop(index)
    return postkit.write_results(folder, entries)


@app.get("/api/schedule")
def schedule() -> list[dict]:
    settings = postkit.config()
    now = datetime.now(ZoneInfo(settings["timezone"]))
    items = []
    for folder in _all_projects():
        if _script_error(folder): continue
        post = _read_json(folder, "post.json")
        if not isinstance(post, dict) or not post.get("planned_at"): continue
        try:
            planned = datetime.fromisoformat(post["planned_at"])
            overdue = planned + timedelta(minutes=int(settings["reminder_grace_minutes"])) < now and post.get("state") not in {"posted", "skipped"}
        except (TypeError, ValueError): continue
        items.append({"id": folder.name, "genre": _script(folder).get("genre", ""), "hook": _script(folder).get("hook", ""),
                      "status": _script(folder).get("status"), "post_state": post.get("state"), "planned_at": post["planned_at"], "overdue": overdue})
    return sorted(items, key=lambda item: datetime.fromisoformat(item["planned_at"]).astimezone(timezone.utc))


@app.get("/api/calendar")
def calendar(month: str) -> list[dict]:
    if not re.fullmatch(r"\d{4}-(0[1-9]|1[0-2])", month or ""):
        raise HTTPException(400, detail={"error": "Month must use YYYY-MM"})
    year, month_number = map(int, month.split("-"))
    try:
        month_start = datetime.combine(date(year, month_number, 1), datetime.min.time(), ZoneInfo("Asia/Kolkata"))
    except ValueError as exc:
        raise HTTPException(400, detail={"error": "Invalid month"}) from exc
    month_end = datetime.combine(date(year + (month_number == 12), month_number % 12 + 1, 1), datetime.min.time(), ZoneInfo("Asia/Kolkata"))
    settings = postkit.config()
    now = datetime.now(ZoneInfo("Asia/Kolkata"))
    events: list[dict] = []

    def add(folder: Path, script: dict, post: dict, kind: str, value) -> None:
        if not value or not isinstance(value, str):
            return
        try:
            at = datetime.fromisoformat(value)
            at = at.replace(tzinfo=ZoneInfo("Asia/Kolkata")) if at.tzinfo is None else at.astimezone(ZoneInfo("Asia/Kolkata"))
        except ValueError:
            return
        if month_start <= at < month_end:
            events.append({"project_id": folder.name, "hook": script.get("hook") or script.get("idea") or folder.name,
                           "kind": kind, "at": at.isoformat(), "status": script.get("status") or post.get("state") or "unknown"})

    for folder in _all_projects():
        if _script_error(folder):
            continue
        script = _script(folder)
        post = _read_json(folder, "post.json")
        if not isinstance(post, dict):
            continue
        planned = post.get("planned_at")
        overdue = False
        try:
            planned_dt = datetime.fromisoformat(planned) if isinstance(planned, str) else None
            if planned_dt:
                planned_dt = planned_dt.replace(tzinfo=ZoneInfo("Asia/Kolkata")) if planned_dt.tzinfo is None else planned_dt.astimezone(ZoneInfo("Asia/Kolkata"))
                overdue = planned_dt + timedelta(minutes=int(settings["reminder_grace_minutes"])) < now and post.get("state") not in {"posted", "skipped"}
        except (TypeError, ValueError, KeyError):
            pass
        add(folder, script, post, "overdue" if overdue else "planned", planned)
        add(folder, script, post, "scheduled", post.get("instagram_scheduled_at"))
        add(folder, script, post, "posted", post.get("posted_at"))
    return sorted(events, key=lambda item: item["at"])


@app.get("/api/analytics")
def analytics() -> dict:
    folders = _all_projects()
    items = [_project_summary(folder) for folder in folders]
    invalid_count = sum(item["status"] == "invalid" for item in items)
    valid = [(item, folder) for item, folder in zip(items, folders) if item["status"] != "invalid"]
    status_counts: dict[str, int] = {}
    genres: dict[str, int] = {}
    day_counts: dict[str, int] = {}
    words, durations = [], []
    today = datetime.now(ZoneInfo("Asia/Kolkata")).date()
    reel_rows, genre_rows, week_counts = [], {}, {}
    totals = {key: 0 for key in ("views", "likes", "comments", "shares", "saves")}
    for item, folder in valid:
        status_counts[item["status"]] = status_counts.get(item["status"], 0) + 1
        genres[item["genre"] or "Unknown"] = genres.get(item["genre"] or "Unknown", 0) + 1
        created = str(item["created_at"] or "")[:10]
        if created:
            day_counts[created] = day_counts.get(created, 0) + 1
        script = _script(folder)
        words.append(len(str(script.get("narration", "")).split()))
        voice = _read_json(folder, "voice.json")
        if isinstance(voice, dict) and isinstance(voice.get("duration_sec"), (int, float)):
            durations.append(float(voice["duration_sec"]))
        results = postkit.read_results(folder)
        latest = results[-1] if results else None
        if latest:
            row = {"id": folder.name, "genre": item["genre"] or "Unknown", "hook": item["hook"], **latest}
            reel_rows.append(row)
            for key in totals: totals[key] += int(latest.get(key, 0) or 0)
            genre_rows.setdefault(row["genre"], {"views": [], "avg_watch_sec": []})
            if latest.get("views") is not None: genre_rows[row["genre"]]["views"].append(latest["views"])
            if latest.get("avg_watch_sec") is not None: genre_rows[row["genre"]]["avg_watch_sec"].append(latest["avg_watch_sec"])
        posted = _read_json(folder, "post.json")
        stamp = (posted or {}).get("posted_at") if isinstance(posted, dict) else None
        if stamp:
            try:
                week = datetime.fromisoformat(stamp).date().isocalendar()
                key = f"{week.year}-W{week.week:02d}"
                week_counts[key] = week_counts.get(key, 0) + 1
            except ValueError: pass
    days = [(today - timedelta(days=offset)).isoformat() for offset in reversed(range(14))]
    return {"total": len(valid), "invalid": invalid_count, "by_status": status_counts, "by_genre": genres,
            "per_day": [{"date": day, "count": day_counts.get(day, 0)} for day in days],
            "average_narration_words": round(sum(words) / len(words), 1) if words else 0,
            "average_voice_duration_sec": round(sum(durations) / len(durations), 1) if durations else 0,
            "posted": status_counts.get("posted", 0), "reels": reel_rows, "totals": totals,
            "best_reel": max(reel_rows, key=lambda row: row.get("views", 0), default=None),
            "worst_reel": min(reel_rows, key=lambda row: row.get("views", 0), default=None),
            "genre_results": {genre: {"average_views": round(sum(values["views"])/len(values["views"]), 1) if values["views"] else 0,
                                       "average_watch_sec": round(sum(values["avg_watch_sec"])/len(values["avg_watch_sec"]), 1) if values["avg_watch_sec"] else 0}
                               for genre, values in genre_rows.items()},
            "reels_per_week": [{"week": week, "count": week_counts[week]} for week in sorted(week_counts)]}


def _validated_suggestions(raw: str) -> list[dict]:
    value = None
    decoder = json.JSONDecoder()
    cleaned = re.sub(r"```(?:json)?\s*|```", "", raw, flags=re.IGNORECASE)
    for index, character in enumerate(cleaned):
        if character not in "[{":
            continue
        try:
            candidate, _ = decoder.raw_decode(cleaned[index:])
        except json.JSONDecodeError:
            continue
        if isinstance(candidate, (list, dict)):
            value = candidate
            break
    if isinstance(value, dict):
        value = value.get("ideas")
    if not isinstance(value, list) or not 3 <= len(value) <= 8:
        raise ValueError("Response must contain between three and eight ideas")
    result = []
    seen = set()
    for item in value:
        if not isinstance(item, dict) or not isinstance(item.get("genre"), str) or not item["genre"].strip() or not isinstance(item.get("idea"), str) or not item["idea"].strip():
            raise ValueError("Every idea must contain non-empty genre and idea strings")
        idea = item["idea"].strip()
        if len(idea) > 300:
            raise ValueError("Each idea must be at most 300 characters")
        if idea.casefold() in seen:
            raise ValueError("Ideas must be distinct")
        seen.add(idea.casefold())
        result.append({"genre": item["genre"].strip(), "idea": idea})
    return result


@app.get("/api/suggestions")
def suggestions() -> dict:
    try:
        value = json.loads(SUGGESTIONS_PATH.read_text(encoding="utf-8"))
        if isinstance(value, dict) and isinstance(value.get("ideas"), list):
            value["ideas"] = _validated_suggestions(json.dumps(value["ideas"], ensure_ascii=False))
            return value
        raise ValueError("Invalid suggestions data")
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        if SUGGESTIONS_PATH.exists():
            backup = SUGGESTIONS_PATH.with_suffix(SUGGESTIONS_PATH.suffix + ".bak")
            shutil.copy2(SUGGESTIONS_PATH, backup)
        return {"generated_at": None, "provider": None, "ideas": []}


@app.post("/api/suggestions/generate")
def generate_suggestions(payload: SuggestRequest) -> dict:
    _require_idle()
    context = []
    for folder in _all_projects():
        if _script_error(folder):
            continue
        item = _project_summary(folder)
        latest = item.get("latest_results")
        context.append({"genre": item.get("genre") or "", "hook": item.get("hook") or "",
                        "latest_views": latest.get("views") if isinstance(latest, dict) else None})
        if len(context) == 10:
            break
    prompt_template = (controller.BACKEND / "config" / "suggestions_prompt.md").read_text(encoding="utf-8")
    prompt = prompt_template.format(projects=json.dumps(context, ensure_ascii=False))
    config = json.loads((controller.BACKEND / "config" / "models.json").read_text(encoding="utf-8"))
    model = config["providers"][payload.provider]["model"]
    try:
        raw, _returned_model = generate_text(payload.provider, prompt)
        try:
            ideas = _validated_suggestions(raw)
        except ValueError as first_error:
            raw, _returned_model = generate_text(payload.provider, prompt + "\n\nRepair instruction: Return only valid JSON with 3 to 8 objects, each with non-empty genre and idea strings; each idea must be at most 300 characters.")
            try:
                ideas = _validated_suggestions(raw)
            except ValueError as second_error:
                raise ValueError(f"Could not generate valid suggestions after repair: {second_error}") from first_error
    except LLMError as exc:
        match = re.search(r"request failed \(([^)]+)\):\s*(.*)$", str(exc))
        provider_status = match.group(1) if match else ("401" if "Missing " in str(exc) else "unknown")
        message = match.group(2) if match else str(exc)
        if provider_status == "429":
            message = "Quota is used up. Try the other provider. " + message
        raise HTTPException(502, detail={"provider": payload.provider, "model": model,
                                         "status": int(provider_status) if provider_status.isdigit() else provider_status,
                                         "http_status": 502, "message": message}) from exc
    except (ValueError, json.JSONDecodeError) as exc:
        raise HTTPException(502, detail={"provider": payload.provider, "model": model,
                                         "status": 502, "message": f"Could not generate valid suggestions: {exc}"}) from exc
    result = {"generated_at": datetime.now(timezone.utc).isoformat(), "provider": payload.provider, "ideas": ideas}
    SUGGESTIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUGGESTIONS_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result


def _ideachat_recent() -> list[dict]:
    recent = [{"title": item.get("title", ""), "hook": ""} for item in series_store.list_series()[:10]]
    for folder in _all_projects():
        if _script_error(folder):
            continue
        item = _project_summary(folder)
        recent.append({"title": item.get("idea", ""), "hook": item.get("hook", "")})
        if len(recent) >= 10:
            break
    return recent[:10]


def _ideachat_call(provider: str, operation):
    global IDEACHAT_LAST_CALL
    model_config = json.loads((controller.BACKEND / "config" / "models.json").read_text(encoding="utf-8"))["providers"][provider]
    with IDEACHAT_CALL_LOCK:
        now = time.monotonic()
        wait = 3.0 - (now - IDEACHAT_LAST_CALL)
        if wait > 0:
            raise HTTPException(429, detail={"provider": provider, "model": model_config["model"], "message": "Please wait 3 seconds between Idea Chat provider calls."})
        IDEACHAT_LAST_CALL = now
    try:
        return operation()
    except LLMError as exc:
        message = str(exc)
        match = re.search(r"request failed \(([^)]+)\):\s*(.*)$", message)
        raise HTTPException(502, detail={"provider": provider, "model": model_config["model"], "status": match.group(1) if match else 502, "message": match.group(2) if match else message}) from exc
    except ValueError as exc:
        raise HTTPException(502, detail={"provider": provider, "model": model_config["model"], "status": 502, "message": str(exc)}) from exc


@app.post("/api/ideachat/parse")
def ideachat_parse(payload: IdeaParseRequest) -> dict:
    return ideachat_parser.parse_brief(payload.text, payload.settings)


@app.post("/api/ideachat/generate")
def ideachat_generate(payload: IdeaGenerateRequest) -> dict:
    settings = validate_ideachat_settings(payload.settings)
    ideas = _ideachat_call(payload.provider, lambda: ideachat_generator.generate_ideas(payload.provider, settings, payload.notes, _ideachat_recent()))
    return {"provider": payload.provider, "model": json.loads((controller.BACKEND / "config" / "models.json").read_text(encoding="utf-8"))["providers"][payload.provider]["model"], "ideas": ideas}


@app.post("/api/ideachat/refine")
def ideachat_refine(payload: IdeaRefineRequest) -> dict:
    if len(payload.instruction) > 600:
        raise HTTPException(422, detail={"error": "Instruction must be at most 600 characters"})
    settings = validate_ideachat_settings(payload.settings)
    ideas = _ideachat_call(payload.provider, lambda: ideachat_generator.refine_ideas(payload.provider, settings, payload.ideas, payload.instruction, _ideachat_recent()))
    return {"provider": payload.provider, "model": json.loads((controller.BACKEND / "config" / "models.json").read_text(encoding="utf-8"))["providers"][payload.provider]["model"], "ideas": ideas}


@app.post("/api/series")
def create_series(payload: SeriesRequest) -> dict:
    settings = validate_ideachat_settings(payload.settings)
    try:
        idea = ideachat_generator.validate_ideas([payload.idea], {**settings, "count": 1, "parts": len(payload.idea.get("parts", []))})[0]
        return series_store.save_series(idea, settings)
    except (ValueError, TypeError, AttributeError) as exc:
        raise HTTPException(422, detail={"error": f"Invalid generated idea: {exc}"}) from exc


@app.get("/api/series")
def list_series() -> dict:
    return {"series": series_store.list_series()}


@app.get("/api/series/{series_id}")
def read_series(series_id: str) -> dict:
    try:
        value = series_store.get_series(series_id)
    except ValueError as exc:
        raise HTTPException(400, detail={"error": str(exc)}) from exc
    if value is None:
        raise HTTPException(404, detail={"error": "Series not found"})
    return value


@app.delete("/api/series/{series_id}")
def remove_series(series_id: str) -> dict:
    try:
        removed = series_store.delete_series(series_id)
    except ValueError as exc:
        raise HTTPException(400, detail={"error": str(exc)}) from exc
    if not removed:
        raise HTTPException(404, detail={"error": "Series not found"})
    return {"deleted": True, "id": series_id}
