"""Post kit validation tests; do not contact Instagram or inspect real media."""

import json
from pathlib import Path

import pytest

from stations.postkit import core


def test_caption_builder_adds_note_and_trims_hashtags():
    settings = {"caption_ai_note": "AI-generated story.", "max_hashtags": 2}
    assert core.build_caption({"caption_text": "A story", "ai_label_needed": True,
                               "hashtags": ["#one", "#two", "#three"]}, settings) == "A story\n\nAI-generated story.\n\n#one #two"


def test_caption_builder_omits_ai_note_when_not_needed():
    assert core.build_caption({"caption_text": "Text", "hashtags": ["#x"]},
                              {"caption_ai_note": "AI", "max_hashtags": 30}) == "Text\n\n#x"


def test_preflight_reports_caption_limit_even_without_video(tmp_path, monkeypatch):
    (tmp_path / "script.json").write_text(json.dumps({"status": "video_approved"}))
    (tmp_path / "post.json").write_text(json.dumps({"caption": "x" * 2201}))
    assert "final.mp4 is missing" in core.preflight(tmp_path)
    assert "Caption exceeds the configured character limit" in core.preflight(tmp_path)


def test_post_validation_rejects_bad_url_and_time():
    post = {"state": "kit_ready", "caption": "", "instagram_url": "http://instagram.com/reel/x"}
    with pytest.raises(ValueError, match="instagram_url"):
        core.validate_post(post)
    post["instagram_url"] = None
    post["planned_at"] = "2026-12-16T19:00:00"
    with pytest.raises(ValueError, match="planned_at"):
        core.validate_post(post)


@pytest.mark.parametrize("key,value", [("views", -1), ("likes", -1), ("comments", -1),
                                        ("shares", -1), ("saves", -1), ("follows", -1),
                                        ("avg_watch_sec", -0.1)])
def test_results_reject_negative_numbers(key, value):
    entry = {"label": "day 1", "logged_at": "2026-12-16T19:00:00+05:30",
             "views": 1, "likes": 1, "comments": 1, "shares": 1, "saves": 1}
    entry[key] = value
    with pytest.raises(ValueError):
        core.validate_results([entry])


def test_results_require_integers_for_counts():
    with pytest.raises(ValueError, match="non-negative integer"):
        core.validate_results([{"label": "day 1", "logged_at": "2026-12-16T19:00:00+05:30", "views": 2.5,
                                "likes": 0, "comments": 0, "shares": 0, "saves": 0}])


def _probe(monkeypatch, payload):
    monkeypatch.setattr(core.shutil, "which", lambda _: "ffprobe")
    monkeypatch.setattr(core.subprocess, "run", lambda *a, **k: type("Result", (), {"returncode": 0, "stdout": json.dumps(payload)})())


def test_preflight_reports_each_media_failure(tmp_path, monkeypatch):
    (tmp_path / "script.json").write_text(json.dumps({"status": "script_pending"}))
    (tmp_path / "final.mp4").write_bytes(b"small")
    _probe(monkeypatch, {"streams": [{"codec_type": "video", "codec_name": "vp9", "width": 1920, "height": 1080,
                                      "avg_frame_rate": "15/1"},
                         {"codec_type": "audio", "codec_name": "opus"}],
                        "format": {"format_name": "webm", "duration": "2"}})
    errors = core.preflight(tmp_path)
    assert len(errors) >= 7
    assert any("approved" in e for e in errors)
    assert any("container" in e for e in errors)
    assert any("H.264" in e for e in errors)
    assert any("AAC" in e for e in errors)
    assert any("9:16" in e for e in errors)
    assert any("Frame rate" in e for e in errors)
    assert any("duration" in e for e in errors)


def test_preflight_missing_video_is_a_reported_failure(tmp_path):
    (tmp_path / "script.json").write_text(json.dumps({"status": "video_approved"}))
    assert "final.mp4 is missing" in core.preflight(tmp_path)


def test_preflight_reports_missing_ffprobe(tmp_path, monkeypatch):
    (tmp_path / "script.json").write_text(json.dumps({"status": "video_approved"}))
    (tmp_path / "final.mp4").write_bytes(b"small")
    monkeypatch.setattr(core.shutil, "which", lambda _: None)
    assert "ffprobe is not available on PATH" in core.preflight(tmp_path)


def test_preflight_reports_file_size(tmp_path, monkeypatch):
    (tmp_path / "script.json").write_text(json.dumps({"status": "video_approved"}))
    video = tmp_path / "final.mp4"
    with video.open("wb") as stream: stream.truncate(1_000_000_000)
    _probe(monkeypatch, {"streams": [], "format": {"format_name": "", "duration": "0"}})
    assert "Video must be under 1 GB" in core.preflight(tmp_path)


def test_post_validator_rejects_unknown_timezone(monkeypatch):
    monkeypatch.setattr(core, "config", lambda: {"timezone": "Not/AZone", "max_caption_chars": 2200})
    with pytest.raises(ValueError, match="planned_at"):
        core.validate_post({"state": "kit_ready", "planned_at": "2026-12-16T19:00:00+05:30", "caption": ""})
