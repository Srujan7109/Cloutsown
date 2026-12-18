# Landing page and routing

## 1. What was built

Cloutsown now opens on a public landing page. The workspace screens live under `/app`, with dedicated routes for Home, New reel, project details, Schedule, and Analytics.

## 2. How it works

The route table separates the public page from the dashboard shell. App screens load when needed. Project details use a URL so they can be opened directly and shared locally. Hosting fallback files send deep links back to the frontend entry point.

## 3. Files

- `frontend/src/routes.jsx` contains the routes and navigation effects.
- `frontend/src/landing/` contains the landing page and its scoped styles.
- `frontend/src/siteConfig.js` contains the app name and optional site links.
- `docs/routing.md` describes the route map and how to add a screen.
- `docs/landing-checklist.md` contains browser review steps.

## 4. How to use it

Open `/` for the landing page and use its workspace links to open `/app`. From there, use the drawer to switch screens. Project detail links include the project ID in the address.

## 5. How to review it

Follow `docs/landing-checklist.md` after starting the frontend in your normal local setup. This change was not run or tested in a browser.

## 6. Limits

The landing page is static and does not contact the backend. A demo video and image are optional local files under `frontend/public/media/`; without them, an inline illustration is shown. GitHub and hackathon labels are hidden when their settings are empty. The route `/app/studio/:id/edit` is only documented as a future possibility.

## 7. Decisions

The page uses React, regular links, CSS, and inline SVGs already supported by the project. The routing uses only the common BrowserRouter, Routes, Route, Link, Navigate, and hook APIs available in React Router 6 and 7.

## How to edit landing text and site settings

Edit the page copy and FAQ in `frontend/src/landing/Landing.jsx`; adjust spacing and colors in `frontend/src/landing/landing.css`. Change `APP_NAME`, `HACKATHON_NAME`, `GITHUB_URL`, or `DEMO_VIDEO_URL` in `frontend/src/siteConfig.js`. Keep optional URLs blank to hide their links. Add local demo media under `frontend/public/media/` without using remote assets.
