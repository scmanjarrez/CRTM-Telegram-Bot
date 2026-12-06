// Espejo manual de src/crtm_bot/web/schemas.py (claves camelCase tal como las serializa la API).

export type Transport = 'bicimad' | 'metro' | 'cercanias' | 'emt' | 'interurbanos'

export interface ErrorDto {
  error: string
  detail: string
}

export interface MeDto {
  id: number
  firstName: string
  isAdmin: boolean
}

export interface TransportDto {
  id: Transport
  label: string
  hasLines: boolean
}

export interface TransportsDto {
  transports: TransportDto[]
}

export interface StationRefDto {
  transport: Transport
  stationId: string
  name: string
}

export interface LinesDto {
  lines: string[]
}

export interface StationsDto {
  stations: StationRefDto[]
}

export interface SearchDto {
  results: StationRefDto[]
}

export interface StopDetailDto {
  ref: StationRefDto
  lat: number
  lon: number
  lines: string[]
  isFavorite: boolean
  alias: string | null
}

export interface ArrivalDto {
  line: string
  destination: string
  seconds: number | null
  platform: string | null
  realtime: boolean
}

export interface BiciDto {
  active: boolean
  bikes: number
  docks: number
  total: number
  address: string
}

export interface StopArrivalsDto {
  ref: StationRefDto
  arrivals: ArrivalDto[]
  bici: BiciDto | null
  fetchedAt: string
}

export interface NearbyRequest {
  lat: number
  lon: number
  radiusM?: number
  transports: Transport[]
}

export interface NearbyStopDto {
  ref: StationRefDto
  distanceM: number
  lat: number
  lon: number
  lines: string[]
}

export interface NearbyDto {
  stops: NearbyStopDto[]
}

export interface MapStopsDto {
  stops: NearbyStopDto[]
  truncated: boolean
}

export interface MapBBox {
  west: number
  south: number
  east: number
  north: number
}

export interface RouteMatchDto {
  transport: Transport
  routeId: string
  code: string
  name: string
}

export interface RouteMatchesDto {
  routes: RouteMatchDto[]
}

export interface RouteStopDto {
  id: number
  name: string
  lat: number
  lon: number
}

export interface RouteVariantDto {
  direction: number
  headsign: string
  stops: RouteStopDto[]
}

export interface RouteDto {
  transport: Transport
  routeId: string
  code: string
  name: string
  variants: RouteVariantDto[]
}

export interface FavoriteDto {
  ref: StationRefDto
  alias: string
}

export interface FavoritesDto {
  favorites: FavoriteDto[]
}

export interface FavoriteUpdate {
  alias?: string | null
}

export interface WeatherSnapshotDto {
  summary: string
  humidity: number
  /** Probabilidad de precipitación en porcentaje (0-100). */
  precipProbability: number | null
  temperature: number | null
  tempMin: number | null
  tempMax: number | null
  unixTime: number | null
  /** Identificador de icono de la API MBC. */
  iconId: string | null
  /** Código de condición meteorológica de la API MBC. */
  weatherConditionCode: string | null
  /** Sensación térmica en grados Celsius. */
  feltTemperature: number | null
  /** Punto de rocío en grados Celsius. */
  dewPoint: number | null
  /** Presión atmosférica en hPa. */
  pressure: number | null
  /** Índice UV. */
  uvi: number | null
  /** Nubosidad en porcentaje (0-100). */
  clouds: number | null
  /** Visibilidad en km. */
  visibility: number | null
  /** Dirección del viento en grados, de dónde sopla (0-360). */
  windBearing: number | null
  /** Velocidad del viento en km/h. */
  windSpeed: number | null
  /** Racha de viento en km/h. */
  windGust: number | null
  /** Precipitación de lluvia en mm. */
  rain: number | null
  /** Precipitación de nieve en mm. */
  snow: number | null
  /** Hora de salida del sol en UTC (segundos Unix). */
  sunriseUnixTime: number | null
  /** Hora de puesta del sol en UTC (segundos Unix). */
  sunsetUnixTime: number | null
}

export interface WeatherDto {
  now: WeatherSnapshotDto
  hours: WeatherSnapshotDto[]
  days: WeatherSnapshotDto[]
}

export interface FareItemDto {
  name: string
  price: string
  note: string | null
}

export interface FareGroupDto {
  name: string
  items: FareItemDto[]
}

export interface FaresDto {
  validFrom: string
  source: string
  groups: FareGroupDto[]
}

export interface PlanDto {
  index: number
  name: string
  directUrl: string | null
  kind: 'pdf' | 'image'
}

export interface PlansDto {
  plans: PlanDto[]
}
