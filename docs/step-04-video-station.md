# Step 4: Video station

## 1. What was built

A local command line station that combines narration, word captions, gameplay, and optional background music into a vertical video. It creates a short preview for caption tuning and a full video for approval.

## 2. How it works, step by step

1. The command checks the project status and required voice and caption files.
2. It measures available gameplay clips, skips clips that are too short, and chooses a segment that avoids the last five recorded projects when possible.
3. It groups caption words into short lines and writes highlighted word timing to an ASS subtitle file.
4. FFmpeg scales and center-crops gameplay, mixes normalized voice with quiet music, burns in captions, and encodes H.264/AAC.
5. The station checks the rendered dimensions, streams, and duration. A full run records its settings and changes status to `video_pending_approval`.

## 3. Files created and what each is for

- `backend/stations/video/`: planning, captions, FFmpeg, validation, and command line.
- `backend/config/video.json`: output and caption appearance settings.
- `backend/tests/test_video.py`: isolated tests with no real renders.
- Each project gets `captions.ass`, `final.mp4`, and `video.json`; previews use `preview.mp4`.
- `docs/step-04-video-station.md`: this guide.

## 4. How to run it

From `backend/`, install FFmpeg and ffprobe and make sure both are on PATH. Then run:

```powershell
python -m stations.video run ..\projects\YOUR-PROJECT --preview
python -m stations.video run ..\projects\YOUR-PROJECT
python -m stations.video approve ..\projects\YOUR-PROJECT
```

Use `--seed N` for repeatable clip selection, `--clip FILE --start SEC` to choose a segment, `--no-music` to omit music, and `--force` to bypass the status check while testing. A full run requires `captions_done`; approval requires `video_pending_approval`.

## 5. How to test it

From `backend/`, run `python -m pytest`. The tests mock the media pipeline and do not render video.

## 6. What was not done or is uncertain

Gameplay is selected randomly; the station cannot identify menus, cutscenes, or distracting in-game text. NVENC depends on a compatible local FFmpeg build and driver. This environment did not have FFmpeg available, so a real preview and full render could not be confirmed here.

## 7. Decisions and why

The default output is 1080×1920 at 30 fps with a 0.6 second tail. Voice is normalized to about -16 LUFS, with music at 10% volume and short fades. Gameplay audio is dropped. Recent segments are read from sibling project `video.json` records.

To tune the caption look, change `caption.font`, `font_size`, `primary_color`, `highlight_color`, `outline_color`, `outline_px`, `vertical_position`, or `max_words_per_line` in `backend/config/video.json`, then rerun with `--preview`.
