export function formatSeconds(s: number | null): string {
  if (s === null) return '—'
  if (s <= 60) return 'Llegando'
  if (s < 3600) return `${Math.floor(s / 60)} min`
  const hours = Math.floor(s / 3600)
  const minutes = Math.floor((s % 3600) / 60)
  return `${hours} h ${String(minutes).padStart(2, '0')} min`
}

export function formatDistance(m: number): string {
  if (m < 1000) return `${Math.round(m)} m`
  return `${(m / 1000).toFixed(1).replace('.', ',')} km`
}

export function formatClock(iso: string): string {
  return new Date(iso).toLocaleTimeString('es-ES', {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  })
}
