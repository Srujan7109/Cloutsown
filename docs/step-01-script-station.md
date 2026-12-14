# Step 1: Script station

## 1. What was built

A command line station that writes original 100-150 word story scripts, checks each response, and saves it in a project folder. It can approve a script or create a new version. Stories always carry the AI label flag.

## 2. How it works, step by step

1. The command loads the prompt, the selected provider settings, and up to five recent project hooks.
2. Gemini or Groq returns JSON. The station checks the required fields and narration length, retrying once if the response is invalid.
3. The station calculates spoken duration from the word count and saves `script.json` with its status and provider details.

## 3. Files created and what each is for

- `backend/stations/script/`: generation, validation, and command line entry point.
- `backend/stations/llm.py`: calls the official Gemini and Groq SDKs with timeouts.
- `backend/config/script_prompt.md`: story rules and prompt template.
- `backend/config/models.json`: provider keys, model names, and timeouts.
- `backend/.env.example`: names of the API keys to put in the root `.env` file.
- `backend/tests/test_script_validator.py`: validator checks without API requests.
- `backend/requirements.txt`: pinned Python packages.
- `.gitignore`: excludes secrets, projects, and local assets.
- `CHANGELOG.md`: records this step.

## 4. How to run it

From `backend/`, install dependencies and generate a story:

```powershell
python -m pip install -r requirements.txt
python -m stations.script generate --genre mystery --idea "A locked room receives a phone call" --provider gemini
```

Expected output resembles `Created ..\projects\2026-12-13-stories-a-locked-room-receives-a-phone-call\script.json (status: script_pending)`. Use `--provider groq` to select Groq. Approve or regenerate with:

```powershell
python -m stations.script approve ..\projects\2026-12-13-stories-a-locked-room-receives-a-phone-call
python -m stations.script regenerate ..\projects\2026-12-13-stories-a-locked-room-receives-a-phone-call --provider gemini
```

## 5. How to test it

From `backend/`, run `python -m pytest`. These tests call only the validator and make no API requests.

## 6. What was not done or is uncertain

There is no database or web API in this step. Provider access depends on valid keys and account access. Model IDs were checked against the providers' current public docs; service access can still vary by account.

## 7. Decisions and why

Project inputs are saved with each script so regeneration can repeat the original request. Duration is rounded from 2.5 spoken words per second. The app loads API keys from the repository root `.env`, keeping credentials out of code and output.
