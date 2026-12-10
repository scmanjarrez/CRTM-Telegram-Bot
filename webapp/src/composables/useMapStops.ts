import { onBeforeUnmount, ref, shallowRef, watch, type Ref, type ShallowRef } from 'vue'
import { api } from '@/api/client'
import type { MapBBox, NearbyStopDto, Transport } from '@/api/types'

export const MIN_ZOOM: Record<Transport, number> = {
  metro: 11,
  cercanias: 12,
  bicimad: 14,
  emt: 15,
  interurbanos: 15,
}

export interface MapView {
  bbox: MapBBox
  zoom: number
}

export interface MapStopsState {
  stops: ShallowRef<NearbyStopDto[]>
  truncated: Ref<boolean>
  loading: Ref<boolean>
  error: Ref<boolean>
  needsZoom: Ref<boolean>
  onViewChange: (view: MapView) => void
}

const DEBOUNCE_MS = 250
const MARGIN = 0.3
const MAX_SIDE_DEG = 0.3

interface RequestRecord {
  key: string
  bbox: MapBBox
}

function bboxInside(inner: MapBBox, outer: MapBBox): boolean {
  return (
    inner.west >= outer.west &&
    inner.east <= outer.east &&
    inner.south >= outer.south &&
    inner.north <= outer.north
  )
}

function expandBBox(view: MapBBox): MapBBox {
  const dLon = (view.east - view.west) * MARGIN
  const dLat = (view.north - view.south) * MARGIN
  const expanded: MapBBox = {
    west: view.west - dLon,
    east: view.east + dLon,
    south: view.south - dLat,
    north: view.north + dLat,
  }
  const width = expanded.east - expanded.west
  const height = expanded.north - expanded.south
  if (width > MAX_SIDE_DEG || height > MAX_SIDE_DEG) return view
  return expanded
}

function visibleTooLarge(view: MapBBox): boolean {
  return view.east - view.west > MAX_SIDE_DEG || view.north - view.south > MAX_SIDE_DEG
}

export function useMapStops(transports: Ref<Transport[]>): MapStopsState {
  const stops = shallowRef<NearbyStopDto[]>([])
  const truncated = ref(false)
  const loading = ref(false)
  const error = ref(false)
  const needsZoom = ref(false)

  let lastView: MapView | null = null
  let lastRequest: RequestRecord | null = null
  let controller: AbortController | null = null
  let timer: ReturnType<typeof setTimeout> | null = null
  let disposed = false

  function activeTransports(zoom: number): { active: Transport[]; omitted: boolean } {
    const active = transports.value.filter((t) => MIN_ZOOM[t] <= zoom)
    const omitted = active.length < new Set(transports.value).size
    return { active, omitted }
  }

  function abortCurrent(): void {
    controller?.abort()
    controller = null
  }

  function clearStops(): void {
    stops.value = []
    truncated.value = false
  }

  async function load(view: MapView): Promise<void> {
    const { active, omitted } = activeTransports(view.zoom)
    needsZoom.value = omitted

    if (active.length === 0) {
      abortCurrent()
      lastRequest = null
      loading.value = false
      error.value = false
      clearStops()
      return
    }

    if (visibleTooLarge(view.bbox)) {
      abortCurrent()
      lastRequest = null
      loading.value = false
      needsZoom.value = true
      clearStops()
      return
    }

    const key = [...active].sort().join(',')
    if (
      lastRequest !== null &&
      lastRequest.key === key &&
      bboxInside(view.bbox, lastRequest.bbox)
    ) {
      return
    }

    const requested = expandBBox(view.bbox)
    abortCurrent()
    const current = new AbortController()
    controller = current
    lastRequest = { key, bbox: requested }
    loading.value = true

    try {
      const dto = await api.mapStops(active, requested, current.signal)
      if (controller !== current) return
      stops.value = dto.stops
      truncated.value = dto.truncated
      error.value = false
    } catch (err: unknown) {
      if (err instanceof Error && err.name === 'AbortError') return
      if (controller !== current) return
      lastRequest = null
      error.value = true
    } finally {
      if (controller === current) {
        controller = null
        loading.value = false
      }
    }
  }

  function schedule(view: MapView): void {
    lastView = view
    if (timer !== null) clearTimeout(timer)
    timer = setTimeout(() => {
      timer = null
      if (!disposed) void load(view)
    }, DEBOUNCE_MS)
  }

  function onViewChange(view: MapView): void {
    if (disposed) return
    schedule(view)
  }

  watch(
    transports,
    () => {
      if (lastView !== null) {
        lastRequest = null
        schedule(lastView)
      }
    },
    { deep: true },
  )

  onBeforeUnmount(() => {
    disposed = true
    if (timer !== null) clearTimeout(timer)
    timer = null
    abortCurrent()
  })

  return { stops, truncated, loading, error, needsZoom, onViewChange }
}
