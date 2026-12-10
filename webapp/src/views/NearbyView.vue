<script setup lang="ts">
import { computed, nextTick, onBeforeUnmount, onMounted, ref, toRef, watch } from 'vue'
import { LocateFixed, Search, SlidersHorizontal, X } from '@lucide/vue'
import { api } from '@/api/client'
import type {
  ArrivalDto,
  BiciDto,
  NearbyDto,
  NearbyStopDto,
  StationRefDto,
  Transport,
} from '@/api/types'
import { useAsync } from '@/composables/useAsync'
import { GeoError, openLocationSettings, useGeo, type GeoCoords } from '@/composables/useGeo'
import {
  RADII,
  nearbyState,
  type Origin,
  type SearchPoint,
  type SheetState,
} from '@/composables/useNearbyState'
import BottomSheet from '@/components/ui/BottomSheet.vue'
import ListGroup from '@/components/ui/ListGroup.vue'
import SegmentedControl from '@/components/ui/SegmentedControl.vue'
import SkeletonList from '@/components/SkeletonList.vue'
import StateViews from '@/components/StateViews.vue'
import StopListItem from '@/components/StopListItem.vue'
import StopPeek from '@/components/StopPeek.vue'
import StopsMap from '@/components/StopsMap.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiMarquee from '@/components/ui/UiMarquee.vue'
import { t, tn } from '@/i18n'
import { formatDistance } from '@/lib/format'
import { TRANSPORT_COLOR, TRANSPORT_ICON, TRANSPORT_LABEL, TRANSPORT_ORDER } from '@/lib/transports'

const DEBOUNCE_MS = 300
const SEARCH_DEBOUNCE_MS = 250
const ARRIVALS_BICI_STOPS = 2
const ARRIVALS_CONCURRENCY = 2
const ARRIVALS_PER_STOP = 2
const ARRIVALS_TIMEOUT_MS = 8000
const MIN_QUERY_LENGTH = 2
const MAX_RESULTS = 6
const ZONE_THRESHOLD_M = 150
const PEEK_HEIGHT = 180
const DEFAULT_ZOOM = 13
// Puerta del Sol: vista inicial sin ubicación.
const DEFAULT_CENTER: GeoCoords = { lat: 40.4168, lon: -3.7038 }

// Claves i18n (no textos): se traducen al usarlas, para reaccionar al idioma.
const ORIGIN_LABEL_KEY: Record<Exclude<Origin['kind'], 'stop'>, string> = {
  me: 'nearby.originMe',
  tap: 'nearby.originTap',
  zone: 'nearby.originZone',
}

// Botones flotantes por encima de la hoja: nav + altura de la hoja + hueco (escritorio: esquina inferior).
const FLOAT_GAP = '12px'
const SHEET_HEIGHT: Record<SheetState, string> = {
  peek: `${PEEK_HEIGHT}px`,
  half: '50dvh',
  full: '88dvh',
}
const floatStyle = computed(() => ({
  '--float-bottom': `calc(var(--nav-h) + ${SHEET_HEIGHT[sheetState.value]} + ${FLOAT_GAP})`,
}))

// Aviso del mapa: móvil, debajo de la barra flotante (safe-top + p-3 + card p-2 + input 48px + 8px);
// escritorio, arriba del mapa (la barra está en el panel izquierdo).
const NOTICE_CLASS =
  'max-lg:top-[calc(5.25rem+max(env(safe-area-inset-top),var(--tg-viewport-safe-area-inset-top,0px)))] lg:top-3'

// SegmentedControl trabaja con strings; el radio es numérico (RADII).
const RADIUS_OPTIONS = RADII.map((r) => ({ value: String(r), label: formatDistance(r) }))
const radiusKey = computed<string>({
  get: () => String(radius.value),
  set: (value) => {
    const next = RADII.find((r) => String(r) === value)
    if (next !== undefined) radius.value = next
  },
})

const geo = useGeo()
const userLocation = computed<GeoCoords | null>(() => geo.position.value)

// Vista del mapa al montar (restaurada si se vuelve desde una parada). Se fija una vez por instancia.
const initialView = nearbyState.view
const INITIAL_CENTER: GeoCoords =
  initialView !== null ? { lat: initialView.lat, lon: initialView.lon } : DEFAULT_CENTER
const INITIAL_ZOOM = initialView?.zoom ?? DEFAULT_ZOOM

