# PROJECT_BRIEF.md — ReelFlow (working name)

> Read this file completely before doing any task. If a request conflicts with this file, stop and ask. Do not silently deviate.

---

## 1. What this project is

ReelFlow is a tool that takes a content idea and turns it into a finished, scheduled Instagram reel with minimal manual work. The owner wants to spend time on ideas, not on scripting, editing and posting.

**Stage 1 (now):** a personal tool for the owner only, running on the owner's laptop, at zero cost.
**Stage 2 (much later):** a generalized product for other creators. Do NOT build for Stage 2 now, but do not make choices that make it impossible (e.g. keep code modular, keep user-specific settings in config, not hard-coded).

## 2. Owner and working style

- The owner knows Python, FastAPI, React, Node.js and Supabase. He is training to be an AI engineer.
- He previously ran social media for a college club and has made reels by hand. Manual editing took too much time. That is the problem being solved.
- He directs coding agents and reviews results. He wants to understand the logic and technology, so **explain what you built in simple words**, avoid unnecessary jargon.
- He checks in several times a day. Work must be done in small, testable pieces.

## 3. Content accounts

| Account | Content | Video type | Build priority |
|---|---|---|---|
| **Stories account** | Original Reddit-style stories (drama, revenge, creepy, etc.) | Faceless: voiceover + gameplay background + captions | **First** |
| **Tech account** | AI, backend engineering, system design, tech news, "what I learned today" | Owner's own recorded video, edited by the tool | Later |

Both are personal Instagram accounts for now. They will be converted to Creator accounts before the posting station is built.

## 4. Prototype scope

### IN scope (Stage 1)
1. Script station
2. Voice station
3. Captions station
4. Video station (faceless stories format)
5. Post station (caption, hashtags, scheduling, upload)
6. Basic dashboard: posted reels, analytics, suggestions for what to post next
7. Approval steps between stages

### OUT of scope (do not build, do not scaffold)
- Landing page
- Account-connect / onboarding page
- "Creative Cranium" (store ideas, audio, video, ramblings)
- Payments, multi-user accounts, teams
- Fully AI-generated video clips (too costly for free tier)
- Tagging, story posting (later)
- Cloud deployment

## 5. Non-negotiable rules

### Cost
- Everything must run free. No paid APIs, no paid services. If something needs a paid plan, stop and propose a free alternative.
- Free-tier limits change. Never hard-code assumptions about limits. Put model names, limits and keys in config.

### Content
- Stories are **original**, written by the AI. Never copy real Reddit posts or any other person's content.
- Background gameplay footage is recorded by the owner and stored locally. Never download or use footage from other creators.
- AI-generated content must be labelled as required by Instagram's rules. The post station must support the label.
- Stories must be varied across reels (different themes, structure, hooks). Avoid repetitive output.

### Human control
- Nothing is posted without explicit owner approval.
- Approval gates: after script, after final video, before posting.
- Every gate offers three actions: **Approve, Edit, Regenerate.**
- Cloutsown never posts to Instagram and never collects data from Instagram by automation. The owner posts manually. Official API is a possible last step.

### Instagram limits
- Use only Instagram's official API. No scraping, no unofficial automation, no bots.
- Instagram's trending audio cannot be added through the API. Music must be mixed into the video file beforehand, using royalty-free tracks only.
- Never promise or claim guaranteed reach. "Boosting" means good hook, pacing, captions, hashtags and posting time.

## 6. Tech stack (fixed — do not swap without asking)

| Part | Choice |
|---|---|
| Backend | Python 3.11+, FastAPI |
| Data | Supabase (Postgres) |
| Files (video, audio, images) | Local folders on the laptop |
| Script writing | Free LLM API (Gemini or Groq), behind a swappable wrapper |
| Voiceover | Free TTS (Kokoro locally, or Edge TTS as fallback) |
| Captions | Whisper (local), word-level timestamps |
| Video | FFmpeg driven from Python, using the GPU encoder (NVENC) where available |
| Dashboard | React (later step), plain and simple |
| Posting/analytics | Instagram Graph API (official) |

