import { ref } from 'vue'

const STORAGE_KEY = 'crtm.radius'

export const RADII = [300, 500, 1000] as const
export type Radius = (typeof RADII)[number]

const DEFAULT_RADIUS: Radius = 500

function readStored(): Radius {
  try {
    const v = Number(localStorage.getItem(STORAGE_KEY))
    const found = RADII.find((r) => r === v)
    if (found !== undefined) return found
  } catch {
    // Silencioso: almacenamiento no disponible.
  }
  return DEFAULT_RADIUS
}

// Estado compartido a nivel de módulo: todas las vistas ven el mismo radio.
export const radius = ref<Radius>(readStored())

function setRadius(r: Radius): void {
  radius.value = r
  try {
    localStorage.setItem(STORAGE_KEY, String(r))
  } catch {
    // Silencioso: no se pudo persistir; el radio se aplica igualmente.
  }
}

export function useSettings() {
  return {
    radius,
    setRadius,
  }
}