const point = toRef(nearbyState, 'point')
const mapCenter = ref<GeoCoords>(INITIAL_CENTER)
const mapRef = ref<InstanceType<typeof StopsMap> | null>(null)
// Parada tocada en el mapa: se muestra en StopPeek sobre la lista.
const peekStop = ref<NearbyStopDto | null>(null)
// Cuerpo de la hoja: su padre es el contenedor con scroll (BottomSheet).
const listEl = ref<HTMLElement | null>(null)

const radius = toRef(nearbyState, 'radius')
const transports = toRef(nearbyState, 'transports')
const selectedId = toRef(nearbyState, 'selectedId')
const sheetState = toRef(nearbyState, 'sheetState')
const filtersOpen = ref(false)
// Las refs de aviso y error guardan claves i18n; la plantilla las traduce con t().
const notice = ref<string | null>(null)
const noticeCanOpenSettings = ref(false)

const query = ref('')
const results = ref<StationRefDto[]>([])
const searchOpen = ref(false)
const searchLoading = ref(false)
const searchError = ref<string | null>(null)
const visibleResults = computed(() => results.value.slice(0, MAX_RESULTS))

function stopId(station: StationRefDto): string {
  return `${station.transport}:${station.stationId}`
}

function distanceM(a: GeoCoords, b: GeoCoords): number {
  const EARTH_RADIUS_M = 6_371_000
  const toRad = (deg: number): number => (deg * Math.PI) / 180
  const dLat = toRad(b.lat - a.lat)
  const dLon = toRad(b.lon - a.lon)
  const h =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(toRad(a.lat)) * Math.cos(toRad(b.lat)) * Math.sin(dLon / 2) ** 2
  return 2 * EARTH_RADIUS_M * Math.asin(Math.min(1, Math.sqrt(h)))
}

function fetchNearby(): Promise<NearbyDto> {
  const current = point.value
  if (current === null) return Promise.reject(new Error('Sin punto de búsqueda.'))
  return api.nearby({
    lat: current.lat,
    lon: current.lon,
    radiusM: radius.value,
    transports: transports.value,
  })
}

const nearby = useAsync(fetchNearby, { immediate: false })

onMounted(() => {
  // Repoblar marcadores y lista del punto restaurado (sin debounce).
  if (point.value !== null) {
    void nearby.run()
    return
  }
  // Sin punto: localiza al abrir. Si ya está pidiendo ubicación, no duplicar.
  if (geo.state.value !== 'asking') void locate()
})

const stops = computed<NearbyStopDto[]>(() => nearby.data.value?.stops ?? [])
const canExpand = computed(() => radius.value < RADII[RADII.length - 1])

// Llegadas de la parada más cercana de cada transporte (BiciMAD: 2). Clave: transport:stationId.
interface StopArrivals {
  rows: ArrivalDto[]
  fetchedAt: string
  bici?: BiciDto
}
const arrivalsByKey = ref<Record<string, StopArrivals>>({})
// Estado de las paradas consultadas: 'loading' mientras pide; 'unavailable' si falla o no trae llegadas (no BiciMAD). Sin clave = ok o no consultada.
const arrivalsStatus = ref<Record<string, 'loading' | 'unavailable'>>({})
let arrivalsSeq = 0

function statusOf(station: StationRefDto): 'loading' | 'unavailable' | undefined {
  return arrivalsStatus.value[stopId(station)]
}

// Como nextArrivals de Home: sin estimación al final, una por line+destination, máx. 2.
function nextArrivals(rows: ArrivalDto[]): ArrivalDto[] {
  const sorted = [...rows].sort((a, b) => {
    if (a.seconds === null) return b.seconds === null ? 0 : 1
    if (b.seconds === null) return -1
    return a.seconds - b.seconds
  })
  const seen = new Set<string>()
  const picked: ArrivalDto[] = []
  for (const arrival of sorted) {
    const key = `${arrival.line}|${arrival.destination}`
    if (seen.has(key)) continue
    seen.add(key)
    picked.push(arrival)
    if (picked.length === ARRIVALS_PER_STOP) break
  }
  return picked
}