**Hardware:** HP Victus, 13th-gen Intel i5, RTX 4050, 16 GB RAM. Process **one reel at a time**. Do not design for parallel video jobs.

## 7. How the system works

Each reel is one **project folder** moving through stations. Each station reads files from the folder, does one job, writes new files, and updates the reel's status in the database.

```
IDEA → SCRIPT → [approve] → VOICE → CAPTIONS → VIDEO → [approve] → POST
```

### Reel status values
`idea` → `script_pending` → `script_approved` → `voice_done` → `captions_done` → `video_pending_approval` → `video_approved` → `scheduled` → `posted` (or `failed` with an error message at any stage)

### Station rules
- Each station is a separate module with a clear input and output.
- A station never calls another station directly. The pipeline controller does.
- A station can be re-run safely (re-running overwrites its own outputs only).
- Every station has a command-line way to run it alone, for testing.

## 8. Station specifications

### 8.1 Script station
- **Input:** genre, one-line idea, optional summary.
- **Output:** `script.json` with: `hook`, `narration`, `estimated_duration_sec`, `caption_text`, `hashtags`, `ai_label_needed`.
- **Rules for generated scripts:**
  - Start inside the drama. No slow intro. The first sentence is the hook (it has ~3 seconds).
  - Short sentences, written to be spoken aloud.
  - 100–150 words, ~45–60 seconds spoken.
  - A twist or cliffhanger near the end.
  - Check output format; retry once on invalid output; fail clearly if still invalid.

### 8.2 Voice station
- **Input:** `script.json`
- **Output:** `voice.mp3` and its real duration.
- One consistent voice per account. Voice choice lives in config.

### 8.3 Captions station
- **Input:** `voice.mp3`
- **Output:** `captions.json` with word-level timestamps.
- Used to show words in sync with speech, a few words at a time.

### 8.4 Video station
- **Input:** `voice.mp3`, `captions.json`, a random section of gameplay from `assets/gameplay/`, a track from `assets/music/`.
- **Output:** `final.mp4`
- **Spec:** vertical 9:16 (1080×1920), under 90 seconds, burned-in captions, voice clearly above music, gameplay cropped to fill the screen.
- Caption style (size, colour, position) lives in a config file so it can be tuned without code changes.
- Pick gameplay sections that avoid cutscenes, menus and in-game text where possible.
- Later: a mode that edits the owner's own uploaded video (cut silences, add captions) for the tech account.

### 8.5 Post station
- **Input:** `final.mp4`, caption text, hashtags, scheduled time.
- **Output:** a scheduled or posted reel and its Instagram media ID saved to the database.
- Requires a Creator or Business account (to be converted at this step).

### 8.6 Dashboard (basic)
- Shows: list of reels and their status, what was posted, performance numbers per reel, and suggestions for the next topic.
- Approval screens for script and video live here.
- Keep it simple. Function over design.

## 9. Data (Supabase)

Minimum tables:
- `reels`: id, account, genre, idea, status, project_folder, scheduled_at, instagram_media_id, error_message, created_at
- `scripts`: reel_id, version, hook, narration, caption_text, hashtags, approved
- `analytics`: reel_id, fetched_at, views, likes, comments, shares, saves, watch-through if available

Keep the schema small. Add fields only when a feature needs them.

## 10. Folder structure

```
reelflow/
├── PROJECT_BRIEF.md
├── .env                      (secrets, never committed)
├── .env.example
├── backend/
│   ├── stations/
│   │   ├── script/
│   │   ├── voice/
│   │   ├── captions/
│   │   ├── video/
│   │   └── post/
│   ├── pipeline/             (controller that moves a reel between stations)
│   ├── api/                  (FastAPI routes)
│   ├── database/
│   ├── config/               (voices, caption style, prompts, model names)
│   └── tests/
├── frontend/                 (React dashboard, later)
├── assets/
│   ├── gameplay/
│   └── music/
└── projects/
    └── YYYY-MM-DD-account-slug/
        ├── script.json
        ├── voice.mp3
        ├── captions.json
        └── final.mp4
```

## 11. Build order

