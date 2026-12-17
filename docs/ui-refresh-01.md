# UI refresh 01

## 1. What changed

Cloutsown has a compact top bar, a slide-out navigation drawer, and responsive Home, New reel, Schedule, and Analytics screens. Home puts projects first and keeps the calendar and reminders beside them on wide screens. New reel groups idea writing, suggestions, provider choice, readiness, active work, and the future own-video feature into cards. Existing project review and post-kit actions remain available.

## 2. How the screens are organised

The top bar opens the drawer. The drawer contains Home, New reel, Schedule, and Analytics, plus a short tools and key check. Home contains the project filters and list, a month calendar, and a waiting list. New reel contains six cards. Schedule and Analytics keep their existing data and actions with the refreshed card style.

## 3. Colour choices and how to change colours

The background stays off-white and the main action colour stays dark green. Olive tints mark cards, borders, selected navigation, calendar days, and badges. Each status has its own readable tint. All interface colours are CSS variables together in `frontend/src/index.css`. Edit those variables there to change the palette.

## 4. Calendar and local time

The calendar starts weeks on Monday and uses `Asia/Kolkata` to group events by day. It shows planned posts, Instagram schedule times, completed posts, and overdue plans. The calendar endpoint reads each valid project's `post.json`; missing or invalid project data is skipped.

## 5. Local setup and errors

Ready check shows whether FFmpeg, ffprobe, and provider keys are configured, plus the counts of gameplay clips and music tracks. Music is optional. The API reports counts only. When the local API cannot be reached, the page shows the backend start command and a retry action.

## 6. Accessibility and small screens

Drawer, calendar days, project actions, and forms work with a keyboard and show a focus ring. The drawer closes with Escape or a click on its overlay, and focus returns to its button. The calendar moves above the project list on narrow screens. New reel uses two columns on desktop and one column on phones.

## 7. Limits

Cloutsown remains a local workspace. Instagram posting and analytics are still manual. “Your own video” is a placeholder for a later step. The calendar is a view of dates stored in project files; it does not contact Instagram.