async function loadArrivals(list: NearbyStopDto[]): Promise<void> {
  const seq = ++arrivalsSeq
  arrivalsByKey.value = {}
  arrivalsStatus.value = {}
  // Parada más cercana de cada transporte presente (BiciMAD: hasta ARRIVALS_BICI_STOPS).
  const sorted = [...list].sort((a, b) => a.distanceM - b.distanceM)
  const perTransport = new Map<Transport, number>()
  const queue: NearbyStopDto[] = []
  for (const stop of sorted) {
    const transport = stop.ref.transport
    const limit = transport === 'bicimad' ? ARRIVALS_BICI_STOPS : 1
    const count = perTransport.get(transport) ?? 0
    if (count >= limit) continue
    perTransport.set(transport, count + 1)
    queue.push(stop)
  }
  for (const stop of queue) {
    arrivalsStatus.value = { ...arrivalsStatus.value, [stopId(stop.ref)]: 'loading' }
  }
  const worker = async (): Promise<void> => {
    let next = queue.shift()
    while (next !== undefined) {
      const key = stopId(next.ref)
      try {
        let timeoutId: number | undefined
        const timeout = new Promise<never>((_, reject) => {
          timeoutId = window.setTimeout(
            () => reject(new Error('Tiempo agotado.')),
            ARRIVALS_TIMEOUT_MS,
          )
        })
        const res = await Promise.race([
          api.arrivals(next.ref.transport, next.ref.stationId),
          timeout,
        ]).finally(() => window.clearTimeout(timeoutId))
        if (seq !== arrivalsSeq) return
        const rows = nextArrivals(res.arrivals)
        arrivalsByKey.value = {
          ...arrivalsByKey.value,
          [key]: {
            rows,
            fetchedAt: res.fetchedAt,
            bici: res.bici ?? undefined,
          },
        }
        const status = { ...arrivalsStatus.value }
        delete status[key]
        if (rows.length === 0 && next.ref.transport !== 'bicimad') status[key] = 'unavailable'
        arrivalsStatus.value = status
      } catch {
        // Error silencioso: la fila muestra "Sin tiempos ahora".
        if (seq === arrivalsSeq) {
          arrivalsStatus.value = { ...arrivalsStatus.value, [key]: 'unavailable' }
        }
      }
      next = queue.shift()
    }
  }
  const workers = Math.min(ARRIVALS_CONCURRENCY, queue.length)
  await Promise.all(Array.from({ length: workers }, () => worker()))
}

function arrivalsOf(station: StationRefDto): StopArrivals | undefined {
  return arrivalsByKey.value[stopId(station)]
}

// Cada resultado nuevo: carga llegadas y, si la hoja está en peek, la sube a half (una vez).
watch(
  () => nearby.data.value,
  (data) => {
    if (data === null) {
      arrivalsSeq += 1
      arrivalsByKey.value = {}
      arrivalsStatus.value = {}
      return
    }
    if (sheetState.value === 'peek') sheetState.value = 'half'
    void loadArrivals(data.stops)
  },
)

// Leyenda estable: se guarda cuando no hay foco, para que no se reduzca al filtrar.
const legendAll = ref<Transport[]>([])
watch(stops, (list) => {
  if (transports.value.length !== TRANSPORT_ORDER.length || list.length === 0) return
  const present = new Set(list.map((stop) => stop.ref.transport))
  legendAll.value = TRANSPORT_ORDER.filter((t) => present.has(t))
})

// Transportes presentes en los resultados (leyenda).
const legendTransports = computed<Transport[]>(() => {
  if (legendAll.value.length > 0) return legendAll.value
  const present = new Set(stops.value.map((stop) => stop.ref.transport))
  return TRANSPORT_ORDER.filter((t) => present.has(t))
})

// «Buscar en esta zona»: aparece sin punto o cuando el centro se aleja del último punto.
const showZoneButton = computed(() => {
  const current = point.value
  if (current === null) return true
  return distanceM(mapCenter.value, current) > ZONE_THRESHOLD_M
})

function originLabel(origin: Origin): string {
  if (origin.kind === 'stop') return origin.name ?? t('nearby.originStop')
  return t(ORIGIN_LABEL_KEY[origin.kind])
}

const sheetTitle = computed(() => {
  if (geo.state.value === 'asking') return t('nearby.locating')
  const current = point.value
  if (current === null) return t('nearby.exploreMap')
  const label = originLabel(current.origin)
  if (nearby.data.value === null) return t('nearby.nearbyStopsTitle', { label })
  const count = stops.value.length
  if (transports.value.length === 1) {
    return tn('nearby.stopsOfTransportNear', count, {
      transport: TRANSPORT_LABEL[transports.value[0]],
      label,
    })
  }
  return tn('nearby.stopsNear', count, { label })
})

