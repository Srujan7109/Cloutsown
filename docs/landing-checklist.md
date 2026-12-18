# Landing and route review checklist

Use this checklist in a browser after installing the declared frontend dependencies and starting the app in the usual local setup. These checks are manual; no browser run was part of this change.

## Landing

- Open `/` with the backend stopped. The page should render without making API requests.
- Check the hero, six workflow stages, approval note, feature list, local-workspace section, roadmap, FAQ, CTA, and footer.
- Check missing demo video and image files: the inline workflow illustration should appear.
- Check any configured demo media loads, and a failed media source falls through to the next available option.
- Follow section links and verify the URL hash, scroll position, and reduced-motion preference.
- Open each FAQ with keyboard and pointer; confirm the summary reports its state to assistive technology.
- Test links to `/app` and confirm the landing page stays separate from the dashboard shell.

## Routes and app

- Visit `/app`, `/app/new`, `/app/schedule`, and `/app/analytics` directly.
- Open a project and check the URL, browser back/forward, refresh, close action, and unknown project message.
- Visit `/dashboard`, an unknown `/app/...` path, and an unrelated path.
- Refresh each deep route from the production static host to check its SPA fallback.
- Open navigation with the keyboard; check initial focus, overlay click, Escape, item selection, and restored focus.
- Check visible focus, document titles, and heading focus after navigation.

## Backend offline and recovery

- Stop the backend and open `/app`. Confirm the shell and page appear without waiting for a request, then show one connection banner with Retry.
- Visit New reel, Schedule, and Analytics while the backend is off. Confirm each page shows its empty state and no indefinite loading indicator.
- Wait through the 2, 4, and 8 second retry intervals; confirm requests do not stack and the banner stays singular.
- Start the backend and wait for automatic recovery. Confirm the banner clears and the current page's data reloads without refreshing the browser.
- Press Retry while offline, then again after starting the backend. Confirm it attempts immediately and navigation remains usable.
- Stop the backend during a running job. Confirm job polling pauses while offline, resumes when the backend returns, and never creates overlapping requests.

## Screen sizes and access

- Review widths at 375 px, 768 px, 1024 px, and a wide desktop viewport.
- Check zoom, long project names, empty/loading/error states, and the job indicator.
- Check color contrast and status distinctions in both light surfaces and olive-tinted cards.
- Confirm no horizontal page overflow, all actions are keyboard operable, and reduced motion is respected.
