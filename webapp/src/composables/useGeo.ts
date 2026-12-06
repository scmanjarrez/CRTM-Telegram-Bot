import { ref, type Ref } from 'vue'
import { locationManager } from '@tma.js/sdk'

export type GeoErrorCode = 'denied' | 'unavailable' | 'timeout'

export interface GeoCoords {
  lat: number
  lon: number
}

export type GeoState = 'idle' | 'asking' | 'ok' | 'error'

export class GeoError extends Error {
  readonly code: GeoErrorCode

  constructor(code: GeoErrorCode) {
    super(code)
    this.name = 'GeoError'
    this.code = code
  }
}

const GEO_TIMEOUT_MS = 10_000
const TG_MOUNT_TIMEOUT_MS = 5_000
const TG_LOCATION_TIMEOUT_MS = 10_000

function isTimeoutError(err: unknown): boolean {
  return err instanceof Error && err.name === 'TimeoutError'
}

async function fromBrowser(): Promise<GeoCoords> {
  if (!('geolocation' in navigator)) throw new GeoError('unavailable')
  try {
    const status = await navigator.permissions?.query({ name: 'geolocation' })
    if (status?.state === 'denied') throw new GeoError('denied')
  } catch (err) {
    if (err instanceof GeoError) throw err
    // La consulta de permisos no está soportada: seguimos con getCurrentPosition.
  }
  return new Promise((resolve, reject) => {
    navigator.geolocation.getCurrentPosition(
      (pos) => {
        resolve({ lat: pos.coords.latitude, lon: pos.coords.longitude })
      },
      (err) => {
        if (err.code === err.PERMISSION_DENIED) reject(new GeoError('denied'))
        else if (err.code === err.TIMEOUT) reject(new GeoError('timeout'))
        else reject(new GeoError('unavailable'))
      },
      { enableHighAccuracy: false, timeout: GEO_TIMEOUT_MS },
    )
  })
}

/**
 * Ubicación vía locationManager de Telegram.
 * Devuelve null si no está disponible (se debe usar el fallback del navegador).
 * Lanza GeoError("denied") si el usuario no concedió el permiso.
 */
async function fromTelegram(): Promise<GeoCoords | null> {
  if (!locationManager.isSupported()) return null
  try {
    if (!locationManager.isMounted()) await locationManager.mount({ timeout: TG_MOUNT_TIMEOUT_MS })
    if (!locationManager.isAvailable()) return null
    const data = await locationManager.requestLocation({ timeout: TG_LOCATION_TIMEOUT_MS })
    if (data === null) throw new GeoError('denied')
    return { lat: data.latitude, lon: data.longitude }
  } catch (err) {
    if (err instanceof GeoError) throw err
    if (isTimeoutError(err)) throw new GeoError('timeout')
    return null
  }
}

/**
 * Abre los ajustes de ubicación de Telegram para reactivar el permiso.
 * Devuelve false si no está soportado. Llamar solo desde un click del usuario.
 */
export function openLocationSettings(): boolean {
  if (!locationManager.isSupported()) return false
  locationManager.openSettings()
  return true
}

export function useGeo(): {
  position: Ref<GeoCoords | null>
  state: Ref<GeoState>
  error: Ref<GeoError | null>
  locate: () => Promise<GeoCoords>
} {
  const position = ref<GeoCoords | null>(null)
  const state = ref<GeoState>('idle')
  const error = ref<GeoError | null>(null)

  async function locate(): Promise<GeoCoords> {
    state.value = 'asking'
    error.value = null
    try {
      const coords = (await fromTelegram()) ?? (await fromBrowser())
      position.value = coords
      state.value = 'ok'
      return coords
    } catch (err) {
      const geoError =
        err instanceof GeoError ? err : new GeoError('unavailable')
      error.value = geoError
      state.value = 'error'
      throw geoError
    }
  }

  return { position, state, error, locate }
}
