<script setup lang="ts">
import { computed } from 'vue'
import type { Transport } from '@/api/types'
import { t } from '@/i18n'
import { lineColor, relativeLuminance } from '@/lib/lineColors'

const props = withDefaults(
  defineProps<{
    transport: Transport
    line: string
    size?: 'sm' | 'md' | 'lg'
  }>(),
  { size: 'md' },
)

const color = computed(() => lineColor(props.transport, props.line))

const label = computed(() => {
  const match = /^CRTM_\d+_(.+?)_*$/.exec(props.line)
  return match ? match[1].replaceAll('_', '') : props.line
})

const sizeClass = computed(() => {
  if (props.size === 'lg') return 'h-9 min-w-9 text-[18px]'
  if (props.size === 'sm') return 'h-6 min-w-6 text-[13px]'
  return 'h-7 min-w-7 text-[15px]'
})

const isLightBg = computed(() => relativeLuminance(color.value.bg) > 0.8)
</script>

<template>
  <span
    role="img"
    class="inline-flex items-center justify-center rounded-[8px] px-1.5 font-semibold tabular-nums"
    :class="[sizeClass, isLightBg ? 'ring-1 ring-inset ring-separator' : '']"
    :style="{ backgroundColor: color.bg, color: color.fg }"
    :aria-label="t('common.lineCode', { code: label })"
  >
    {{ label }}
  </span>
</template>
