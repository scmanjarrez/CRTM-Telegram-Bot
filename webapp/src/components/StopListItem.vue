<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { ChevronRight, Star } from '@lucide/vue'
import type { ArrivalDto, StationRefDto, Transport } from '@/api/types'
import LineBadge from '@/components/LineBadge.vue'
import CountdownTime from '@/components/ui/CountdownTime.vue'
import { TRANSPORT_ICON, TRANSPORT_LABEL, stopPath } from '@/lib/transports'
import { formatDistance } from '@/lib/format'

const props = withDefaults(
  defineProps<{
    item: StationRefDto
    lines?: string[]
    distanceM?: number
    favorite?: boolean
    alias?: string
    flat?: boolean
    arrivals?: ArrivalDto[]
    fetchedAt?: string
  }>(),
  { flat: false },
)

const MAX_BADGES = 4
const MAX_ARRIVALS = 2

const TRANSPORT_COLOR: Record<Transport, string> = {
  metro: 'var(--t-metro)',
  cercanias: 'var(--t-cercanias)',
  emt: 'var(--t-emt)',
  interurbanos: 'var(--t-interurbanos)',
  bicimad: 'var(--t-bicimad)',
}

const visibleLines = computed(() => (props.lines ?? []).slice(0, MAX_BADGES))
const visibleArrivals = computed(() => (props.arrivals ?? []).slice(0, MAX_ARRIVALS))
const arrivalsFetchedAt = computed(() => props.fetchedAt ?? new Date().toISOString())
const hiddenCount = computed(() => Math.max(0, (props.lines ?? []).length - MAX_BADGES))
const title = computed(() => props.alias ?? props.item.name)
const showRealName = computed(() => props.alias !== undefined && props.alias !== props.item.name)

const rowClass = computed(() =>
  props.flat ? 'active:bg-surface-2' : 'rounded-card bg-surface active:opacity-80',
)
</script>

<template>
  <RouterLink
    :to="stopPath(item.transport, item.stationId)"
    class="flex min-h-14 items-center gap-3 px-4 py-3 text-text no-underline transition-opacity duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand"
    :class="rowClass"
  >
    <span
      class="flex size-10 shrink-0 items-center justify-center rounded-control text-on-brand-pastel"
      :style="{ backgroundColor: TRANSPORT_COLOR[item.transport] }"
    >
      <component
        :is="TRANSPORT_ICON[item.transport]"
        class="size-5"
        :aria-label="TRANSPORT_LABEL[item.transport]"
        role="img"
      />
    </span>

    <div class="flex min-w-0 flex-1 flex-col gap-1">
      <span class="flex items-center gap-1 truncate font-semibold text-text">
        <span class="truncate">{{ title }}</span>
        <Star
          v-if="favorite"
          class="size-3.5 shrink-0 fill-current text-warning"
          aria-label="Favorita"
        />
      </span>
      <span v-if="showRealName" class="truncate text-sm text-hint">{{ item.name }}</span>
      <span v-if="visibleLines.length > 0" class="flex flex-wrap items-center gap-1">
        <LineBadge
          v-for="line in visibleLines"
          :key="line"
          size="sm"
          :transport="item.transport"
          :line="line"
        />
        <span
          v-if="hiddenCount > 0"
          class="inline-flex h-6 items-center rounded-md bg-surface-2 px-2 text-sm font-semibold text-hint"
        >
          +{{ hiddenCount }}
        </span>
      </span>
      <ul
        v-if="visibleArrivals.length > 0"
        class="flex flex-col gap-1"
        aria-label="Próximas llegadas"
      >
        <li
          v-for="(arrival, index) in visibleArrivals"
          :key="index"
          class="flex items-center gap-2"
        >
          <LineBadge size="sm" :transport="item.transport" :line="arrival.line" />
          <p class="min-w-0 flex-1 truncate text-sm text-text">{{ arrival.destination }}</p>
          <CountdownTime size="sm" :seconds="arrival.seconds" :fetched-at="arrivalsFetchedAt" />
        </li>
      </ul>
    </div>

    <span
      v-if="distanceM !== undefined"
      class="shrink-0 text-lg font-semibold tabular-nums text-hint"
    >
      {{ formatDistance(distanceM) }}
    </span>
    <ChevronRight
      v-else
      class="size-4 shrink-0 text-hint"
      aria-hidden="true"
    />
  </RouterLink>
</template>
