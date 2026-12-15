"""Create, validate, and save a story script."""

import json
import re
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from stations.llm import LLMError, generate_text
from stations.script.validator import ScriptValidationError, validate_script


BACKEND_DIR = Path(__file__).resolve().parents[2]
PROJECT_DIR = BACKEND_DIR.parent
PROMPT_PATH = BACKEND_DIR / "config" / "script_prompt.md"
PROJECTS_DIR = PROJECT_DIR / "projects"


class ScriptGenerationError(RuntimeError):
    """Raised when the model cannot produce a valid script."""


def _recent_hooks(exclude: Path | None = None) -> list[str]:
    hooks = []
    candidates = sorted(PROJECTS_DIR.glob("*/script.json"), key=lambda path: path.parent.name, reverse=True)
    for script_path in candidates:
        if exclude and script_path.parent.resolve() == exclude.resolve():
            continue
        try:
            script = json.loads(script_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        hook = script.get("hook") if isinstance(script, dict) else None
        if isinstance(hook, str) and hook.strip():
            hooks.append(hook.strip())
        if len(hooks) == 5:
            break
    return hooks


def _make_prompt(genre: str, idea: str, summary: str | None, hooks: list[str]) -> str:
    template = PROMPT_PATH.read_text(encoding="utf-8")
    recent = "\n".join(f"- {hook}" for hook in hooks) if hooks else "No existing hooks."
    return template.format(
        genre=genre,
        idea=idea,
        summary=summary or "Not provided.",
        recent_hooks=recent,
    )


def _parse_response(raw: str) -> object:
    cleaned = raw.strip()
    if cleaned.startswith("```"):
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", cleaned, flags=re.IGNORECASE)
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as exc:
        raise ScriptValidationError("LLM response was not valid JSON.") from exc


def _slug(idea: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", idea.lower()).strip("-")
    return (slug or "story")[:48].rstrip("-")


def generate_script(
    genre: str,
    idea: str,
    summary: str | None = None,
    provider: str = "gemini",
    project_folder: Path | None = None,
) -> tuple[Path, dict]:
    """Generate a story, retry one invalid response, and write script.json."""
    prompt = _make_prompt(genre, idea, summary, _recent_hooks(exclude=project_folder))
    last_error = None
    model = ""
    for attempt in range(2):
        try:
            raw, model = generate_text(provider, prompt)
            script = validate_script(_parse_response(raw))
            break
        except ScriptValidationError as exc:
            last_error = exc
            prompt += f"\nYour previous response was invalid: {exc} Return corrected JSON only."
    else:
        raise ScriptGenerationError(f"Script remained invalid after 2 attempts: {last_error}")

    created_at = datetime.now(ZoneInfo("Asia/Kolkata"))
    folder = project_folder or PROJECTS_DIR / (
        f"{created_at.strftime('%Y-%m-%d')}-stories-{_slug(idea)}"
    )
    folder.mkdir(parents=True, exist_ok=True)
    script.update(
        {
            "ai_label_needed": True,
            "status": "script_pending",
            "provider": provider,
            "model": model,
            "created_at": created_at.isoformat(timespec="seconds"),
            "genre": genre,
            "idea": idea,
        }
    )
    if summary:
        script["summary"] = summary
    output = folder / "script.json"
    output.write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return folder, script


def regenerate_script(project_folder: Path, provider: str = "gemini") -> dict:
    """Archive the current script, then write a new version in its folder."""
    script_path = project_folder / "script.json"
    try:
        old_script = json.loads(script_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ScriptGenerationError(f"Cannot read {script_path}: {exc}") from exc

    genre, idea = old_script.get("genre"), old_script.get("idea")
    if not isinstance(genre, str) or not isinstance(idea, str):
        raise ScriptGenerationError("Existing script is missing genre or idea; it cannot be regenerated.")

    version = 1
    while (project_folder / f"script.v{version}.json").exists():
        version += 1
    script_path.replace(project_folder / f"script.v{version}.json")
    try:
        _, script = generate_script(
            genre,
            idea,
            old_script.get("summary"),
            provider,
            project_folder=project_folder,
        )
    except (LLMError, ScriptGenerationError):
        (project_folder / f"script.v{version}.json").replace(script_path)
        raise
    return script


def edit_script(project_folder: Path, updates: dict) -> dict:
    """Validate and save owner edits without dropping project metadata."""
    script_path = project_folder / "script.json"
    try:
        script = json.loads(script_path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise ScriptGenerationError(f"Cannot read {script_path}: {exc}") from exc
    if script.get("status") != "script_pending":
        raise ScriptGenerationError("Script edits are only allowed while status is script_pending.")
    edited = validate_script({**script, **updates})
    script.update(edited)
    script_path.write_text(json.dumps(script, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    return script
