export function formatSeconds(value) {
  const seconds = Number(value)
  return Number.isFinite(seconds) ? `${seconds.toFixed(1)} s` : '0.0 s'
}
