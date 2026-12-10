import { ref } from 'vue'
import { api, ApiError } from '@/api/client'
import type { FavoriteDto, StationRefDto, Transport } from '@/api/types'
import { haptic } from '@/telegram'
import { t } from '@/i18n'

// Estado compartido a nivel de módulo: todas las vistas ven la misma lista.
const favorites = ref<FavoriteDto[]>([])
const loaded = ref(false)
const loading = ref(false)
const error = ref<ApiError | null>(null)

function toApiError(err: unknown): ApiError {
  if (err instanceof ApiError) return err
  const detail = err instanceof Error ? err.message : t('errors.network')
  return new ApiError(0, 'network', detail)
}

function findIn(list: FavoriteDto[], t: Transport, id: string): FavoriteDto | undefined {
  return list.find((f) => f.ref.transport === t && f.ref.stationId === id)
}

async function load(force = false): Promise<void> {
  if (loaded.value && !force) return
  loading.value = true
  try {
    favorites.value = await api.favorites()
    loaded.value = true
    error.value = null
  } catch (err) {
    error.value = toApiError(err)
  } finally {
    loading.value = false
  }
}

function find(t: Transport, id: string): FavoriteDto | undefined {
  return findIn(favorites.value, t, id)
}

function isFavorite(t: Transport, id: string): boolean {
  return find(t, id) !== undefined
}

function upsert(entry: FavoriteDto): void {
  const others = favorites.value.filter(
    (f) => !(f.ref.transport === entry.ref.transport && f.ref.stationId === entry.ref.stationId),
  )
  favorites.value = [...others, entry]
}

async function toggle(stationRef: StationRefDto): Promise<boolean> {
  const { transport: t, stationId: id } = stationRef
  const previous = favorites.value
  const wasFavorite = isFavorite(t, id)

  if (wasFavorite) {
    // Optimista: quitar ya; rollback si la API falla.
    favorites.value = previous.filter(
      (f) => !(f.ref.transport === t && f.ref.stationId === id),
    )
    try {
      await api.deleteFavorite(t, id)
      return false
    } catch {
      favorites.value = previous
      haptic('error')
      return true
    }
  }

  // Optimista: añadir ya con el nombre de la parada como alias provisional.
  favorites.value = [...previous, { ref: stationRef, alias: stationRef.name }]
  try {
    const saved = await api.putFavorite(t, id)
    upsert(saved)
    haptic('success')
    return true
  } catch {
    favorites.value = previous
    haptic('error')
    return false
  }
}

async function rename(stationRef: StationRefDto, alias: string): Promise<void> {
  const trimmed = alias.trim()
  const value = trimmed.length > 0 ? trimmed : undefined
  const saved = await api.putFavorite(stationRef.transport, stationRef.stationId, value)
  upsert(saved)
}

export function useFavorites() {
  return {
    favorites,
    loading,
    error,
    load,
    find,
    isFavorite,
    toggle,
    rename,
  }
}
