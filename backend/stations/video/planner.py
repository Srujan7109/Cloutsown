"""Pure planning helpers for caption lines and gameplay segments."""

from __future__ import annotations

import random
import re


def group_words(words: list[dict], max_words: int = 3) -> list[list[dict]]:
    if max_words < 1:
        raise ValueError("max_words_per_line must be at least 1")
    groups: list[list[dict]] = []
    current: list[dict] = []
    for word in words:
        if current and re.search(r"[,.;:!?][\]\)}\"']*$", str(current[-1]["word"])):
            groups.append(current)
            current = []
        current.append(word)
        if len(current) >= max_words:
            groups.append(current)
            current = []
    if current:
        groups.append(current)
    return groups


def choose_segment(clips: list[tuple[str, float]], duration: float,
                   recent: list[tuple[str, float, float]], seed: int | None = None
                   ) -> tuple[str, float, bool]:
    """Choose a fitting (clip, start, overlap-warning) reproducibly by seed."""
    rng = random.Random(seed)
    options: list[tuple[str, float]] = []
    fallback: list[tuple[str, float]] = []
    for name, length in clips:
        if length + 1e-9 < duration:
            continue
        latest = max(0.0, length - duration)
        fallback.append((name, rng.uniform(0, latest) if latest else 0.0))
        blocked = sorted((max(0.0, old_start - duration), min(latest, old_end))
                         for old_name, old_start, old_end in recent if old_name == name
                         and old_start - duration < latest and old_end > 0)
        merged: list[list[float]] = []
        for left, right in blocked:
            if merged and left <= merged[-1][1]:
                merged[-1][1] = max(merged[-1][1], right)
            else:
                merged.append([left, right])
        free: list[tuple[float, float]] = []
        cursor = 0.0
        for left, right in merged:
            if left > cursor:
                free.append((cursor, left))
            cursor = max(cursor, right)
        if cursor < latest:
            free.append((cursor, latest))
        # Boundaries can share a point with a recent segment; sample inside each free interval.
        for left, right in free:
            if right > left:
                options.append((name, rng.uniform(left, right)))
        if not blocked:
            options.append((name, fallback[-1][1]))
    if not fallback:
        raise ValueError(f"No gameplay clip is long enough for a {duration:.2f}s segment")

    def overlaps(option: tuple[str, float]) -> bool:
        name, start = option
        end = start + duration
        return any(old_name == name and start < old_end and end > old_start
                   for old_name, old_start, old_end in recent)

    fresh = [item for item in options if not overlaps(item)]
    pool = fresh or fallback
    selected = pool[rng.randrange(len(pool))]
    return selected[0], selected[1], not bool(fresh)
