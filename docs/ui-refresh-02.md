# UI refresh 02: responsive layouts

## 1. What was built

The existing dashboard now reflows from a narrow phone to a wide desktop. The centered content area is capped at 1440 CSS pixels, and at 1920 pixels it grows to 1600. Project actions and API calls remain in place.

## 2. How it works, step by step

1. The top bar and page shell adapt to viewport size.
2. Home moves the calendar before the project list on narrow screens.
3. Cards, filters, the calendar, schedule, results, and charts adapt to their own container width.
4. The project panel uses a full-screen sheet on phones and a side panel on wider screens.
5. Safe-area padding, minimum touch targets, and reduced-motion settings support phones and assistive needs.

## 3. Files changed and what each is for

- frontend/src/index.css: color, spacing, and breakpoint tokens, plus global sizing and focus rules.
- frontend/src/App.css: responsive shell and container layouts.
- frontend/src/App.jsx: drawer scroll locking, accessible workspace label, and chart label titles.
- frontend/index.html: viewport fit for devices with safe areas.
- docs/responsive-checklist.md: viewport and screen checks for manual review.

## 4. How to run it

From the frontend folder, start the existing Vite development server with npm run dev. No packages or services were added for this layout change.

## 5. How to test it

Use browser device emulation to inspect the widths listed in the responsive checklist. Check portrait and landscape, keyboard navigation, touch target size, 200% zoom, reduced motion, and the absence of page-level horizontal scrolling. Automated tests and browser runs were not performed.

## 6. What was not done or is uncertain

The responsive behavior was reviewed from source only. Actual rendering still needs manual browser checks, especially at the narrowest calendar width, landscape phone heights, and 200% zoom.

## 7. Decisions and why

Viewport media queries adjust the shell; container queries adjust modules inside it. The base grids provide a fallback when container queries are unavailable. This keeps cards useful when the same screen has different column widths.

## 8. How to test responsiveness in the browser

Open DevTools device emulation, check each listed viewport, then set browser zoom to 200%. For each screen, look for clipped text, overlapping controls, page-level sideways scrolling, and actions hidden below the viewport. The drawer should scroll independently while the page stays locked.
