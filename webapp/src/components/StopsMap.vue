<script setup lang="ts">
import { LocateFixed } from '@lucide/vue'
import type * as Leaflet from 'leaflet'
import { computed, onBeforeUnmount, ref, toRef, watch } from 'vue'
import type { NearbyStopDto, Transport } from '@/api/types'
import { useLeafletBase } from '@/composables/useLeafletBase'
import { type MapView, useMapStops } from '@/composables/useMapStops'
import { TRANSPORT_COLOR } from '@/lib/transports'

interface Point {
  lat: number
  lon: number
}

const props = withDefaults(
  defineProps<{
    transports: Transport[]
    selectedKey?: string | null
    userLocation?: Point | null
    center?: Point
    zoom?: number
    noticeClass?: string
    showZoom?: boolean
    extraStops?: NearbyStopDto[]
    followUserOnReady?: boolean
  }>(),
  {
    followUserOnReady: false,
    selectedKey: null,
    userLocation: null,
    center: () => ({ lat: 40.4168, lon: -3.7038 }),
    zoom: 13,
    noticeClass: 'top-3',
    showZoom: true,
    extraStops: () => [],
  },
)

const emit = defineEmits<{
  select: [stop: NearbyStopDto]
  moveend: [view: { lat: number; lon: number; zoom: number }]
  tap: [pos: Point]
}>()

const container = ref<HTMLDivElement | null>(null)
const {
  lib,
  map,
  ready,
  failed,
  recenter: baseRecenter,
} = useLeafletBase(container, {
  center: props.center,
  zoom: props.zoom,
  preferCanvas: true,
  zoomPosition: 'topright',
})
const { stops, truncated, needsZoom, onViewChange } = useMapStops(toRef(props, 'transports'))

let stopLayer: Leaflet.LayerGroup | null = null
let userLayer: Leaflet.LayerGroup | null = null
let themeObserver: MutationObserver | null = null

const notice = computed<string | null>(() => {
  if (needsZoom.value) return 'Acerca el mapa para ver más paradas de bus'
  if (truncated.value) return 'Hay más paradas: acerca el mapa'
  return null
})
const noticeVisible = ref(false)
let noticeTimer: ReturnType<typeof setTimeout> | null = null

watch(
  notice,
  (text) => {
    if (noticeTimer !== null) {
      clearTimeout(noticeTimer)
      noticeTimer = null
    }
    noticeVisible.value = text !== null
    if (text === null) return
    noticeTimer = setTimeout(() => {
      noticeVisible.value = false
      noticeTimer = null
    }, 5000)
  },
  { immediate: true },
)

watch(
  () => props.transports,
  () => {
    if (notice.value === null) return
    if (noticeTimer !== null) {
      clearTimeout(noticeTimer)
      noticeTimer = null
    }
    noticeVisible.value = true
    noticeTimer = setTimeout(() => {
      noticeVisible.value = false
      noticeTimer = null
    }, 5000)
  },
  { deep: true },
)

function cssVar(name: string): string {
  return getComputedStyle(document.documentElement).getPropertyValue(name).trim()
}

function stopKey(stop: NearbyStopDto): string {
  return `${stop.ref.transport}:${stop.ref.stationId}`
}

function paintStops(): void {
  const l = lib.value
  const layer = stopLayer
  if (!l || !layer) return
  layer.clearLayers()

  const colors = new Map<Transport, string>()
  const colorOf = (t: Transport): string => {
    let color = colors.get(t)
    if (color === undefined) {
      color = cssVar(`--t-${t}`) || TRANSPORT_COLOR[t]
      colors.set(t, color)
    }
    return color
  }
  const pastel = cssVar('--c-brand-pastel')
  const white = cssVar('--c-surface')

  const painted = new Set<string>()
  const all = [...stops.value, ...props.extraStops]
  for (const stop of all) {
    const key = stopKey(stop)
    if (painted.has(key)) continue
    painted.add(key)
    const selected = key === props.selectedKey
    const marker = l.circleMarker([stop.lat, stop.lon], {
      radius: selected ? 10 : 6,
      color: selected ? pastel : white,
      weight: selected ? 3 : 2,
      fillColor: colorOf(stop.ref.transport),
      fillOpacity: 0.9,
    })
    const onClick = (e: Leaflet.LeafletMouseEvent): void => {
      l.DomEvent.stopPropagation(e)
      emit('select', stop)
    }
    marker.on('click', onClick)
    layer.addLayer(marker)
    const hit = l.circleMarker([stop.lat, stop.lon], {
      radius: 22,
      stroke: false,
      fillOpacity: 0,
      interactive: true,
    })
    hit.on('click', onClick)
    layer.addLayer(hit)
  }
}

