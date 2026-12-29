# Step: Idea Chat UI

## 1. What was built

Creation Studio now starts with a full-width Idea chat card. It keeps the existing Idea, Suggestions, Writing engine, setup, and project cards below it.

## 2. How it works, step by step

1. Set the idea count, part count, seconds, genre, tone, and shared writing provider in the settings bar.
2. Send a message to parse settings locally through the backend. A message that asks to generate starts generation; the Generate ideas button is always available.
3. When ideas exist, use Apply to ask the provider to refine them. Provider calls happen only after Generate or Apply.
4. Review each result and expand its parts. Save a result as a series or send a part to the existing Idea form.
5. Open or delete a saved series. The chat and latest ideas are kept in session storage for refreshes in the same tab.

## 3. Files changed and what each is for

- `frontend/src/app/IdeaChat.jsx`: settings, chat, generation, results, and series actions.
- `frontend/src/app/NewReelPage.jsx`: places Idea Chat first and connects part reuse to the Idea form.
- `frontend/src/api.js`: calls the Idea Chat and series endpoints.
- `frontend/src/App.css`: full-width and responsive card layouts.
- `frontend/src/app/IdeaChat.test.js`: source-level checks for the panel behavior.

## 4. How to run it

Start the existing frontend and backend the same way as the rest of the app. Idea Chat needs the local API for parsing and series storage, and a configured Gemini or Groq provider for generation and refinement.

## 5. How to test it

Tests were added but not run. In the browser, try a settings message, Generate ideas, Apply, Save as series, Open, Delete, and Use this part. Refresh the same tab to check that chat and results return.

## 6. What was not done or is uncertain

No packages were added. Browser rendering and provider calls were not verified in this task.

## 7. Decisions and why

The Writing engine provider is shared with Idea Chat, so one choice controls both. Parse stays separate from AI work, and the visible buttons make provider calls explicit. On narrow screens the card and its controls use one column and wrap within the card.

### Example messages to try

- `Make 3 mystery ideas with 4 parts, 40 seconds each, and an eerie tone`
- `Use a hopeful tone`
- `Make the current ideas more surprising`
- `Generate 2 horror ideas`
