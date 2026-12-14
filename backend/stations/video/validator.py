"""Input and rendered-media validation."""

from __future__ import annotations


def validate_words(words: list[dict]) -> None:
    previous_start = -1.0
    previous_end = -1.0
    for index, item in enumerate(words):
        try:
            start, end = float(item["start"]), float(item["end"])
            text = str(item["word"]).strip()
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"Caption word {index} needs word, start, and end") from exc
        if not text or start < 0 or end <= start or start < previous_start + 0.01 or start < previous_end:
            raise ValueError(f"Caption word {index} has invalid text or timestamps")
        previous_start = start
        previous_end = end


def validate_render(probe: dict, expected_duration: float) -> None:
    streams = probe.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video or not audio:
        raise ValueError("Rendered video must contain both video and audio streams")
    if int(video.get("width", 0)) != 1080 or int(video.get("height", 0)) != 1920:
        raise ValueError("Rendered video must be 1080x1920")
    duration = float(probe.get("format", {}).get("duration", 0))
    if abs(duration - expected_duration) > 0.3:
        raise ValueError(f"Rendered duration {duration:.2f}s differs from expected {expected_duration:.2f}s")
