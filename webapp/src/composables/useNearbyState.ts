import { reactive, watch } from 'vue'
import type { Transport } from '@/api/types'
import type { GeoCoords } from '@/composables/useGeo'
import { RADII, radius as defaultRadius, type Radius } from '@/composables/useSettings'
import { TRANSPORT_ORDER } from '@/lib/transports'

export { RADII }
export type { Radius }

export type OriginKind = 'me' | 'tap' | 'zone' | 'stop'

export interface Origin {
  kind: OriginKind
  name?: string
}

export interface SearchPoint extends GeoCoords {
  origin: Origin
}

export type SheetState = 'peek' | 'half' | 'full'

export interface NearbyViewState {
  point: SearchPoint | null
  radius: Radius
  transports: Transport[]
  selectedId: string | null
  sheetState: SheetState
  view: { lat: number; lon: number; zoom: number } | null
}

function defaultState(): NearbyViewState {
  return {
    point: null,
    radius: defaultRadius.value,
    transports: [...TRANSPORT_ORDER],
    selectedId: null,
    sheetState: 'peek',
    view: null,
  }
}

// Estado en memoria (singleton de módulo). Nunca en storage ni en la URL:
// la ubicación es dato sensible y se pierde al recargar.
export const nearbyState = reactive<NearbyViewState>(defaultState())

export function resetNearbyState(): void {
  Object.assign(nearbyState, defaultState())
}

watch(defaultRadius, (r) => {
  nearbyState.radius = r
})
