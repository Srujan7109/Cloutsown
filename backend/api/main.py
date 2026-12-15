"""Local dashboard API backed by project folders on disk."""

from __future__ import annotations

import json
import os
import re
import shutil
import threading
from datetime import datetime, timedelta, timezone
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

app = FastAPI(title="Reelflow local dashboard")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_methods=["GET", "POST", "PUT"],
    allow_headers=["*"],
)

PROJECTS = controller.PROJECTS.resolve()
JOB_LOCK = threading.Lock()
JOB = {"state": "idle", "project": None, "action": None, "step": None,
       "started_at": None, "finished_at": None, "error": None, "failed_station": None}
SUGGESTIONS_PATH = controller.BACKEND.parent / "data" / "suggestions.json"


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
    except (OSError, json.JSONDecodeError):
        return None


def _project_summary(folder: Path) -> dict:
    reason = _script_error(folder)
    if reason:
        return {"id": folder.name, "status": "invalid", "reason": reason}
    script = _script(folder)
    status = script.get("status", "unknown")
    voice = _read_json(folder, "voice.json")
    video = _read_json(folder, "video.json")
    needs = {"script_pending": "approve_script", "video_pending_approval": "approve_video"}.get(status)
    return {
        "id": folder.name, "genre": script.get("genre", ""), "idea": script.get("idea", ""),
        "status": status, "created_at": script.get("created_at", ""), "hook": script.get("hook", ""),
        "video_duration_sec": (video or {}).get("duration", (video or {}).get("duration_sec")) if isinstance(video, dict) else None,
        "has_video": (folder / "final.mp4").is_file(), "needs_action": needs,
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
    while not controller.detect_gate(folder) and _script(folder).get("status") != "video_approved":
        JOB["step"] = controller.STEPS.get(_script(folder).get("status"), "pipeline")
        controller.advance_non_gate_step(folder)


@app.get("/api/health")
def health() -> dict:
    config = json.loads((controller.BACKEND / "config" / "models.json").read_text(encoding="utf-8"))
    env = dotenv_values(controller.REPO_ROOT / ".env")
    def has_key(provider: str) -> bool:
        name = config["providers"][provider]["key_env"]
        return bool(os.environ.get(name) or env.get(name))
    return {"ffmpeg": bool(shutil.which("ffmpeg")), "ffprobe": bool(shutil.which("ffprobe")),
            "models": {provider: config["providers"][provider]["model"] for provider in ("gemini", "groq")},
            "gemini_key": has_key("gemini"), "groq_key": has_key("groq")}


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
                   "files": sorted(p.name for p in folder.iterdir() if p.is_file()),
                   "next_action": {"script_pending": "approve_script", "video_pending_approval": "approve_video"}.get(result["status"], "advance")})
    return result


@app.post("/api/projects", status_code=202)
def create_project(payload: NewProject) -> dict:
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
def video(project_id: str, request: Request):
    folder = _project_path(project_id)
    path = (folder / "final.mp4").resolve()
    if path.parent != folder or not path.is_file():
        raise HTTPException(404, detail={"error": "final.mp4 not found"})
    size = path.stat().st_size
    range_header = request.headers.get("range")
    if not range_header:
        return StreamingResponse(path.open("rb"), media_type="video/mp4", headers={"Accept-Ranges": "bytes", "Content-Length": str(size)})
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
                             headers={"Accept-Ranges": "bytes", "Content-Range": f"bytes {start}-{end}/{size}", "Content-Length": str(length)})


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
    days = [(today - timedelta(days=offset)).isoformat() for offset in reversed(range(14))]
    return {"total": len(valid), "invalid": invalid_count, "by_status": status_counts, "by_genre": genres,
            "per_day": [{"date": day, "count": day_counts.get(day, 0)} for day in days],
            "average_narration_words": round(sum(words) / len(words), 1) if words else 0,
            "average_voice_duration_sec": round(sum(durations) / len(durations), 1) if durations else 0,
            "posted": status_counts.get("posted", 0)}


def _validated_suggestions(raw: str) -> list[dict]:
    value = json.loads(raw)
    if not isinstance(value, list) or len(value) != 5:
        raise ValueError("Response must be a JSON array of exactly five ideas")
    result = []
    seen = set()
    for item in value:
        if not isinstance(item, dict) or not isinstance(item.get("genre"), str) or not item["genre"].strip() or not isinstance(item.get("idea"), str) or not item["idea"].strip():
            raise ValueError("Every idea must contain non-empty genre and idea strings")
        idea = item["idea"].strip()
        if idea.casefold() in seen:
            raise ValueError("Ideas must be distinct")
        seen.add(idea.casefold())
        result.append({"genre": item["genre"].strip(), "idea": idea})
    return result


@app.get("/api/suggestions")
def suggestions() -> dict:
    try:
        return json.loads(SUGGESTIONS_PATH.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {"generated_at": None, "provider": None, "ideas": []}


@app.post("/api/suggestions/generate")
def generate_suggestions(payload: SuggestRequest) -> dict:
    _require_idle()
    context = [{"genre": item["genre"], "hook": item["hook"]} for item in [_project_summary(p) for p in _all_projects()][:10]]
    prompt_template = (controller.BACKEND / "config" / "suggestions_prompt.md").read_text(encoding="utf-8")
    prompt = prompt_template.format(projects=json.dumps(context, ensure_ascii=False))
    error = None
    for _ in range(2):
        try:
            raw, _model = generate_text(payload.provider, prompt)
            ideas = _validated_suggestions(raw)
            break
        except (LLMError, ValueError, json.JSONDecodeError) as exc:
            error = exc
            if isinstance(exc, LLMError):
                raise HTTPException(502, detail={"error": str(exc)}) from exc
            prompt += f"\nPrevious response invalid: {exc}. Return corrected JSON array only."
    else:
        raise HTTPException(502, detail={"error": f"Could not generate valid suggestions: {error}"})
    result = {"generated_at": datetime.now(timezone.utc).isoformat(), "provider": payload.provider, "ideas": ideas}
    SUGGESTIONS_PATH.parent.mkdir(parents=True, exist_ok=True)
    SUGGESTIONS_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return result
