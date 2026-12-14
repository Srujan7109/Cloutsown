import json
import re
from pathlib import Path


def prepare_text(text: str, pronunciations_path: Path) -> str:
    """Normalize narration spacing and replace configured written terms."""
    if not isinstance(text, str) or not text.strip():
        raise ValueError("Narration must be a non-empty string.")
    pronunciations = json.loads(pronunciations_path.read_text(encoding="utf-8"))
    prepared = re.sub(r"\s+", " ", text).strip()
    for written, spoken in pronunciations.items():
        prepared = re.sub(
            rf"(?<!\w){re.escape(written)}(?!\w)",
            lambda _: spoken,
            prepared,
            flags=re.IGNORECASE,
        )
    return prepared