function setPoint(lat: number, lon: number, origin: Origin): void {
  point.value = { lat, lon, origin }
}

function geoMessage(err: unknown): string {
  if (err instanceof GeoError && err.code === 'denied') {
    return 'nearby.geoDenied'
  }
  if (err instanceof GeoError && err.code === 'timeout') {
    return 'nearby.geoTimeout'
  }
  return 'nearby.geoError'
}

async function locate(): Promise<void> {
  notice.value = null
  noticeCanOpenSettings.value = false
  try {
    const coords = await geo.locate()
    setPoint(coords.lat, coords.lon, { kind: 'me' })
    mapRef.value?.flyTo(coords.lat, coords.lon, 15)
  } catch (err) {
    notice.value = geoMessage(err)
    noticeCanOpenSettings.value = err instanceof GeoError && err.code === 'denied'
  }
}

function onTap(pos: GeoCoords): void {
  setPoint(pos.lat, pos.lon, { kind: 'tap' })
}

function onMoveEnd(view: GeoCoords & { zoom: number }): void {
  mapCenter.value = { lat: view.lat, lon: view.lon }
  nearbyState.view = { lat: view.lat, lon: view.lon, zoom: view.zoom }
}

function searchZone(): void {
  const center = mapCenter.value
  setPoint(center.lat, center.lon, { kind: 'zone' })
}

// Búsqueda de nearby: debounce al cambiar punto, radio o filtros.
// useAsync descarta las respuestas viejas (solo la más reciente actualiza el estado).
let nearbyTimer: number | undefined

watch([point, radius, transports], () => {
  if (point.value === null) return
  window.clearTimeout(nearbyTimer)
  nearbyTimer = window.setTimeout(() => {
    void nearby.run()
  }, DEBOUNCE_MS)
})

function expandRadius(): void {
  const index = RADII.indexOf(radius.value)
  const next = RADII[Math.min(index + 1, RADII.length - 1)]
  if (next !== undefined) radius.value = next
}

// Caja de búsqueda: api.search con debounce; descarta respuestas viejas.
let searchTimer: number | undefined
let searchSeq = 0

async function runSearch(q: string): Promise<void> {
  const current = ++searchSeq
  searchLoading.value = true
  searchError.value = null
  try {
    const data = await api.search(q)
    if (current !== searchSeq) return
    results.value = data.results
  } catch {
    if (current !== searchSeq) return
    results.value = []
    searchError.value = 'nearby.searchError'
  } finally {
    if (current === searchSeq) searchLoading.value = false
  }
}

watch(query, (value) => {
  window.clearTimeout(searchTimer)
  const q = value.trim()
  if (q.length < MIN_QUERY_LENGTH) {
    searchSeq += 1
    results.value = []
    searchLoading.value = false
    searchError.value = null
    return
  }
  searchTimer = window.setTimeout(() => {
    void runSearch(q)
  }, SEARCH_DEBOUNCE_MS)
})

// Elegir una parada: la sitúa (api.stop da lat/lon) y la usa como punto de búsqueda.
async function pickStop(station: StationRefDto): Promise<void> {
  searchOpen.value = false
  query.value = ''
  try {
    const detail = await api.stop(station.transport, station.stationId)
    setPoint(detail.lat, detail.lon, { kind: 'stop', name: station.name })
    mapRef.value?.flyTo(detail.lat, detail.lon, 15)
  } catch {
    notice.value = 'nearby.pickStopError'
  }
}

function pickFirst(): void {
  const first = visibleResults.value[0]
  if (first !== undefined) void pickStop(first)
}

// Leyenda como filtro: tocar un transporte deja solo ese; tocar el único activo restaura todos.
function focusTransport(t: Transport): void {
  if (transports.value.length === 1 && transports.value[0] === t) {
    transports.value = [...TRANSPORT_ORDER]
  } else {
    transports.value = [t]
  }
  listEl.value?.parentElement?.scrollTo({ top: 0, behavior: 'auto' })
}

function isFocusedTransport(t: Transport): boolean {
  return transports.value.length === 1 && transports.value.includes(t)
}

