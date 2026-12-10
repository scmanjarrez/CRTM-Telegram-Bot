import { ref, type Ref } from 'vue'
import type { StationRefDto } from '@/api/types'
import { isTransport } from '@/lib/transports'

const STORAGE_KEY = 'crtm.recents'
const MAX_RECENTS = 5

function isStationRef(v: unknown): v is StationRefDto {
  if (typeof v !== 'object' || v === null) return false
  const o = v as Record<string, unknown>
  return (
    typeof o.transport === 'string' &&
    isTransport(o.transport) &&
    typeof o.stationId === 'string' &&
    typeof o.name === 'string'
  )
}

function readStored(): StationRefDto[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    if (raw === null) return []
    const parsed: unknown = JSON.parse(raw)
    if (!Array.isArray(parsed) || parsed.length > MAX_RECENTS) return []
    if (!parsed.every(isStationRef)) return []
    return parsed.map((r) => ({ transport: r.transport, stationId: r.stationId, name: r.name }))
  } catch {
    // Silencioso: almacenamiento no disponible o JSON corrupto.
  }
  return []
}

// Estado compartido a nivel de módulo: Inicio y Parada ven la misma lista.
const recents = ref<StationRefDto[]>(readStored())

function persist(list: StationRefDto[]): void {
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(list))
  } catch {
    // Silencioso: no se pudo persistir; la lista sigue en memoria.
  }
}

function record(stationRef: StationRefDto): void {
  // Solo se guardan los campos de la parada; nunca ubicación.
  const entry: StationRefDto = {
    transport: stationRef.transport,
    stationId: stationRef.stationId,
    name: stationRef.name,
  }
  const rest = recents.value.filter(
    (r) => !(r.transport === entry.transport && r.stationId === entry.stationId),
  )
  recents.value = [entry, ...rest].slice(0, MAX_RECENTS)
  persist(recents.value)
}

function remove(stationRef: StationRefDto): void {
  recents.value = recents.value.filter(
    (r) => !(r.transport === stationRef.transport && r.stationId === stationRef.stationId),
  )
  persist(recents.value)
}

export function useRecents(): {
  recents: Ref<StationRefDto[]>
  record: (ref: StationRefDto) => void
  remove: (ref: StationRefDto) => void
} {
  return {
    recents,
    record,
    remove,
  }
}
