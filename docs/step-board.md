# Step: Production board

## 1. What was built

The Creation Studio board shows saved ideas and reels from script review through posted. Ideas can be added, saved, edited, deleted, and started as a writing job.

## 2. How it works, step by step

1. Board columns and their order come from `frontend/src/board/boardConfig.js`.
2. `frontend/src/board/moves.js` lists the legal next moves. The board uses it for the Move to menu and drag and drop.
3. Project moves call the existing API actions. Approvals and post status changes still ask the owner first.
4. Ideas are read and written through `/api/ideas`; saved data lives in `data/ideas.json`.
5. Starting an idea sends the selected Gemini or Groq provider. The existing job polling shows progress and reports failures.
6. Search, filters, attention messages, keyboard controls, and the phone accordion help find and manage cards.

## 3. Files created and what each is for

- `frontend/src/board/Board.jsx`: board display, filters, idea actions, and move controls.
- `frontend/src/board/boardConfig.js`: column names, order, and project statuses.
- `frontend/src/board/moves.js`: allowed transitions and their reasons.
- `frontend/src/board/moveActions.js`: confirmation and API calls for project transitions.
- `frontend/src/board/board.css`: layout, phone accordion, and reduced motion styles.
- `backend/api/ideas.py`: persistent idea CRUD and start routes.
- `docs/board-checklist.md`: manual checks for the board.

## 4. How to run it

Start the local backend from `backend/` with `python -m uvicorn api.main:app --reload --port 8000`, and start the frontend from `frontend/` with `npm run dev`. Open the Creation Studio in the browser.

## 5. How to test it

Use `docs/board-checklist.md` for the manual workflow. Automated board tests are in `frontend/src/board/board.test.js`; run them with the project's configured test command when verification is requested.

## 6. What was not done or is uncertain

The board does not post to Instagram. Start failures leave the saved idea in the Ideas column for another attempt.

## 7. Decisions and why

Columns are configured separately from transition rules so a new column has a clear display rule and a clear move rule. To add one, edit `boardConfig.js` and add its legal transition rule in `moves.js`.