// Tocar un marcador: centra el mapa, resalta la parada y abre StopPeek en la hoja.
function onSelectStop(stop: NearbyStopDto): void {
  selectedId.value = stopId(stop.ref)
  peekStop.value = stop
  if (sheetState.value === 'peek') sheetState.value = 'half'
  mapRef.value?.flyTo(stop.lat, stop.lon)
  void nextTick(() =>
    document.getElementById(stopId(stop.ref))?.scrollIntoView({
      block: 'nearest',
      behavior: window.matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
    }),
  )
}

onBeforeUnmount(() => {
  window.clearTimeout(nearbyTimer)
  window.clearTimeout(searchTimer)
  arrivalsSeq += 1
})
</script>

<template>
  <section
    class="relative h-dvh overflow-hidden bg-bg lg:grid lg:grid-cols-[420px_1fr] lg:grid-rows-[minmax(0,1fr)]"
  >
    <h1 class="sr-only">{{ t('nearby.title') }}</h1>

    <!-- Mapa: siempre interactivo; de fondo (móvil) o a la derecha (escritorio) -->
    <div class="absolute inset-0 z-0 lg:relative lg:order-2 lg:h-full">
      <StopsMap
        ref="mapRef"
        :transports="transports"
        :selected-key="selectedId"
        :user-location="userLocation"
        :center="INITIAL_CENTER"
        :zoom="INITIAL_ZOOM"
        :notice-class="NOTICE_CLASS"
        :show-zoom="false"
        :follow-user-on-ready="initialView === null"
        :extra-stops="stops"
        @select="onSelectStop"
        @tap="onTap"
        @moveend="onMoveEnd"
      />

      <button
        v-if="showZoneButton"
        type="button"
        class="max-lg:fixed lg:absolute left-1/2 z-[1100] flex min-h-11 -translate-x-1/2 items-center gap-2 whitespace-nowrap rounded-full bg-surface px-4 text-sm font-semibold text-text shadow-float bottom-[var(--float-bottom)] transition duration-200 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand motion-reduce:transition-none lg:bottom-6"
        :style="floatStyle"
        @click="searchZone"
      >
        <Search :size="18" aria-hidden="true" />
        {{ t('nearby.searchZone') }}
      </button>

      <button
        type="button"
        class="max-lg:fixed lg:absolute right-3 z-[1100] flex size-11 items-center justify-center rounded-full bg-surface text-text shadow-float bottom-[var(--float-bottom)] transition duration-200 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand disabled:opacity-60 motion-reduce:transition-none lg:bottom-6"
        :style="floatStyle"
        :aria-label="t('nearby.useLocation')"
        :title="t('nearby.useLocation')"
        :disabled="geo.state.value === 'asking'"
        :aria-busy="geo.state.value === 'asking'"
        @click="locate"
      >
        <LocateFixed :size="20" aria-hidden="true" />
      </button>
    </div>

    <!-- Controles (móvil: barra flotante superior; escritorio: panel izquierdo) y hoja de paradas -->
    <aside
      class="max-lg:contents lg:order-1 lg:flex lg:min-h-0 lg:flex-col lg:border-r lg:border-separator lg:bg-bg"
    >
      <div
        class="pointer-events-none absolute inset-x-0 top-0 z-30 p-3 safe-top lg:pointer-events-auto lg:relative lg:shrink-0 lg:p-4"
      >
        <div
          class="pointer-events-auto relative flex flex-col gap-2 rounded-[20px] bg-surface p-2 shadow-float"
        >
          <div class="flex items-center gap-2">
            <label class="relative flex min-h-12 min-w-0 flex-1 items-center">
              <span class="sr-only">{{ t('nearby.searchLabel') }}</span>
              <Search
                :size="18"
                class="pointer-events-none absolute left-3 text-hint"
                aria-hidden="true"
              />
              <input
                v-model="query"
                type="search"
                enterkeyhint="search"
                autocomplete="off"
                :placeholder="t('nearby.searchPlaceholder')"
                class="min-h-11 w-full rounded-full bg-surface-2 py-2 pr-4 pl-10 text-base text-text placeholder:text-hint outline-none focus-visible:ring-2 focus-visible:ring-brand"
                @focus="searchOpen = true"
                @blur="searchOpen = false"
                @keydown.enter.prevent="pickFirst"
                @keydown.escape="query = ''"
              />
            </label>
            <button
              type="button"
              class="flex h-11 shrink-0 items-center gap-1.5 rounded-full bg-surface-2 px-3 text-sm font-medium tabular-nums text-text outline-none focus-visible:ring-2 focus-visible:ring-brand lg:hidden"
              :aria-label="t('nearby.radiusButtonAria', { distance: formatDistance(radius) })"
              aria-controls="nearby-filters"
              :aria-expanded="filtersOpen"
              @click="filtersOpen = !filtersOpen"
            >
              <SlidersHorizontal :size="18" aria-hidden="true" />
              {{ formatDistance(radius) }}
            </button>
          </div>

          <!-- Resultados de búsqueda (máx. 6) -->
          <div
            v-if="searchOpen && query.trim().length >= MIN_QUERY_LENGTH"
            class="absolute inset-x-2 top-full z-40 mt-1 flex max-h-80 flex-col overflow-y-auto rounded-[20px] bg-surface shadow-float"
          >
            <ul
              v-if="visibleResults.length > 0"
              class="flex flex-col divide-y divide-separator"
              :aria-label="t('nearby.resultsAria')"
            >
              <li v-for="station in visibleResults" :key="stopId(station)">
                <button
                  type="button"
                  class="flex min-h-12 w-full items-center gap-3 px-3 py-2 text-left text-text outline-none hover:bg-surface-2 focus-visible:ring-2 focus-visible:ring-brand"
                  @mousedown.prevent
                  @click="pickStop(station)"
                >
                  <component
                    :is="TRANSPORT_ICON[station.transport]"
                    class="size-5 shrink-0"
                    :style="{ color: `var(--t-${station.transport})` }"
                    aria-hidden="true"
                  />
                  <span class="flex min-w-0 flex-col">
                    <UiMarquee as="span" class="font-semibold">{{ station.name }}</UiMarquee>
                    <span class="text-xs text-hint">{{ TRANSPORT_LABEL[station.transport] }}</span>
                  </span>
                </button>
              </li>
            </ul>
            <p v-else-if="searchLoading" class="px-3 py-2 text-sm text-hint" role="status">
              {{ t('nearby.searching') }}
            </p>
            <p v-else-if="searchError" class="px-3 py-2 text-sm text-danger" role="alert">
              {{ t(searchError) }}
            </p>
            <p v-else class="px-3 py-2 text-sm text-hint" role="status">
              {{ t('nearby.noResults') }}
            </p>
          </div>

          <div
            v-if="notice"
            role="alert"
            class="flex items-start gap-2 rounded-[14px] bg-surface-2 px-3 py-2 text-sm text-text"
          >
            <span class="min-w-0 flex-1">{{ t(notice) }}</span>
            <button
              v-if="noticeCanOpenSettings"
              type="button"
              class="flex min-h-11 shrink-0 items-center rounded-full px-2 font-bold text-brand outline-none focus-visible:ring-2 focus-visible:ring-brand"
              @click="openLocationSettings()"
            >
              {{ t('nearby.settings') }}
            </button>
            <button
              type="button"
              class="-my-2 -mr-2 flex size-11 shrink-0 items-center justify-center rounded-full text-hint outline-none focus-visible:ring-2 focus-visible:ring-brand"
              :aria-label="t('nearby.closeNoticeAria')"
              @click="notice = null"
            >
              <X :size="18" aria-hidden="true" />
            </button>
          </div>

          <!-- Filtros: plegables en móvil, siempre visibles en escritorio -->
          <div
            id="nearby-filters"
            :class="[filtersOpen ? 'flex' : 'hidden', 'flex-col gap-2 lg:flex']"
          >
            <SegmentedControl
              v-model="radiusKey"
              :options="RADIUS_OPTIONS"
              :aria-label="t('nearby.radiusAria')"
              class="w-full"
            />
          </div>
        </div>
      </div>

      <BottomSheet
        v-model="sheetState"
        :peek-height="PEEK_HEIGHT"
        class="lg:min-h-0 lg:flex-1"
      >
        <template #header>
          <div class="flex items-center justify-between gap-3 px-4 pb-2 pt-1">
            <p class="text-xl font-semibold text-text">{{ sheetTitle }}</p>
            <span
              v-if="nearby.loading.value && nearby.data.value"
              class="text-xs font-medium text-hint"
              role="status"
            >
              {{ t('nearby.updating') }}
            </span>
          </div>
          <div
            v-if="stops.length > 0"
            class="flex gap-3 overflow-x-auto px-4 pb-2"
            :aria-label="t('nearby.legendAria')"
          >
            <button
              v-for="tr in legendTransports"
              :key="tr"
              type="button"
              :aria-pressed="isFocusedTransport(tr)"
              :aria-label="
                isFocusedTransport(tr)
                  ? t('nearby.removeFilterAria', { transport: TRANSPORT_LABEL[tr] })
                  : undefined
              "
              :class="[
                'flex min-h-11 shrink-0 items-center gap-1.5 rounded-full px-3 text-sm font-semibold outline-none focus-visible:ring-2 focus-visible:ring-brand',
                isFocusedTransport(tr) ? 'bg-brand-pastel text-on-brand-pastel' : 'bg-surface-2 text-text',
                transports.length === 1 && !isFocusedTransport(tr) ? 'opacity-50' : '',
              ]"
              @click="focusTransport(tr)"
            >
              <span
                class="size-2.5 rounded-sm"
                :style="{ backgroundColor: TRANSPORT_COLOR[tr] }"
                aria-hidden="true"
              />
              {{ TRANSPORT_LABEL[tr] }}
              <X v-if="isFocusedTransport(tr)" :size="14" aria-hidden="true" />
            </button>
          </div>
        </template>

        <div
          ref="listEl"
          class="flex flex-col gap-4 pb-4 max-lg:pb-[calc(var(--nav-h)+1rem)]"
        >
          <StopPeek v-if="peekStop" :key="stopId(peekStop.ref)" :stop="peekStop" />

          <div v-if="point === null" class="flex flex-col gap-3 px-1">
            <p v-if="noticeCanOpenSettings" class="text-center text-sm text-hint">
              {{ t('nearby.tapMapHint') }}
            </p>
            <UiButton
              block
              size="lg"
              :variant="noticeCanOpenSettings ? 'secondary' : 'primary'"
              :disabled="geo.state.value === 'asking'"
              :aria-busy="geo.state.value === 'asking' ? 'true' : undefined"
              @click="locate"
            >
              <template #icon>
                <LocateFixed :size="20" />
              </template>
              {{ geo.state.value === 'asking' ? t('nearby.locatingButton') : t('nearby.useLocation') }}
            </UiButton>
            <p v-if="!noticeCanOpenSettings" class="text-center text-sm text-hint">
              {{
                geo.state.value === 'asking'
                  ? t('nearby.locatingSlowHint')
                  : t('nearby.tapMapOr')
              }}
            </p>
          </div>

          <StateViews
            v-else-if="nearby.error.value"
            :kind="nearby.notStarted.value ? 'not-started' : 'error'"
            @retry="nearby.run"
          />

          <SkeletonList v-else-if="!nearby.data.value" :rows="3" />

          <template v-else>
            <template v-if="stops.length === 0">
              <StateViews kind="empty" :message="t('nearby.noStops')" />
              <UiButton v-if="canExpand" variant="secondary" block @click="expandRadius">
                {{ t('nearby.expandRadius') }}
              </UiButton>
            </template>

            <ListGroup v-else>
              <li v-for="stop in stops" :key="stopId(stop.ref)">
                <StopListItem
                  flat
                  :id="stopId(stop.ref)"
                  :item="stop.ref"
                  :lines="stop.lines"
                  :distance-m="stop.distanceM"
                  :arrivals="arrivalsOf(stop.ref)?.rows"
                  :fetched-at="arrivalsOf(stop.ref)?.fetchedAt"
                  :bici="arrivalsOf(stop.ref)?.bici"
                  :arrivals-status="statusOf(stop.ref)"
                  :class="[
                    'transition duration-200 ease-out',
                    selectedId === stopId(stop.ref) ? 'bg-brand-soft' : '',
                  ]"
                  @click="selectedId = stopId(stop.ref)"
                />
              </li>
            </ListGroup>
          </template>

          <p class="text-xs text-hint">
            {{ t('nearby.privacyNote') }}
          </p>
          <p class="text-xs text-hint">
            {{ t('nearby.mapCredit') }}
            <a
              href="https://www.openstreetmap.org/copyright"
              target="_blank"
              rel="noopener"
              class="underline"
              >OpenStreetMap</a
            >
          </p>
        </div>
      </BottomSheet>
    </aside>
  </section>
</template>
