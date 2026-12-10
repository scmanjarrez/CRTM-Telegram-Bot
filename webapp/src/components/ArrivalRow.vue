<script setup lang="ts">
import { computed } from 'vue'
import type { ArrivalDto, Transport } from '@/api/types'
import LineBadge from '@/components/LineBadge.vue'
import { t } from '@/i18n'
import CountdownTime from '@/components/ui/CountdownTime.vue'
import { useCountdown } from '@/composables/useCountdown'

const props = withDefaults(
  defineProps<{
    arrival: ArrivalDto
    transport: Transport
    fetchedAt?: string
    hideLine?: boolean
    board?: boolean
  }>(),
  { hideLine: false, board: false },
)

const fetchedAt = new Date().toISOString()
const fetchedAtValue = computed(() => props.fetchedAt ?? fetchedAt)

const platformLabel = computed<string | null>(() => {
  if (!props.arrival.platform) return null
  if (props.transport === 'metro') return t('arrival.platform', { platform: props.arrival.platform })
  if (props.transport === 'cercanias') return t('arrival.track', { platform: props.arrival.platform })
  return null
})

const remaining = useCountdown(
  () => props.arrival.seconds,
  () => fetchedAtValue.value,
)

const arriving = computed<boolean>(() => remaining.value !== null && remaining.value <= 60)

const timeClass = computed<string>(() => (arriving.value ? 'text-success' : 'text-warning'))
</script>

<template>
  <div
    class="flex min-h-14 items-center gap-3"
    :class="[board ? 'py-3' : 'py-2', hideLine ? 'py-1' : '']"
  >
    <LineBadge v-if="!hideLine" :transport="transport" :line="arrival.line" size="lg" />
    <div class="min-w-0 flex-1">
      <p v-if="hideLine" class="line-clamp-2 break-words font-semibold text-text">
        {{ platformLabel ?? t('arrival.nextTrain') }}
      </p>
      <template v-else>
        <p class="line-clamp-2 break-words font-semibold text-text">{{ arrival.destination }}</p>
        <p v-if="platformLabel" class="line-clamp-1 break-words text-sm text-hint">{{ platformLabel }}</p>
      </template>
    </div>
    <div class="shrink-0 text-right" :class="timeClass">
      <CountdownTime
        :seconds="arrival.seconds"
        :fetched-at="fetchedAtValue"
        :size="board ? 'md' : 'sm'"
        bar
      />
    </div>
  </div>
</template>
