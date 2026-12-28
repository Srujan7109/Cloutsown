# Idea Chat backend

## 1. What was built

Idea Chat parses a short brief, generates or refines serialized story ideas, and saves selected ideas as series. The parser is local and deterministic. Generation uses the configured Gemini or Groq wrapper.

## 2. How it works, step by step

1. The parse endpoint reads requested idea count, part count, duration, genre, tone, and generation commands from plain text.
2. Settings are clamped to the limits in config. Part word targets come from the script station's speaking rate.
3. Generate and refine send the prompt and recent story context to one configured provider call. Invalid output gets one repair attempt.
4. A selected idea can be saved as a series with its story bible and planned parts.
5. Series files use UUID names and atomic replacement. Damaged files are backed up and skipped.

## 3. Files created and what each is for

- `backend/stations/ideachat/`: parsing, settings, output validation, generation, and series storage.
- `backend/config/ideachat.json` and `backend/config/ideachat_prompt.md`: limits, defaults, vocabulary, and story rules.
- `backend/api/main.py`: parse, generate, refine, and series routes.
- `data/series/`: local series JSON files, ignored by Git.
- `backend/tests/test_ideachat.py`: mocked-provider and storage tests.

## 4. How to run it

Start the existing API from `backend/` with `uvicorn api.main:app --reload`. Use `POST /api/ideachat/parse` for deterministic parsing, then `POST /api/ideachat/generate` or `/api/ideachat/refine` for provider-backed work. Save a chosen result with `POST /api/series`.

## 5. How to test it

From `backend/`, run `python -m pytest tests/test_ideachat.py`. Tests mock provider output and do not need an API key.

## 6. What was not done or is uncertain

No frontend work was included. Generation calls are synchronous and have a three-second cooldown. Tests were written but not run for this task.

## 7. Decisions and why

Idea Chat lives in `backend/stations/ideachat/` and series are stored in `data/series/`. Local JSON storage fits the current laptop-based workflow and keeps saved story facts available for later parts.
