# Step 7: Post kit and tracking

## 1. What was built

A local post kit in `backend/stations/postkit/` prepares a video and editable caption, records owner-entered results, and adds a schedule view to the dashboard. Cloutsown never posts to Instagram and never reads Instagram data automatically. The owner posts manually.

## 2. How it works, step by step

1. A project at `video_approved` can prepare `post.json` with its caption, account, plan, notes, and checklist.
2. Preflight reports all known video and caption issues together. It checks the container, codecs, vertical size, frame rate, length, and file size with ffprobe.
3. The owner downloads the video, copies the caption, and completes the upload and schedule inside Instagram.
4. The owner marks the reel scheduled or posted. Only that action changes the script status. A mistaken change can be undone by one step.
5. The owner types result snapshots into `results.json`. The dashboard uses the latest entry for each reel in analytics.

### How to post a reel with the kit

Download the video from the project panel. Copy the caption (and hashtags if needed), upload it in Instagram, then mark the reel scheduled or posted in Cloutsown. The posting windows shown are the owner's own choices, not recommendations based on account data.

## 3. Files created and what each is for

- `backend/stations/postkit/`: caption builder, preflight checks, JSON storage, and CLI.
- `backend/config/postkit.json`: caption limits, AI note, timezone, reminder grace, and owner-chosen posting windows.
- Project `post.json` and `results.json`: post-kit settings and manually entered result snapshots.
- `backend/api/main.py`: post, results, schedule, analytics, and download endpoints.
- `frontend/src/`: post kit panel, results form, schedule tab, and analytics view.
- `backend/tests/test_postkit.py` and `backend/tests/test_api.py`: tests for the local workflow.

## 4. How to run it

From `backend/`:

```powershell
python -m stations.postkit prepare ..\projects\YOUR-PROJECT
python -m stations.postkit show ..\projects\YOUR-PROJECT
python -m stations.postkit mark ..\projects\YOUR-PROJECT --state scheduled --at "2026-12-16 19:30"
python -m stations.postkit result ..\projects\YOUR-PROJECT --label "day 1" --views 120 --likes 8
```

The CLI's `--at` value is interpreted in `Asia/Kolkata`. The dashboard remains the local interface described in Step 6.

## 5. How to test it

From `backend/`, run `python -m pytest tests/test_postkit.py tests/test_api.py`. These tests use fake project folders and media probe responses. They do not contact Instagram.

## 6. What was not done or is uncertain

There is no Instagram API, login, scraping, or posting automation. Result numbers are typed by the owner. Importing owner-supplied analytics screenshots with a vision model and an optional official API are later steps.

## 7. Decisions and why

q
Project folders remain the source of truth. The schedule only reminds the owner about a time they entered; its default posting window is a sample owner choice, not a data-based recommendation. Status changes happen only after the owner chooses Mark scheduled, Mark posted, Skip, or Undo.
