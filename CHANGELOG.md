- Step M0: Updated configured Gemini and Groq models and set provider timeouts.
- Step 1: Added the local script station with Gemini and Groq generation, validation, approval, and regeneration.
- Step 2: Added the Kokoro and Edge voice station with pronunciation preparation, measured MP3 output, and voice samples.
- Step 3: Added local word-timed captions with validation and a timing preview command.
- Added the Step 4 video station with configurable captions and FFmpeg rendering.
- Step 5: Added a resumable pipeline controller with explicit script and video approval gates.
- Step 6: Added a local dashboard and FastAPI API backed by project folders, with approvals, analytics, and story suggestions.
- Step 7: Added the local owner-controlled post kit, manual results tracking, schedule, and analytics.
- Added a persistent ideas store with CRUD routes and background project creation.

- Refreshed the Cloutsown dashboard shell, calendar, and New reel workspace.

- Improved responsive layouts for phones, tablets, zoom, and wide screens.
- Added a public Cloutsown landing page and URL-based workspace navigation.
- Hardened workspace routing for backend outages with request timeouts, recovery retries, route-level error handling, and per-page lazy loading.
- Diagnose studio route crashes with visible boundary details and remove the landing-route import cycle.
- Rename New reel to Creation Studio and bring schedule and performance cards into Home.

- Fixed JSX text arrows across the landing page so the frontend compiles cleanly.
- Added a read-only production board to Creation Studio with idea and project status columns.
- Added project card move menus with approval, scheduling, posting, and undo actions.
- Added board search and filters, attention items, production step indicators, and native legal-move dragging.
- Connected board ideas to Creation Studio with save, edit, delete, and provider-based start actions; documented board checks and structure.
- Removed the pipeline board and the ideas store; kept in git history, tag board-v1
- Made story suggestions tolerant of provider JSON variations and damaged local data, with repair retries and visible provider errors.
- Added Idea Chat parsing, validated story generation and refinement, and local series storage routes.
- Added a responsive Idea Chat panel to Creation Studio with reusable parts and saved series.
