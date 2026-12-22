export const boardColumns = [
  { id: 'ideas', title: 'Ideas', hint: 'Story ideas waiting to become scripts.', statuses: [], readOnly: false, enabled: true },
  { id: 'script_review', title: 'Script review', hint: 'Scripts waiting for your approval.', statuses: ['script_pending'], readOnly: true, enabled: true },
  { id: 'building', title: 'Building', hint: 'Approved scripts moving through production.', statuses: ['script_approved', 'voice_done', 'captions_done'], readOnly: true, enabled: true },
  { id: 'video_review', title: 'Video review', hint: 'Videos waiting for your approval.', statuses: ['video_pending_approval'], readOnly: true, enabled: true },
  { id: 'ready', title: 'Ready', hint: 'Approved videos ready for your post kit.', statuses: ['video_approved'], readOnly: true, enabled: true },
  { id: 'scheduled', title: 'Scheduled', hint: 'Reels you have scheduled.', statuses: ['scheduled'], readOnly: true, enabled: true },
  { id: 'posted', title: 'Posted', hint: 'Reels you have marked as posted.', statuses: ['posted'], readOnly: true, enabled: true },
]
