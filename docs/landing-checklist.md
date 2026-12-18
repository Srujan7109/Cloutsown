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

## Screen sizes and access

- Review widths at 375 px, 768 px, 1024 px, and a wide desktop viewport.
- Check zoom, long project names, empty/loading/error states, and the job indicator.
- Check color contrast and status distinctions in both light surfaces and olive-tinted cards.
- Confirm no horizontal page overflow, all actions are keyboard operable, and reduced motion is respected.
