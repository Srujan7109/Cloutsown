"""Idea Chat generation and shape validation."""

import json
import re
from pathlib import Path

from stations.llm import generate_text
from .settings import validate_settings

PROMPT = Path(__file__).resolve().parents[2] / "config" / "ideachat_prompt.md"


def extract_json(raw: str) -> object:
    cleaned = re.sub(r"```(?:json)?\s*|```", "", str(raw), flags=re.I)
    decoder = json.JSONDecoder()
    for index, char in enumerate(cleaned):
        if char == "{":
            try:
                value, _ = decoder.raw_decode(cleaned[index:])
            except json.JSONDecodeError:
                continue
            return value
    raise ValueError("Response did not contain a JSON object")


def validate_ideas(value: object, settings: dict) -> list[dict]:
    if isinstance(value, dict): value = value.get("ideas")
    if not isinstance(value, list) or len(value) != settings["count"]:
        raise ValueError(f"Response must contain exactly {settings['count']} ideas")
    result, titles = [], set()
    for idea in value:
        if not isinstance(idea, dict): raise ValueError("Each idea must be an object")
        for field in ("title", "hook", "genre", "summary"):
            if not isinstance(idea.get(field), str) or not idea[field].strip(): raise ValueError(f"Each idea needs a non-empty {field}")
        title = idea["title"].strip()
        if title.casefold() in titles: raise ValueError("Idea titles must be unique")
        titles.add(title.casefold())
        if len(idea["summary"]) > 400: raise ValueError("Idea summaries must be at most 400 characters")
        bible = idea.get("bible")
        if not isinstance(bible, dict): raise ValueError("Each idea needs a story bible")
        for field in ("logline", "setting"):
            if not isinstance(bible.get(field), str) or not bible[field].strip(): raise ValueError(f"Story bible needs a non-empty {field}")
        if not isinstance(bible.get("characters"), list) or not bible["characters"]: raise ValueError("Story bible needs characters")
        for person in bible["characters"]:
            if not isinstance(person, dict) or any(not isinstance(person.get(k), str) or not person[k].strip() for k in ("name", "role", "traits")): raise ValueError("Each character needs name, role, and traits")
        if not isinstance(bible.get("facts_to_keep"), list) or not all(isinstance(x, str) and x.strip() for x in bible["facts_to_keep"]): raise ValueError("facts_to_keep must contain non-empty strings")
        parts = idea.get("parts")
        if not isinstance(parts, list) or len(parts) != settings["parts"]: raise ValueError(f"Each idea must have exactly {settings['parts']} parts")
        cleaned_parts = []
        for number, part in enumerate(parts, 1):
            if not isinstance(part, dict) or part.get("n") != number: raise ValueError("Parts must be numbered from 1 in order")
            for field in ("title", "beats"):
                if not isinstance(part.get(field), str) or not part[field].strip(): raise ValueError(f"Part {number} needs a non-empty {field}")
            final_field = "resolution" if number == len(parts) else "cliffhanger"
            if not isinstance(part.get(final_field), str) or not part[final_field].strip(): raise ValueError(f"Part {number} needs a non-empty {final_field}")
            if not 2 <= len(re.findall(r"[^.!?]+[.!?]", part["beats"])) <= 4: raise ValueError(f"Part {number} beats must have 2 to 4 sentences")
            cleaned_parts.append({"n": number, "title": part["title"].strip(), "beats": part["beats"].strip(), final_field: part[final_field].strip()})
        result.append({"title": title, "hook": idea["hook"].strip(), "genre": idea["genre"].strip(), "summary": idea["summary"].strip(), "bible": bible, "parts": cleaned_parts})
    return result


def _call(provider: str, settings: dict, notes: str, recent: object, task: str = "") -> list[dict]:
    safe_settings = validate_settings(settings)
    recent_text = json.dumps(recent if isinstance(recent, list) else [], ensure_ascii=False)
    template = PROMPT.read_text(encoding="utf-8")
    prompt = template.replace("{settings}", json.dumps(safe_settings, ensure_ascii=False)).replace("{notes}", notes).replace("{recent}", recent_text)
    if task: prompt += "\n\n" + task
    raw, _ = generate_text(provider, prompt)
    try:
        return validate_ideas(extract_json(raw), safe_settings)
    except ValueError as first:
        repair = prompt + "\n\nRepair the previous response. Return valid JSON matching every required field and constraint."
        raw, _ = generate_text(provider, repair)
        try:
            return validate_ideas(extract_json(raw), safe_settings)
        except ValueError as second:
            raise ValueError(f"Could not produce valid ideas after one repair: {second}") from first


def generate_ideas(provider: str, settings: dict, notes: str = "", recent: object = None) -> list[dict]:
    return _call(provider, settings, (notes or "")[:600], recent)


def refine_ideas(provider: str, settings: dict, ideas: list[dict], instruction: str, recent: object = None) -> list[dict]:
    if not isinstance(instruction, str) or not instruction.strip(): raise ValueError("Instruction is required")
    return _call(provider, settings, "", recent, "Revise these ideas according to the instruction.\nInstruction: " + instruction[:600] + "\nCurrent ideas: " + json.dumps(ideas, ensure_ascii=False))
