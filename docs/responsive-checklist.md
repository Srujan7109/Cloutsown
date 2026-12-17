# Responsive check checklist

Use this table when checking the page in a browser. Keep DevTools device emulation and browser zoom level noted for each run. Check both portrait and landscape for phones. At 200% zoom, confirm the content reflows at 320 CSS pixels and only nested controls such as the calendar or filter chips scroll when needed.

| Viewport | Home | New reel | Schedule | Analytics | Project panel | Drawer open | Error banner |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 320 px | Calendar first; no page scroll | One card column; fields fit | Rows wrap | Charts fit card | Full-screen; buttons reachable | Drawer scrolls; body locked | Text and actions wrap |
| 375 px | Filters scroll inside list | No sideways overflow | Long dates wrap | Bars stay in cards | Video fits sheet | Safe areas and Escape work | Retry and dismiss fit |
| 414 px | Calendar days stay square | No clipped buttons | Rows remain readable | Labels have titles | Sheet scrolls inside | Focus returns on close | Long backend text wraps |
| 600 px | One column; stacked projects | Cards adapt to width | Rows stack in narrow card | Charts reflow by container | Full-screen sheet | Overlay closes on click | Actions wrap |
| 768 px | One column; calendar first | Auto-fit cards | List uses available width | Charts use container width | Side panel at this width | Drawer stays within viewport | Banner stays inside shell |
| 1024 px | Two columns; calendar first rule ends | Cards auto-fit | No clipping | Metric cards fit | Side panel | Drawer is independently scrollable | No horizontal page scroll |
| 1280 px | Main list and side column | Cards form columns | Rows use available width | Charts form columns | Side panel | Focus and overlay work | Message stays readable |
| 1440 px | Content maxes at 1440 px | Cards keep readable width | No stretched text | Charts stay bounded | Side panel | Drawer width stays capped | Banner stays bounded |
| 1920 px | Content maxes at 1600 px | Cards do not stretch too far | Long labels truncate or wrap | Bars scale to modules | Side panel | Drawer remains capped | Content lines stay readable |
| 2560 px | Centered 1600 px shell | Same readable card widths | No wide text lines | Charts stay inside shell | Panel stays capped | Drawer remains capped | Banner remains readable |
| 3840 px | Centered content; no giant columns | Cards remain bounded | Labels remain readable | Charts remain bounded | Panel stays capped | Drawer remains capped | Banner remains readable |
| 667 × 375 landscape | Calendar stays usable | Inputs remain full width | Rows wrap | Charts can scroll page vertically | Sheet and actions fit height | Drawer scrolls within 100dvh | Banner wraps without clipping |
| 844 × 390 landscape | No horizontal page scroll | Cards adapt to width | Row actions wrap | No chart overflow | Sheet stays within viewport | Bottom health summary can be reached | Dismiss stays reachable |
| 200% zoom | Reflows at 320 CSS px | One column when needed | No page-level sideways scroll | Labels remain visible | Modal controls stay reachable | Body stays locked; drawer scrolls | Text and both actions remain visible |
