"""Validation for model-produced story scripts."""


class ScriptValidationError(ValueError):
    """Raised when an LLM response cannot be saved as a script."""


REQUIRED_FIELDS = ("hook", "narration", "caption_text", "hashtags")
SPEAKING_WORDS_PER_SECOND = 3.0


def validate_script(data: object) -> dict:
    """Check required fields and compute duration from spoken word count."""
    if not isinstance(data, dict):
        raise ScriptValidationError("LLM response must be a JSON object.")

    missing = [field for field in REQUIRED_FIELDS if field not in data]
    if missing:
        raise ScriptValidationError("Missing required field(s): " + ", ".join(missing))

    if not isinstance(data["hook"], str) or not data["hook"].strip():
        raise ScriptValidationError("The hook must be a non-empty string.")
    if not isinstance(data["narration"], str):
        raise ScriptValidationError("Narration must be a string.")
    if not isinstance(data["caption_text"], str):
        raise ScriptValidationError("Caption text must be a string.")
    if not isinstance(data["hashtags"], list) or not all(
        isinstance(tag, str) for tag in data["hashtags"]
    ):
        raise ScriptValidationError("Hashtags must be a list of strings.")

    word_count = len(data["narration"].split())
    if not 100 <= word_count <= 150:
        raise ScriptValidationError(
            f"Narration has {word_count} words; it must have 100-150 words."
        )

    result = dict(data)
    result["estimated_duration_sec"] = round(word_count / SPEAKING_WORDS_PER_SECOND)
    return result
