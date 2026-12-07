<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink } from 'vue-router'
import { Bike, ChevronRight, MapPin, Star } from '@lucide/vue'
import type { ArrivalDto, StationRefDto, Transport } from '@/api/types'
import LineBadge from '@/components/LineBadge.vue'
import CountdownTime from '@/components/ui/CountdownTime.vue'
import { TRANSPORT_ICON, TRANSPORT_LABEL, stopPath } from '@/lib/transports'
import { formatDistance, prettifyName } from '@/lib/format'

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
    bici?: { bikes: number; docks: number; total: number }
    arrivalsStatus?: 'loading' | 'unavailable'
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

const visibleArrivals = computed(() => (props.arrivals ?? []).slice(0, MAX_ARRIVALS))
const remainingLines = computed(() => {
  const shown = new Set(visibleArrivals.value.map((arrival) => arrival.line))
  return (props.lines ?? []).filter((line) => !shown.has(line))
})
const visibleLines = computed(() => remainingLines.value.slice(0, MAX_BADGES))
const arrivalsFetchedAt = computed(() => props.fetchedAt ?? new Date().toISOString())
const hiddenCount = computed(() => Math.max(0, remainingLines.value.length - MAX_BADGES))
const title = computed(() => props.alias ?? props.item.name)
const showRealName = computed(() => props.alias !== undefined && props.alias !== props.item.name)
const bikesLabel = computed(() => (props.bici?.bikes === 1 ? 'bici' : 'bicis'))
const docksLabel = computed(() => (props.bici?.docks === 1 ? 'anclaje libre' : 'anclajes libres'))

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
      <span class="flex min-w-0 items-center gap-1 font-semibold text-text">
        <span class="min-w-0 flex-1 line-clamp-2 break-words">{{ title }}</span>
        <Star
          v-if="favorite"
          class="size-3.5 shrink-0 fill-current text-warning"
          aria-label="Favorita"
        />
      </span>
      <span
        v-if="item.transport === 'bicimad' && bici"
        class="flex items-center gap-2 text-sm text-text"
      >
        <Bike class="size-4 shrink-0 text-hint" aria-hidden="true" />
        <span>{{ bici.bikes }} {{ bikesLabel }}</span>
        <span aria-hidden="true">·</span>
        <span>{{ bici.docks }} {{ docksLabel }}</span>
      </span>
      <span v-if="showRealName" class="line-clamp-1 text-sm text-hint">{{ item.name }}</span>
      <span
        v-if="distanceM !== undefined"
        class="flex items-center gap-1 text-sm tabular-nums text-hint"
      >
        <MapPin class="size-3.5 shrink-0" aria-hidden="true" />{{ formatDistance(distanceM) }}
      </span>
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
      <p
        v-if="arrivalsStatus && visibleArrivals.length === 0 && !(item.transport === 'bicimad' && bici)"
        class="min-h-5 text-sm text-hint"
        :class="arrivalsStatus === 'loading' ? 'animate-pulse motion-reduce:animate-none' : ''"
      >
        {{
          arrivalsStatus === 'loading'
            ? item.transport === 'bicimad'
              ? 'Consultando disponibilidad…'
              : 'Consultando tiempos…'
            : item.transport === 'bicimad'
              ? 'Sin datos de bicis ahora'
              : 'Sin tiempos ahora'
        }}
      </p>
      <ul
        v-if="visibleArrivals.length > 0"
        class="flex flex-col gap-1"
        aria-label="Próximas llegadas"
      >
        <li
          v-for="(arrival, index) in visibleArrivals"
          :key="index"
          class="flex flex-wrap items-center gap-x-3 gap-y-0.5"
        >
          <LineBadge class="order-1" size="sm" :transport="item.transport" :line="arrival.line" />
          <CountdownTime
            class="order-2 ml-auto"
            size="md"
            :seconds="arrival.seconds"
            :fetched-at="arrivalsFetchedAt"
          />
          <p class="order-3 basis-full min-w-0 line-clamp-2 break-words text-sm text-hint">{{ prettifyName(arrival.destination) }}</p>
        </li>
      </ul>
    </div>

    <ChevronRight class="size-4 shrink-0 text-hint" aria-hidden="true" />
  </RouterLink>
</template>
