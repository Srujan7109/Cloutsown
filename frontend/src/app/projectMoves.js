export async function performMove(item, target, onAction) {
  if (target === 'building') {
    if (!window.confirm(`Approve this script?\n\nHook: ${item.script?.hook || item.hook || ''}\n\nNarration:\n${item.script?.narration || item.narration || ''}`)) return false
    return await onAction(item.id, 'script/approve') ? 'Script approved, moved to Building' : false
  }
  if (target === 'ready') {
    if (!window.confirm('Approve this video?')) return false
    return await onAction(item.id, 'video/approve') ? 'Video approved, moved to Ready' : false
  }
  if (target === 'scheduled') {
    const at = window.prompt('Enter the time you set in Instagram (ISO 8601 with offset)')
    if (!at) return false
    return await onAction(item.id, 'post/mark', 'POST', { state: 'scheduled', instagram_scheduled_at: at }) ? 'Moved to Scheduled' : false
  }
  if (target === 'posted') {
    const url = window.prompt('Reel link (optional)') || undefined
    return await onAction(item.id, 'post/mark', 'POST', { state: 'posted', instagram_url: url }) ? 'Moved to Posted' : false
  }
  if (target === 'undo') {
    if (!window.confirm('Undo this post status?')) return false
    return await onAction(item.id, 'post/mark', 'POST', { state: 'undo' }) ? `Moved back to ${item.status === 'posted' ? 'Scheduled' : 'Ready'}` : false
  }
  return false
}
