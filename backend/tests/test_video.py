import argparse
import json

import pytest

from stations.video.ass import ass_time, write_ass
from stations.video.main import approve, run_station
from stations.video.planner import choose_segment, group_words
from stations.video.runner import build_command
from stations.video.validator import validate_render, validate_words


def sample_words():
    return [
        {"word": "Wait,", "start": 0.0, "end": 0.3},
        {"word": "this", "start": 0.35, "end": 0.5},
        {"word": "works", "start": 0.55, "end": 0.9},
        {"word": "today.", "start": 1.0, "end": 1.4},
    ]


def test_group_words_breaks_at_maximum_and_punctuation():
    words = sample_words()
    assert [[item["word"] for item in group] for group in group_words(words, 3)] == [
        ["Wait,"], ["this", "works", "today."]
    ]


def test_ass_time_and_non_overlapping_events(tmp_path):
    assert ass_time(3661.239) == "1:01:01.24"
    settings = {
        "width": 1080, "height": 1920,
        "caption": {"font": "Arial", "font_size": 68, "primary_color": "&H00FFFFFF",
                    "highlight_color": "&H0000FFFF", "outline_color": "&H00000000",
                    "outline_px": 4, "vertical_position": 1120,
                    "max_words_per_line": 3, "uppercase": True},
    }
    path = tmp_path / "captions.ass"
    write_ass(sample_words(), settings, str(path))
    events = [line for line in path.read_text(encoding="utf-8-sig").splitlines() if line.startswith("Dialogue:")]
    intervals = [(ass_seconds(row.split(",", 3)[1]), ass_seconds(row.split(",", 3)[2])) for row in events]
    assert all(left[1] <= right[0] for left, right in zip(intervals, intervals[1:]))
    assert "WAIT," in events[0]


def ass_seconds(value):
    hours, minutes, rest = value.split(":")
    seconds, centiseconds = rest.split(".")
    return int(hours) * 3600 + int(minutes) * 60 + int(seconds) + int(centiseconds) / 100


def test_choose_segment_skips_short_clips_and_is_repeatable():
    clips = [("short.mp4", 4.0), ("long.mp4", 20.0)]
    assert choose_segment(clips, 8, [], seed=42) == choose_segment(clips, 8, [], seed=42)
    assert choose_segment(clips, 8, [], seed=42)[0] == "long.mp4"


def test_choose_segment_avoids_recent_segment_and_warns_when_impossible():
    selected = choose_segment([("clip.mp4", 30)], 5, [("clip.mp4", 0, 30)], seed=7)
    assert selected[2] is True
    assert selected[1] < 30 and selected[1] + 5 > 0


def test_choose_segment_finds_free_range_around_recent_use():
    selected = choose_segment([("clip.mp4", 60)], 5, [("clip.mp4", 0, 20)], seed=7)
    assert selected[2] is False
    assert selected[1] >= 20 or selected[1] + 5 <= 0


def test_command_crops_and_does_not_map_gameplay_audio():
    settings = {"width": 1080, "height": 1920, "fps": 30,
                "music": {"volume": 0.1, "fade_in_sec": 1, "fade_out_sec": 1.5},
                "quality": 21, "audio_bitrate": "192k"}
    command = build_command(ffmpeg="ffmpeg", duration=10, gameplay="assets/gameplay/g.mp4", start=2,
                            music=None, use_music=False, ass_file="captions.ass", fonts_dir=None,
                            settings=settings, encoder="libx264", preview=False)
    graph = command[command.index("-filter_complex") + 1]
    assert "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920" in graph
    assert "[1:a]" not in graph and "-map" in command and "[a]" in command
    assert command[command.index("-map") + 1] == "[v]"


def test_status_checks(tmp_path, monkeypatch):
    project = tmp_path / "project"
    project.mkdir()
    (project / "script.json").write_text('{"status":"voice_done"}', encoding="utf-8")
    monkeypatch.setattr("stations.video.main.shutil.which", lambda name: name)
    args = argparse.Namespace(project=str(project), force=False, preview=False, seed=None,
                              clip=None, start=None, no_music=False)
    with pytest.raises(ValueError, match="captions_done"):
        run_station(args)
    with pytest.raises(ValueError, match="video_pending_approval"):
        approve(str(project))


def test_word_and_render_validators():
    validate_words(sample_words())
    with pytest.raises(ValueError, match="invalid"):
        validate_words([{"word": "bad", "start": 2, "end": 1}])
    probe = {"streams": [{"codec_type": "video", "width": 1080, "height": 1920},
                         {"codec_type": "audio"}], "format": {"duration": "10"}}
    validate_render(probe, 10)
    with pytest.raises(ValueError, match="1080x1920"):
        validate_render({"streams": [{"codec_type": "video", "width": 640, "height": 480},
                                     {"codec_type": "audio"}], "format": {"duration": "10"}}, 10)


def test_asset_folder_uses_station_file_repo_root_not_project_or_cwd(tmp_path, monkeypatch):
    from stations.video.main import _asset_folder

    repo = tmp_path / "repo-root"
    station_file = repo / "backend" / "stations" / "video" / "main.py"
    station_file.parent.mkdir(parents=True)
    station_file.touch()
    gameplay = repo / "assets" / "gameplay"
    gameplay.mkdir(parents=True)
    project = tmp_path / "projects" / "reel"
    project.mkdir(parents=True)
    unrelated_cwd = tmp_path / "unrelated-cwd"
    unrelated_cwd.mkdir()
    monkeypatch.chdir(unrelated_cwd)

    found = _asset_folder("gameplay", code_file=station_file)

    assert found == gameplay.resolve()
    assert found.is_dir()
    assert found != project / "assets" / "gameplay"
