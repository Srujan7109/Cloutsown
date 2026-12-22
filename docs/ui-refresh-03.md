# UI refresh 03: Home and Creation Studio

## 1. What changed

The reel creation page is now called Creation Studio. Home brings together project totals, the calendar, approvals, planned posts, and owner-entered performance results. Schedule and Analytics links now return to Home, where their features remain available.

## 2. How the screens are organised

Home starts with summary tiles, then shows projects beside the calendar and waiting list. Upcoming and overdue plans follow, with a collapsible Performance card at the bottom. On phones, the order is tiles, Waiting for you, Calendar, Upcoming and overdue, All projects, and Performance. Invalid project folders appear in one expandable list at the bottom of All projects.

## 3. Colour choices and how to change colours

The off-white background, dark green actions, and olive card accents remain. The shared colors are CSS variables in `frontend/src/index.css`; shell and card layouts are in `frontend/src/App.css`.

## 4. Calendar and local time

The calendar starts weeks on Monday and uses `Asia/Kolkata` for event dates. Its month controls stay together in one row and wrap when space is tight. Calendar events still open their project.

## 5. Local setup and errors

Home uses the existing project, schedule, calendar, and analytics requests. It shows loading, empty, and offline messages in the cards. The shell remains usable before API requests finish. The Performance card remembers whether it is open in local storage when the browser permits it.

## 6. Accessibility and small screens

The drawer has a two pixel olive focus ring. The dashboard follows the requested phone reading order, and its cards fit narrow screens. Performance uses a button with `aria-expanded` so its open state is clear to assistive technology.

## 7. Limits

Performance values come from results typed by the owner; Cloutsown does not read Instagram. Posting remains manual. Browser rendering and API behavior still need manual review.
