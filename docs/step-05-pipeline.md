# Step 5: Pipeline controller

## 1. What was built

A local controller in `backend/pipeline/` that moves one project through the script, voice, captions, and video stations. Run it from `backend/` with `python -m pipeline`.

## 2. How it works, step by step

1. The controller reads `script.json` and chooses the next station from its saved status.
2. Before processing it checks that FFmpeg, ffprobe, and the selected provider key are available.
3. It calls each station's Python function directly and prints its start, result, and time.
4. It stops at script and video approval gates. Approval is always a person’s choice.

## 3. Files created and what each is for

- `backend/pipeline/`: status table, controller, and command line.
- `backend/tests/test_pipeline.py`: tests with station functions mocked.
- `docs/step-05-pipeline.md`: this guide.
- Project folders still hold each station's files and `script.json` status.

## 4. How to run it

From `backend/`:

```powershell
python -m pipeline new --genre mystery --idea "A locked room receives a phone call" --provider gemini
python -m pipeline next ..\projects\YOUR-PROJECT
python -m pipeline run ..\projects\YOUR-PROJECT
python -m pipeline status ..\projects\YOUR-PROJECT
python -m pipeline status
```

`new` creates the script and continues through the pipeline. `next` runs one action. `run` repeats actions until an approval gate, completion, or failure. The status command shows either a project's files and next action or a table of all projects.

## 5. How to test it

From `backend/`, run `python -m pytest tests/test_pipeline.py`. The tests replace every station function and do not make API calls or process media.

## 6. What was not done or is uncertain

Posting and scheduling are outside this step. Real runs need the chosen provider key and FFmpeg with ffprobe installed. This guide describes the controller; run the tests locally before using a real project.

## 7. Decisions and why

The controller uses the status in `script.json`, so it can resume after stopping. It never approves on its own. Project paths are resolved before being passed to a station, and assets and projects use the existing video station repository-root helper.

When something stops halfway, read the station error and retry command printed by the controller. A failed station does not advance the status; `next` can safely try that step again. At a non-interactive approval gate, the controller prints the exact `next` command and leaves the project waiting for approval.
