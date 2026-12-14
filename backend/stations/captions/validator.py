import math
import re


class CaptionsValidationError(ValueError):
    """Caption words or timestamps are invalid."""


def validate_words(words: list[dict], audio_duration_sec: float) -> list[dict]:
    if not isinstance(words, list) or not words:
        raise CaptionsValidationError("Transcription returned no words.")
    if not isinstance(audio_duration_sec, (int, float)) or not math.isfinite(audio_duration_sec) or audio_duration_sec <= 0:
        raise CaptionsValidationError("Audio duration must be a positive number.")

    cleaned = []
    previous_start = -1.0
    previous_end = 0.0
    for index, item in enumerate(words, start=1):
        if not isinstance(item, dict) or not isinstance(item.get("word"), str) or not item["word"].strip():
            raise CaptionsValidationError(f"Word {index} must have non-empty text.")
        start, end = item.get("start"), item.get("end")
        if any(not isinstance(t, (int, float)) or isinstance(t, bool) or not math.isfinite(t) for t in (start, end)):
            raise CaptionsValidationError(f"Word {index} must have numeric start and end times.")
        start, end = float(start), float(end)
        if start < 0 or end < start:
            raise CaptionsValidationError(f"Word {index} has invalid times: start must be >= 0 and end >= start.")
        if start < previous_start:
            raise CaptionsValidationError(f"Word {index} starts before the previous word; timestamps go backwards.")
        overlap = previous_end - start
        if overlap > 0.05:
            raise CaptionsValidationError(f"Word {index} overlaps the previous word by {overlap:.3f}s (more than 0.05s).")
        if overlap > 0:
            start = previous_end
            if end < start:
                raise CaptionsValidationError(f"Word {index} is shorter than the overlap that needs adjustment.")
        cleaned.append({"word": item["word"], "start": start, "end": end})
        previous_start, previous_end = start, end

    difference = abs(cleaned[-1]["end"] - audio_duration_sec)
    if difference > 1.5:
        raise CaptionsValidationError(
            f"Last word ends at {cleaned[-1]['end']:.2f}s, but voice duration is "
            f"{audio_duration_sec:.2f}s (difference {difference:.2f}s; maximum is 1.5s)."
        )
    return cleaned


def count_words(text: str) -> int:
    return len(re.findall(r"\b[\w]+(?:['’][\w]+)*\b", text, flags=re.UNICODE))
