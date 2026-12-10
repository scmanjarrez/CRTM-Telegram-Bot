import { bcp47, t } from '@/i18n'

export function formatSeconds(s: number | null): string {
  if (s === null) return '—'
  if (s <= 60) return t('format.arriving')
  if (s < 3600) return t('format.minutes', { count: Math.floor(s / 60) })
  const hours = Math.floor(s / 3600)
  const minutes = String(Math.floor((s % 3600) / 60)).padStart(2, '0')
  return t('format.hoursMinutes', { hours, minutes })
}

export function formatDistance(m: number): string {
  if (m < 1000) return t('format.meters', { count: Math.round(m) })
  const km = Math.round(m / 100) / 10
  const value = new Intl.NumberFormat(bcp47.value, {
    maximumFractionDigits: 1,
    useGrouping: false,
  }).format(km)
  return t('format.kilometers', { value })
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
      if (token !== token.toLocaleUpperCase(bcp47.value)) return token
      const lower = token.toLocaleLowerCase(bcp47.value)
      const letterCount = token.replace(/[^\p{L}]/gu, '').length
      if (letterCount >= 4) {
        return lower.charAt(0).toLocaleUpperCase(bcp47.value) + lower.slice(1)
      }
      if (!isFirst && LINK_WORDS.has(lower)) return lower
      return token
    })
    .join('')
}

export function formatClock(iso: string): string {
  return new Date(iso).toLocaleTimeString(bcp47.value, {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  })
}
