<script setup lang="ts">
import { computed } from 'vue'
import { useCountdown } from '@/composables/useCountdown'
import { bcp47, t } from '@/i18n'

const props = withDefaults(
  defineProps<{
    seconds: number | null
    fetchedAt: string
    max?: number
    bar?: boolean
    size?: 'sm' | 'md' | 'lg'
    /** Alias de `default` (el panel negro ya no existe en v3). Se mantiene por compatibilidad. */
    tone?: 'default' | 'board'
  }>(),
  { max: 1800, bar: false, size: 'md', tone: 'default' },
)

const remaining = useCountdown(
  () => props.seconds,
  () => props.fetchedAt,
)

interface Cell {
  value: string
  unit: string
}

interface Display {
  word: string | null
  num: string
  unit: string
  cells: Cell[] | null
}

// Hora de llegada absoluta, calculada una sola vez desde fetchedAt + seconds.
const arrivalClock = computed<string | null>(() => {
  if (props.seconds === null) return null
  const fetched = Date.parse(props.fetchedAt)
  if (Number.isNaN(fetched)) return null
  return new Date(fetched + props.seconds * 1000).toLocaleTimeString(bcp47.value, {
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
  })
})

const display = computed<Display>(() => {
  const s = remaining.value
  const noEstimate = t('countdown.noEstimate')
  const unitMin = t('countdown.min')
  if (s === null) return { word: noEstimate, num: '', unit: '', cells: null }
  if (s <= 60) return { word: t('countdown.arriving'), num: '', unit: '', cells: null }
  if (s < 3600) {
    if (props.size === 'lg') {
      return {
        word: null,
        num: '',
        unit: '',
        cells: [{ value: String(Math.floor(s / 60)), unit: unitMin }],
      }
    }
    return { word: null, num: String(Math.floor(s / 60)), unit: unitMin, cells: null }
  }
  if (s < 7200) {
    const hours = Math.floor(s / 3600)
    const minutes = String(Math.floor((s % 3600) / 60)).padStart(2, '0')
    const label = t('countdown.hoursMinutes', { hours, minutes })
    if (props.size === 'lg') {
      return { word: null, num: '', unit: '', cells: [{ value: label, unit: unitMin }] }
    }
    return { word: null, num: label, unit: unitMin, cells: null }
  }
  if (arrivalClock.value === null) return { word: noEstimate, num: '', unit: '', cells: null }
  const atTime = t('countdown.atTime', { time: arrivalClock.value })
  if (props.size === 'lg') {
    return {
      word: atTime,
      num: '',
      unit: '',
      cells: [{ value: arrivalClock.value, unit: t('countdown.arrivalTime') }],
    }
  }
  return { word: atTime, num: '', unit: '', cells: null }
})

const text = computed<string>(() => {
  const d = display.value
  if (d.word) return d.word
  if (d.cells) return d.cells.map((c) => `${c.value} ${c.unit}`).join(' ')
  return d.unit ? `${d.num} ${d.unit}` : d.num
})

const arriving = computed<boolean>(() => remaining.value !== null && remaining.value <= 60)
const soon = computed<boolean>(() => remaining.value !== null && remaining.value <= 120)

const progress = computed<number>(() => {
  const s = remaining.value
  if (s === null || props.max <= 0) return 0
  return Math.min(1, Math.max(0, 1 - s / props.max))
})

const textSizeClass = computed<string>(() => {
  if (props.size === 'lg') return 'text-[40px]'
  if (props.size === 'sm') return 'text-[15px]'
  return 'text-[17px]'
})

const colorClass = computed<string>(() => {
  if (remaining.value === null) return 'text-hint'
  if (arriving.value) return 'text-success'
  if (soon.value) return 'text-warning'
  return 'text-text'
})

const isClockTime = computed<boolean>(
  () => remaining.value !== null && remaining.value >= 7200 && arrivalClock.value !== null,
)

const fillClass = computed<string>(() => (arriving.value ? 'bg-success' : 'bg-brand-pastel'))
</script>

<template>
  <div class="inline-flex max-w-full flex-col gap-1.5">
    <div v-if="display.cells" class="flex items-start gap-2">
      <div v-for="(c, i) in display.cells" :key="i" class="flex flex-col items-center">
        <span
          class="min-w-[64px] rounded-[16px] bg-surface px-3 py-2 text-center text-[34px] font-semibold leading-none tabular-nums text-text"
        >
          {{ c.value }}
        </span>
        <span class="mt-1 text-[12px] leading-4 text-hint">{{ c.unit }}</span>
      </div>
    </div>
    <span
      v-else
      class="inline-flex items-baseline gap-1 whitespace-nowrap tabular-nums leading-none"
      :class="
        isClockTime
          ? 'text-[13px] font-medium text-hint'
          : [textSizeClass, colorClass, 'font-semibold']
      "
    >
      <span
        v-if="arriving"
        class="inline-block size-1.5 self-center rounded-full bg-current animate-pulse-soft"
        aria-hidden="true"
      />
      {{ display.word ?? display.num }}
      <span v-if="display.unit" class="text-[13px] font-medium opacity-70">{{ display.unit }}</span>
    </span>
    <div v-if="bar" class="h-1 w-full overflow-hidden rounded-full bg-surface-3" aria-hidden="true">
      <div
        class="h-full rounded-full transition-[width] duration-200 ease-out"
        :class="fillClass"
        :style="{ width: `${progress * 100}%` }"
      />
    </div>
  </div>
</template>
