"""Persistent idea list and routes."""

from __future__ import annotations

import json
import shutil
import tempfile
import threading
from datetime import datetime, timezone
from pathlib import Path
from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from pipeline import controller

router = APIRouter()
IDEAS_PATH = controller.REPO_ROOT / "data" / "ideas.json"
IDEAS_LOCK = threading.RLock()


class IdeaInput(BaseModel):
    genre: str = Field(min_length=1)
    idea: str = Field(min_length=1, max_length=500)
    summary: str | None = Field(default=None, max_length=1000)
    account: str = "stories"
    source: Literal["manual", "suggestion"] = "manual"


class StartInput(BaseModel):
    provider: Literal["gemini", "groq"] = "gemini"


def _read() -> list[dict]:
    IDEAS_PATH.parent.mkdir(parents=True, exist_ok=True)
    try:
        value = json.loads(IDEAS_PATH.read_text(encoding="utf-8"))
        if not isinstance(value, list) or any(not isinstance(item, dict) for item in value):
            raise ValueError("Ideas data must be a JSON list of objects")
        return value
    except FileNotFoundError:
        return []
    except (OSError, UnicodeError, json.JSONDecodeError, ValueError):
        try:
            shutil.copy2(IDEAS_PATH, IDEAS_PATH.with_name("ideas.json.bak"))
        except OSError as exc:
            raise HTTPException(500, detail={"error": "Could not back up corrupt ideas data"}) from exc
        return []


def _write(items: list[dict]) -> None:
    IDEAS_PATH.parent.mkdir(parents=True, exist_ok=True)
    temporary = None
    try:
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=IDEAS_PATH.parent,
                                         prefix="ideas-", suffix=".tmp", delete=False) as stream:
            temporary = Path(stream.name)
            stream.write(json.dumps(items, ensure_ascii=False, indent=2) + "\n")
            stream.flush()
        temporary.replace(IDEAS_PATH)
    except OSError as exc:
        raise HTTPException(500, detail={"error": "Could not save ideas"}) from exc
    finally:
        if temporary is not None and temporary.exists():
            temporary.unlink()


def _validated_id(value: str) -> str:
    try:
        return str(UUID(value))
    except (ValueError, AttributeError) as exc:
        raise HTTPException(400, detail={"error": "Invalid idea id"}) from exc


def _index(items: list[dict], item_id: str) -> int:
    for index, item in enumerate(items):
        if item.get("id") == item_id:
            return index
    raise HTTPException(404, detail={"error": "Idea not found"})


@router.get("/api/ideas")
def list_ideas() -> list[dict]:
    with IDEAS_LOCK:
        return sorted(_read(), key=lambda item: item.get("created_at", ""), reverse=True)


@router.post("/api/ideas", status_code=201)
def create_idea(payload: IdeaInput) -> dict:
    with IDEAS_LOCK:
        items = _read()
        if len(items) >= 200:
            raise HTTPException(409, detail={"error": "Idea limit of 200 reached"})
        item = {"id": str(uuid4()), **payload.model_dump(),
                "created_at": datetime.now(timezone.utc).isoformat()}
        items.append(item)
        _write(items)
        return item


@router.put("/api/ideas/{item_id}")
def update_idea(item_id: str, payload: IdeaInput) -> dict:
    item_id = _validated_id(item_id)
    with IDEAS_LOCK:
        items = _read()
        index = _index(items, item_id)
        items[index] = {**items[index], **payload.model_dump()}
        _write(items)
        return items[index]


@router.delete("/api/ideas/{item_id}")
def delete_idea(item_id: str) -> dict:
    item_id = _validated_id(item_id)
    with IDEAS_LOCK:
        items = _read()
        index = _index(items, item_id)
        removed = items.pop(index)
        _write(items)
        return removed


@router.post("/api/ideas/{item_id}/start", status_code=202)
def start_idea(item_id: str, payload: StartInput):
    item_id = _validated_id(item_id)
    with IDEAS_LOCK:
        items = _read()
        idea = items[_index(items, item_id)]

    from api import main

    project = main.NewProject(genre=idea["genre"], idea=idea["idea"],
                              summary=idea.get("summary"), provider=payload.provider)

    def remove_on_success():
        with IDEAS_LOCK:
            remaining = _read()
            index = _index(remaining, item_id)
            remaining.pop(index)
            _write(remaining)

    return main._start_project(project, after_success=remove_on_success)
