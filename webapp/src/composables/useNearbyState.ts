import { reactive } from 'vue'
import type { Transport } from '@/api/types'
import type { GeoCoords } from '@/composables/useGeo'
import { TRANSPORT_ORDER } from '@/lib/transports'

export type OriginKind = 'me' | 'tap' | 'zone' | 'stop'

export interface Origin {
  kind: OriginKind
  name?: string
}

export interface SearchPoint extends GeoCoords {
  origin: Origin
}

export type SheetState = 'peek' | 'half' | 'full'

export const RADII = [300, 500, 1000] as const
export type Radius = (typeof RADII)[number]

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
    radius: 500,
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
