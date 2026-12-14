"""ASS subtitle generation."""

from __future__ import annotations

from .planner import group_words


def ass_time(seconds: float) -> str:
    centiseconds = max(0, round(seconds * 100))
    hours, rem = divmod(centiseconds, 360000)
    minutes, rem = divmod(rem, 6000)
    secs, cs = divmod(rem, 100)
    return f"{hours}:{minutes:02d}:{secs:02d}.{cs:02d}"


def _escape(text: str) -> str:
    return text.replace("\\", r"\\").replace("{", r"\{").replace("}", r"\}")


def write_ass(words: list[dict], settings: dict, output: str = "captions.ass") -> None:
    cfg = settings["caption"]
    width, height = settings["width"], settings["height"]
    lines = [
        "[Script Info]", "ScriptType: v4.00+", f"PlayResX: {width}",
        f"PlayResY: {height}", "WrapStyle: 2", "ScaledBorderAndShadow: yes", "",
        "[V4+ Styles]",
        "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
        f"Style: Default,{cfg['font']},{cfg['font_size']},{cfg['primary_color']},{cfg['primary_color']},{cfg['outline_color']},&H80000000,1,0,0,0,100,100,0,0,1,{cfg['outline_px']},0,5,60,60,0,1",
        "", "[Events]",
        "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"
    ]
    groups = group_words(words, int(cfg["max_words_per_line"]))
    for group_index, group in enumerate(groups):
        displayed = [str(item["word"]).upper() if cfg.get("uppercase") else str(item["word"]) for item in group]
        for index, word in enumerate(group):
            start = float(word["start"])
            if index + 1 < len(group):
                end = float(group[index + 1]["start"])
            elif group_index + 1 < len(groups):
                end = min(float(word["end"]) + 0.25, float(groups[group_index + 1][0]["start"]))
            else:
                end = float(word["end"]) + 0.25
            end = max(start + 0.01, end)
            parts = []
            for j, token in enumerate(displayed):
                color = cfg["highlight_color"] if j == index else cfg["primary_color"]
                parts.append(r"{\c" + color + "}" + _escape(token))
            content = " ".join(parts)
            lines.append(f"Dialogue: 0,{ass_time(start)},{ass_time(end)},Default,,0,0,0,,{{\\an5\\pos({width // 2},{cfg['vertical_position']})}}{content}")
    with open(output, "w", encoding="utf-8-sig", newline="\n") as file:
        file.write("\n".join(lines) + "\n")
