"""Status driven station order."""

STEPS = {
    "script_approved": "voice",
    "voice_done": "captions",
    "captions_done": "video",
}

STATUSES = (
    "script_pending",
    "script_approved",
    "voice_done",
    "captions_done",
    "video_pending_approval",
    "video_approved",
    "scheduled",
    "posted",
)
