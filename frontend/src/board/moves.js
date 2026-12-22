export function getLegalMoves(status) {
  if (status === 'idea') return { targets: [], reason: 'Approve the script first' }
  if (status === 'script_pending') return { targets: ['building'] }
  if (status === 'video_pending_approval') return { targets: ['ready'] }
  if (status === 'video_approved') return { targets: ['scheduled'] }
  if (status === 'scheduled') return { targets: ['posted', 'undo'] }
  if (status === 'posted') return { targets: ['undo'] }
  if (['script_approved', 'voice_done', 'captions_done'].includes(status)) return { targets: [], reason: 'Videos are built automatically' }
  return { targets: [] }
}

