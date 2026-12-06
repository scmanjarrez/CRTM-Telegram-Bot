import { ref } from 'vue'
import { setThemeMode, type ThemeMode } from '@/telegram'

const STORAGE_KEY = 'crtm.theme'

function readStored(): ThemeMode {
  try {
    const v = localStorage.getItem(STORAGE_KEY)
    if (v === 'light' || v === 'dark' || v === 'auto') return v
  } catch {
    // Silencioso: almacenamiento no disponible.
  }
  return 'auto'
}

// Estado compartido a nivel de módulo: todas las vistas ven el mismo tema.
const mode = ref<ThemeMode>(readStored())

function setMode(m: ThemeMode): void {
  mode.value = m
  try {
    localStorage.setItem(STORAGE_KEY, m)
  } catch {
    // Silencioso: no se pudo persistir; el tema se aplica igualmente.
  }
  setThemeMode(m)
}

export function useTheme() {
  return {
    mode,
    setMode,
  }
}
