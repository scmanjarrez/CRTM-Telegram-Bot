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
  const km = Math.round(m / 100) / 10
  if (Number.isInteger(km)) return `${km} km`
  return `${km.toFixed(1).replace('.', ',')} km`
}

const LINK_WORDS = new Set(['de', 'del', 'la', 'el', 'los', 'las', 'y'])

export function prettifyName(raw: string): string {
  const parts = raw.split(/([\s\-/()]+)/)
  let wordIndex = 0
  return parts
    .map((token) => {
      if (!/\p{L}/u.test(token)) return token
      const isFirst = wordIndex === 0
      wordIndex++
      if (token !== token.toLocaleUpperCase('es-ES')) return token
      const lower = token.toLocaleLowerCase('es-ES')
      const letterCount = token.replace(/[^\p{L}]/gu, '').length
      if (letterCount >= 4) {
        return lower.charAt(0).toLocaleUpperCase('es-ES') + lower.slice(1)
      }
      if (!isFirst && LINK_WORDS.has(lower)) return lower
      return token
    })
    .join('')
}

export function formatClock(iso: string): string {
  return new Date(iso).toLocaleTimeString('es-ES', {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  })
}
