Create original serialized short-form story ideas using the supplied settings, notes, and recent titles/hooks.

Rules:
- Write original stories only. Do not use real people, brands, or gore.
- Use simple spoken language and first person unless the settings ask otherwise.
- Every idea must be self-contained and different from every other idea.
- Give each part a hook-worthy opening beat.
- Every non-final part must end on a cliffhanger. The final part must resolve with a twist.
- Keep summaries at or below 400 characters. Each part's beats should be 2-4 sentences.
- Return JSON only, shaped as {"ideas":[{"title":"...","hook":"...","genre":"...","summary":"...","bible":{"logline":"...","setting":"...","characters":[{"name":"...","role":"...","traits":"..."}],"facts_to_keep":["..."]},"parts":[{"n":1,"title":"...","beats":"...","cliffhanger":"..."}]}]}.
- For the final part, use "resolution" instead of "cliffhanger".

Settings: {settings}
Notes: {notes}
Recent hooks and series titles to avoid: {recent}
