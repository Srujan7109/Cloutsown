# Step 6: Local dashboard

## 1. What was built

A local React dashboard and FastAPI API for reviewing reels, editing scripts, approving scripts and videos, running the pipeline, and viewing local project analytics and story ideas. Project files remain in `projects/`; there is no Supabase connection.

## 2. How it works, step by step

1. The API reads each project folder and its JSON files to build the project list and analytics.
2. Jobs run one at a time in a background thread. The browser checks job progress every two seconds while work is running.
3. Script and video approvals stay in the owner's hands. Script edits pass through the existing script validator and refresh the estimated narration duration.
4. Story suggestions use the configured Gemini or Groq wrapper and save the latest result under `data/`.
5. The video endpoint streams `final.mp4` and supports byte ranges for browser playback.

## 3. Files created and what each is for

- `backend/api/main.py`: local API, project safety checks, job state, analytics, and video streaming.
- `backend/pipeline/controller.py`: reusable non-interactive pipeline actions used by the CLI and API.
- `frontend/src/`: dashboard tabs, project panel, and local CSS.
- `backend/config/suggestions_prompt.md`: prompt for story suggestions.
- `backend/tests/test_api.py`: API tests with stations and LLM mocked.

## 4. How to run it

Use two terminals from the repository root.

Terminal 1, from `backend/`:

```powershell
python -m uvicorn api.main:app --reload --port 8000
```

Terminal 2, from `frontend/`:

```powershell
npm run dev
```

Open <http://localhost:5173>.

## 5. How to test it

From `backend/`, run `python -m pytest tests/test_api.py`. The tests use a temporary project folder and mock pipeline stations and LLM calls. Do not point tests at real project data.

## 6. What was not done or is uncertain

Instagram posting and Instagram analytics are later steps. Analytics here describe local project files only. The API listens on `127.0.0.1` and has no login; keep it on the local machine.

## 7. Decisions and why

The project folders are the source of truth, so the dashboard can resume with the existing pipeline status. Approval requests are explicit, jobs do not approve automatically, and API project IDs are limited to direct folders under `projects/`.
