# Frontend routes

## Route map

| URL | Screen | Layout |
| --- | --- | --- |
| `/` | Public landing page | Public layout |
| `/app` | Home and project list | App shell |
| `/app/new` | New reel workspace | App shell |
| `/app/project/:id` | Project detail panel | App shell |
| `/app/schedule` | Schedule | App shell |
| `/app/analytics` | Analytics | App shell |
| `/dashboard` | Redirects to `/app` | App shell destination |
| Other `/app/*` | Friendly studio not found | App shell |
| Other URLs | Friendly public not found | Public layout |

`src/routes.jsx` is the route table; `src/paths.js` holds the shared app name and path constants used by links and redirects. The app shell is ready as soon as `/app` matches, while each screen loads on demand. The project ID is URL encoded by `projectPath`; opening a project adds the current screen to navigation state so closing its detail view returns to that screen. A direct link without that state returns to Home. Unknown projects show a useful not-found message.

## Layout tree

```text
BrowserRouter
├── Public layout
│   ├── / landing page
│   └── public not found
└── /app app shell
    ├── Home
    ├── New reel
    ├── Project detail
    ├── Schedule
    ├── Analytics
    └── studio not found
```

The route effect updates the document title, scroll position, and heading focus after navigation. Hash links on the landing page scroll to their section. Browser history works through normal links and router navigation.

## Adding a route

1. Add its path to `ROUTE_SEGMENTS` and `ROUTES` in `src/routes.jsx`.
2. Add a lazy page import and route under the correct layout.
3. Add the matching title in `RouteEffects` and a drawer link if it belongs in studio navigation.
4. Update this map and `docs/landing-checklist.md`.

`/app/studio/:id/edit` is reserved in the route plan for a future editing surface; it is not an active route.

Static hosts must send unknown paths to `index.html`. The frontend includes a Netlify `_redirects` file and a Vercel rewrite for this purpose. The Vite development server handles SPA routes locally.

## Debugging a route failure

`ShellLoadBoundary` protects the studio layout, and `PageErrorBoundary` protects each lazy screen. Both write the error and React component stack to the browser console. In development, the page shows the error name, message, first stack lines, and component stack in an open details box. In production, it keeps the friendly message and offers a button to copy those details. A failed dynamic import also shows a reload hint. The app shell renders before API requests finish, so a backend outage appears as a request banner instead of a route crash. Shared app and route names live in dependency-free `src/paths.js`; the landing page prefetch helper is in `src/prefetch.js` to keep the route table out of the landing import graph.

## What each page shows when the backend is off

The app shell and route content render without waiting for the API. A single page banner gives the local backend start command and a Retry button. Home shows an empty project list and calendar; New reel shows empty suggestions and says workspace checks are unavailable; Schedule shows an empty schedule; Analytics shows its empty-data message; Project detail shows that details will appear after reconnecting. Navigation remains available. Requests time out after eight seconds, then a single recovery check retries after 2, 4, 8, 16, and up to 30 seconds. Successful recovery reloads the current page data.