function paintUser(): void {
  const l = lib.value
  const layer = userLayer
  if (!l || !layer) return
  layer.clearLayers()

  const loc = props.userLocation
  if (!loc) return
  const brand = cssVar('--c-brand')
  layer.addLayer(
    l.circleMarker([loc.lat, loc.lon], {
      radius: 20,
      stroke: false,
      fillColor: brand,
      fillOpacity: 0.25,
      interactive: false,
    }),
  )
  const dot = l.circleMarker([loc.lat, loc.lon], {
    radius: 9,
    color: '#ffffff',
    weight: 3,
    fillColor: brand,
    fillOpacity: 1,
    interactive: false,
  })
  layer.addLayer(dot)
  dot.bringToFront()
}

function paintAll(): void {
  paintStops()
  paintUser()
}

function emitView(): void {
  const m = map.value
  if (!m) return
  const bounds = m.getBounds()
  const center = m.getCenter()
  const zoom = m.getZoom()
  const view: MapView = {
    bbox: {
      west: bounds.getWest(),
      south: bounds.getSouth(),
      east: bounds.getEast(),
      north: bounds.getNorth(),
    },
    zoom,
  }
  onViewChange(view)
  emit('moveend', { lat: center.lat, lon: center.lng, zoom })
}

watch(ready, (isReady) => {
  const l = lib.value
  const m = map.value
  if (!isReady || !l || !m || stopLayer !== null) return

  stopLayer = l.layerGroup().addTo(m)
  userLayer = l.layerGroup().addTo(m)
  m.on('moveend', emitView)
  m.on('click', (e: Leaflet.LeafletMouseEvent) => {
    emit('tap', { lat: e.latlng.lat, lon: e.latlng.lng })
  })

  themeObserver = new MutationObserver(paintAll)
  themeObserver.observe(document.documentElement, {
    attributes: true,
    attributeFilter: ['data-theme'],
  })

  paintAll()
  emitView()
  if (props.followUserOnReady && props.userLocation) {
    baseRecenter(props.userLocation.lat, props.userLocation.lon, 15)
  }
})

watch([stops, () => props.selectedKey], paintStops)
watch(() => props.extraStops, paintStops)
watch(() => props.userLocation, paintUser, { deep: true })

function flyTo(lat: number, lon: number, zoom?: number): void {
  baseRecenter(lat, lon, zoom)
}

function recenter(): void {
  const loc = props.userLocation
  if (loc) {
    baseRecenter(loc.lat, loc.lon)
    return
  }
  baseRecenter(props.center.lat, props.center.lon, props.zoom)
}

defineExpose({ recenter, flyTo })

onBeforeUnmount(() => {
  if (noticeTimer !== null) {
    clearTimeout(noticeTimer)
    noticeTimer = null
  }
  themeObserver?.disconnect()
  themeObserver = null
  stopLayer = null
  userLayer = null
})
</script>

<template>
  <div :class="['relative h-full w-full', { 'no-zoom': !showZoom }]">
    <div ref="container" class="h-full w-full" />
    <p
      v-if="failed"
      class="absolute inset-0 flex items-center justify-center p-4 text-center text-sm text-hint"
      role="status"
    >
      Mapa no disponible
    </p>
    <p
      v-show="noticeVisible && notice !== null && !failed"
      role="status"
      :class="[
        'pointer-events-none absolute left-1/2 z-[500] -translate-x-1/2 rounded-full bg-surface px-3 py-1.5 whitespace-nowrap text-footnote shadow-float',
        noticeClass,
      ]"
    >
      {{ notice }}
    </p>
    <button
      v-if="userLocation && !failed"
      type="button"
      class="absolute right-3 bottom-20 z-[500] flex h-11 w-11 items-center justify-center rounded-full bg-surface text-text shadow-float outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
      aria-label="Centrar mapa"
      title="Centrar mapa"
      @click="recenter"
    >
      <LocateFixed :size="20" aria-hidden="true" />
    </button>
  </div>
</template>

<style scoped>
.no-zoom :deep(.leaflet-control-zoom) {
  display: none;
}
</style>
