"""Deterministic extraction of Idea Chat commands and settings."""

import re

from .settings import CONFIG, validate_settings

_WORDS = {**CONFIG["number_words"], "a": 1, "an": 1}


def _number(text: str) -> int | None:
    if text.isdigit():
        return int(text)
    return _WORDS.get(text.casefold())


def parse_brief(text: str, current_settings: object = None) -> dict:
    original = str(text or "")
    settings = validate_settings(current_settings)
    understood = []
    warnings = []
    spans = []
    count_matches = list(re.finditer(r"\b(\d+|one|two|three|four|five|six|seven|eight|nine|ten)\s+(?:ideas?|stories)\b", original, re.I))
    part_matches = list(re.finditer(r"\b(\d+|one|two|three|four|five|six|seven|eight)\s*(?:-\s*part|parts?|episodes?)\b", original, re.I))
    sec_matches = list(re.finditer(r"\b(\d+)\s*(?:seconds?\b|s\b)(?:\s+per\s+part)?", original, re.I))
    for key, matches, low, high, label in (("count", count_matches, 1, 10, "ideas"), ("parts", part_matches, 1, 8, "parts"), ("seconds_per_part", sec_matches, 34, 50, "seconds per part")):
        if not matches:
            continue
        vals = [_number(m.group(1)) for m in matches]
        vals = [v for v in vals if v is not None]
        if not vals:
            continue
        if len(set(vals)) > 1:
            warnings.append(f"Conflicting {label} values found; using the last one ({vals[-1]}).")
        value = vals[-1]
        if value < low or value > high:
            warnings.append(f"I can do {low} to {high} {label}; using the nearest limit.")
        settings[key] = min(high, max(low, value))
        understood.append(f"{label}: {settings[key]}")
        spans.extend(m.span() for m in matches)
    lower = original.casefold()
    for genre, synonyms in CONFIG["genres"].items():
        found = next((s for s in sorted(synonyms, key=len, reverse=True) if re.search(r"(?<!\w)" + re.escape(s) + r"(?!\w)", lower)), None)
        if found:
            settings["genre"] = genre.title() if genre != "sci-fi" else "Sci-fi"
            understood.append(f"genre: {settings['genre']}")
            for match in re.finditer(r"(?<!\w)" + re.escape(found) + r"(?!\w)", lower): spans.append(match.span())
            break
    for tone in sorted(CONFIG.get("tones", []), key=len, reverse=True):
        if re.search(r"(?<!\w)" + re.escape(tone) + r"(?!\w)", lower):
            settings["tone"] = tone
            understood.append(f"tone: {tone}")
            for match in re.finditer(r"(?<!\w)" + re.escape(tone) + r"(?!\w)", lower): spans.append(match.span())
            break
    wants_generate = bool(re.search(r"\b(generate|go|start|make)\b", lower))
    if wants_generate:
        understood.append("generate")
        for match in re.finditer(r"\b(generate|go|start|make)\b", lower): spans.append(match.span())
    # Remove understood ranges while preserving all other user wording as notes.
    chars = list(original)
    for start, end in spans:
        chars[start:end] = " " * (end - start)
    notes = re.sub(r"\s+", " ", "".join(chars)).strip()[:CONFIG["limits"]["max_notes_chars"]]
    settings = validate_settings(settings)
    return {"settings": settings, "understood": understood, "warnings": warnings, "notes": notes, "wants_generate": wants_generate}