| Step | Build | Done when |
|---|---|---|
| 1 | Script station | One command with genre + idea produces a valid `script.json` |
| 2 | Voice station | `script.json` produces `voice.mp3` that sounds natural |
| 3 | Captions station | `voice.mp3` produces `captions.json` with accurate word timings |
| 4 | Video station | Inputs produce a watchable 9:16 `final.mp4` with synced captions |
| 5 | Pipeline controller | One command runs idea to final video, pausing at approval gates |
| 6 | Dashboard (local files, no Supabase) | Owner can review and approve projects in the browser |
| 7 | Post kit and tracking | Owner can prepare, schedule manually, mark posts, and enter results |
| 8 | Screenshot import of analytics | Owner-supplied screenshots are read by a vision model and confirmed by the owner |
| 9 | Tech-account mode | Owner's own video gets auto-captioned and edited |
| Last | Optional official API | Consider only after the manual workflow is complete |
Only work on the step the owner names. Do not start the next step early.

## 12. Code quality rules (read carefully)

1. **Do only what was asked.** No extra features, no "while I'm here" refactors, no unused code.
2. **Simple over clever.** Plain, readable code. Prefer a short function over a framework or abstraction.
3. **No invented facts.** Do not guess API names, model names, library functions or free-tier limits. If unsure, check the official documentation or say you are unsure.
4. **Pin dependencies.** Every library goes in `requirements.txt` with a version. Add a library only if it is really needed, and say why.
5. **Secrets only in `.env`.** Never in code, logs or commits.
6. **Handle failures clearly.** Every external call (LLM, TTS, Instagram, FFmpeg) must have a timeout and a clear error message. No silent failures, no bare `except`.
7. **Validate data at the edges.** Check LLM output and API responses before using them.
8. **Small functions, clear names, short comments explaining *why*,** not what.
9. **Each station is testable alone,** with a sample input file and a command to run it.
10. **Prompts and settings live in config files,** not inside code.
11. **Do not fake it.** No placeholder or mock results presented as working. If something is not implemented, say so.

## 13. How to respond to each task

Every task you receive will include: goal, inputs, outputs, and a "done when" test. Your reply must include:

1. **Plan** (short): what you will create or change, before you do it.
2. **The work.**
3. **How to run and test it:** exact commands, expected output.
4. **What you did not do** and anything uncertain.
5. **A plain-language explanation** of the logic, for someone who didn't read the code.

Commit after each working step with a clear message.

## 14. Decisions already made
- Video settings live in `backend/config/video.json`.

- Stories account first, tech account later.
- Original AI-written stories, not copied posts.
- Own recorded gameplay as background (see open issue below).
- Supabase for data, local folders for files.
- One reel processed at a time.
- Free tools only for the prototype.
- Human approval at every gate.
- Not building: landing page, onboarding, Creative Cranium (yet).
- Step 1 uses a local CLI and stores approval status in `script.json`; Supabase and FastAPI are deferred.
- Voice settings for the stories account live in `backend/config/voice.json`.
- Caption model settings live in `backend/config/captions.json`; `captions.json` holds words only, and the video station groups words into on-screen lines.
- The pipeline controller lives in `backend/pipeline/`, run with `python -m pipeline`.
- The Step 6 dashboard runs locally on `127.0.0.1` with no login; project data stays in local folders.
- Step 7 is a local post kit and owner-entered results tracker; Instagram actions remain manual.
- The board lives in `frontend/src/board/`, its columns are defined in `boardConfig.js`, and ideas are stored in `data/ideas.json`.

## 15. Open issues

- **Gameplay source:** the owner currently only has Batman: Arkham Knight. It is a licensed, story-driven game, so footage may be muted or claimed by platforms, and it has cutscenes and music. For the prototype, it is acceptable for private testing. Before growing the account, switch to a game whose publisher clearly allows content use (to be decided).
- **Voice choice** per account: to be decided after listening to samples.
- **Free LLM provider:** Gemini vs Groq, decide in Step 1 after testing output quality.
- **Instagram developer setup** (Meta app, tokens): handled at Step 7.
TRIALYtrialy!@#$0987
- Frontend routes live in `frontend/src/routes.jsx` and are documented in `docs/routing.md`.
