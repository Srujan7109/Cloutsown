"""Idea Chat settings and limits."""

import json
from pathlib import Path

from stations.script.validator import SPEAKING_WORDS_PER_SECOND

CONFIG = json.loads((Path(__file__).resolve().parents[2] / "config" / "ideachat.json").read_text(encoding="utf-8"))


def validate_settings(value: object = None) -> dict:
    source = value if isinstance(value, dict) else {}
    defaults = CONFIG["defaults"]
    limits = CONFIG["limits"]
    result = {key: source.get(key, default) for key, default in defaults.items()}
    for key in ("count", "parts", "seconds_per_part"):
        spec = limits[key]
        try:
            number = int(source.get(key, spec["default"]))
        except (TypeError, ValueError):
            number = spec["default"]
        result[key] = min(spec["max"], max(spec["min"], number))
    result["words_per_part"] = round(result["seconds_per_part"] * SPEAKING_WORDS_PER_SECOND)
    result["words_per_part"] = min(150, max(100, result["words_per_part"]))
    return result
