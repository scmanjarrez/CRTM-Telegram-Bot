import { t } from '@/i18n'
import { getInitDataRaw } from '@/telegram'
import type {
  ErrorDto,
  FaresDto,
  FavoriteDto,
  FavoritesDto,
  FavoriteUpdate,
  LinesDto,
  MapBBox,
  MapStopsDto,
  MeDto,
  NearbyDto,
  NearbyRequest,
  PlansDto,
  RouteDto,
  RouteMatchesDto,
  SearchDto,
  StationsDto,
  StopArrivalsDto,
  StopDetailDto,
  Transport,
  TransportDto,
  TransportsDto,
  WeatherDto,
} from './types'

const API_BASE = '/api'

export class ApiError extends Error {
  readonly status: number
  readonly code: string
  readonly detail: string

  constructor(status: number, code: string, detail: string) {
    super(detail)
    this.name = 'ApiError'
    this.status = status
    this.code = code
    this.detail = detail
  }
}

export interface ApiRequestInit {
  method?: string
  body?: unknown
  signal?: AbortSignal
}

function isErrorDto(value: unknown): value is ErrorDto {
  if (typeof value !== 'object' || value === null) return false
  const candidate = value as Partial<Record<keyof ErrorDto, unknown>>
  return typeof candidate.error === 'string' && typeof candidate.detail === 'string'
}

async function fetchAuthed(path: string, init: ApiRequestInit = {}): Promise<Response> {
  const headers: Record<string, string> = {
    Authorization: `tma ${getInitDataRaw()}`,
  }
  if (init.body !== undefined) {
    headers['Content-Type'] = 'application/json'
  }

  try {
    return await fetch(`${API_BASE}${path}`, {
      method: init.method ?? 'GET',
      headers,
      body: init.body === undefined ? undefined : JSON.stringify(init.body),
      signal: init.signal,
    })
  } catch (err) {
    if (err instanceof Error && err.name === 'AbortError') throw err
    const detail = err instanceof Error ? err.message : t('errors.network')
    throw new ApiError(0, 'network', detail)
  }
}

function errorFromResponse(response: Response, text: string): ApiError {
  let parsed: unknown = undefined
  let isJson = true
  if (text.length > 0) {
    try {
      parsed = JSON.parse(text)
    } catch {
      isJson = false
    }
  }

  if (!isJson) {
    return new ApiError(response.status, 'network', response.statusText || t('errors.network'))
  }
  if (isErrorDto(parsed)) {
    return new ApiError(response.status, parsed.error, parsed.detail)
  }
  return new ApiError(response.status, 'unknown', t('errors.unknown'))
}

export async function apiFetch<T>(path: string, init: ApiRequestInit = {}): Promise<T> {
  const response = await fetchAuthed(path, init)
  const text = await response.text()

  if (!response.ok) {
    throw errorFromResponse(response, text)
  }

  if (response.status === 204 || text.length === 0) {
    return undefined as T
  }
  try {
    return JSON.parse(text) as T
  } catch {
    throw new ApiError(response.status, 'network', t('errors.invalidResponse'))
  }
}

function withQuery(path: string, params: Record<string, string | undefined>): string {
  const search = new URLSearchParams()
  for (const [key, value] of Object.entries(params)) {
    if (value !== undefined) search.set(key, value)
  }
  const query = search.toString()
  return query.length > 0 ? `${path}?${query}` : path
}

function stopPath(transport: Transport, id: string): string {
  return `/stops/${encodeURIComponent(transport)}/${encodeURIComponent(id)}`
}

export const api = {
  me(): Promise<MeDto> {
    return apiFetch<MeDto>('/me')
  },

  async transports(): Promise<TransportDto[]> {
    const data = await apiFetch<TransportsDto>('/transports')
    return data.transports
  },

  lines(transport: Transport): Promise<LinesDto> {
    return apiFetch<LinesDto>(`/lines/${encodeURIComponent(transport)}`)
  },

  lineStations(transport: Transport, line: string): Promise<StationsDto> {
    return apiFetch<StationsDto>(
      `/lines/${encodeURIComponent(transport)}/${encodeURIComponent(line)}/stations`,
    )
  },

  search(q: string, transport?: Transport): Promise<SearchDto> {
    return apiFetch<SearchDto>(withQuery('/search', { q, transport }))
  },

  stop(transport: Transport, id: string): Promise<StopDetailDto> {
    return apiFetch<StopDetailDto>(stopPath(transport, id))
  },

  arrivals(transport: Transport, id: string): Promise<StopArrivalsDto> {
    return apiFetch<StopArrivalsDto>(`${stopPath(transport, id)}/arrivals`)
  },

  nearby(req: NearbyRequest): Promise<NearbyDto> {
    return apiFetch<NearbyDto>('/nearby', { method: 'POST', body: req })
  },

  mapStops(
    transports: Transport[],
    bbox: MapBBox,
    signal?: AbortSignal,
  ): Promise<MapStopsDto> {
    const bboxParam = [bbox.west, bbox.south, bbox.east, bbox.north]
      .map((n) => n.toFixed(5))
      .join(',')
    return apiFetch<MapStopsDto>(
      withQuery('/map/stops', { t: transports.join(','), bbox: bboxParam }),
      { signal },
    )
  },

  routeSearch(code: string): Promise<RouteMatchesDto> {
    return apiFetch<RouteMatchesDto>(withQuery('/routes', { code }))
  },

  route(transport: Transport, id: string): Promise<RouteDto> {
    return apiFetch<RouteDto>(
      `/routes/${encodeURIComponent(transport)}/${encodeURIComponent(id)}`,
    )
  },

  async favorites(): Promise<FavoriteDto[]> {
    const data = await apiFetch<FavoritesDto>('/favorites')
    return data.favorites
  },

  putFavorite(transport: Transport, id: string, alias?: string): Promise<FavoriteDto> {
    const body: FavoriteUpdate = { alias: alias ?? null }
    return apiFetch<FavoriteDto>(
      `/favorites/${encodeURIComponent(transport)}/${encodeURIComponent(id)}`,
      { method: 'PUT', body },
    )
  },

  deleteFavorite(transport: Transport, id: string): Promise<void> {
    return apiFetch<void>(
      `/favorites/${encodeURIComponent(transport)}/${encodeURIComponent(id)}`,
      { method: 'DELETE' },
    )
  },

  weather(): Promise<WeatherDto> {
    return apiFetch<WeatherDto>('/weather')
  },

  fares(): Promise<FaresDto> {
    return apiFetch<FaresDto>('/fares')
  },

  async plans(): Promise<PlansDto['plans']> {
    const data = await apiFetch<PlansDto>('/plans')
    return data.plans
  },

  sendPlan(idx: number): Promise<void> {
    return apiFetch<void>(`/plans/${idx}/send`, { method: 'POST' })
  },

  async planBlob(idx: number): Promise<Blob> {
    const response = await fetchAuthed(`/plans/${idx}/file`)
    if (!response.ok) {
      const text = await response.text()
      throw errorFromResponse(response, text)
    }
    return response.blob()
  },
}
