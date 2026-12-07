<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { History, Star, Trash2 } from '@lucide/vue'
import { api } from '@/api/client'
import type { ArrivalDto, RouteMatchDto, StationRefDto, Transport } from '@/api/types'
import { useAsync } from '@/composables/useAsync'
import { useFavorites } from '@/composables/useFavorites'
import { useToast } from '@/composables/useToast'
import LineBadge from '@/components/LineBadge.vue'
import SearchBox from '@/components/SearchBox.vue'
import SkeletonList from '@/components/SkeletonList.vue'
import StateViews from '@/components/StateViews.vue'
import CountdownTime from '@/components/ui/CountdownTime.vue'
import ListGroup from '@/components/ui/ListGroup.vue'
import ListRow from '@/components/ui/ListRow.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiChip from '@/components/ui/UiChip.vue'
import UiMarquee from '@/components/ui/UiMarquee.vue'
import {
  STOP_NOUN,
  TRANSPORT_ICON,
  TRANSPORT_LABEL,
  TRANSPORT_ORDER,
  hasLines,
  isTransport,
  stopPath,
} from '@/lib/transports'

const CODE_PATTERN = /^[A-Za-z0-9]{1,5}$/
const DIGIT_PATTERN = /^\d$/
const LINE_PREFIX_PATTERN = /^l[ií]nea\s+/i
const RAIL_TRANSPORTS: readonly Transport[] = ['metro', 'cercanias']

const RECENT_KEY = 'crtm-recent-searches'
const RECENT_MAX = 6
const RECENT_DELAY_MS = 1200
const GROUP_PREVIEW = 5

const EXAMPLES_ALL = ['Sol', 'Atocha', 'Casal', '27', '5'] as const

const EXAMPLES: Record<Transport, readonly string[]> = {
  metro: ['Sol', 'Atocha', 'Nuevos Ministerios'],
  cercanias: ['Atocha', 'Chamartín', 'Sol'],
  emt: ['Sol', 'Casal', '27', '5'],
  interurbanos: ['Alcobendas', 'Moncloa', 'Pozuelo'],
  bicimad: ['Sol', 'Retiro', 'Atocha'],
}

const chipsRow = ref<HTMLElement | null>(null)
const chipsAtEnd = ref(true)

function updateChipsAtEnd(): void {
  const el = chipsRow.value
  if (!el) return
  chipsAtEnd.value = el.scrollLeft + el.clientWidth >= el.scrollWidth - 4
}


const route = useRoute()
const router = useRouter()
const favorites = useFavorites()
const toast = useToast()

function queryString(value: unknown): string {
  return typeof value === 'string' ? value : ''
}

// Estado inicial desde la URL; después la URL sigue al estado (one-way, sin bucles).
const query = ref(queryString(route.query.q))
const initialT = queryString(route.query.t)
const transport = ref<Transport | null>(isTransport(initialT) ? initialT : null)

const term = computed(() => query.value.trim())
const eligible = computed(
  () => term.value.length >= 2 || (term.value.length === 1 && DIGIT_PATTERN.test(term.value)),
)
// "Línea 5" se trata como "5" para búsquedas de línea.
const lineTerm = computed(() => {
  const stripped = term.value.replace(LINE_PREFIX_PATTERN, '')
  return stripped.length > 0 ? stripped : term.value
})
const isRouteCode = computed(() => eligible.value && CODE_PATTERN.test(lineTerm.value))

const search = useAsync(
  () => api.search(lineTerm.value, transport.value ?? undefined),
  { immediate: false },
)
const routes = useAsync(() => api.routeSearch(lineTerm.value), { immediate: false })

// Líneas del transporte filtrado, mostradas en el estado sin consulta.
interface LinesState {
  transport: Transport
  codes: string[]
}

async function loadFilterLines(): Promise<LinesState | null> {
  const t = transport.value
  if (t === null || !hasLines(t)) return null
  const data = await api.lines(t)
  // Si el filtro cambió mientras esperábamos, este resultado ya no aplica.
  if (transport.value !== t) return null
  return { transport: t, codes: data.lines }
}

const filterLines = useAsync(loadFilterLines, { immediate: false })

const filterLineCodes = computed<string[] | null>(() => {
  const d = filterLines.data.value
  return d !== null && d.transport === transport.value ? d.codes : null
})

const linesHeader = computed<string | null>(() => {
  const t = transport.value
  return term.value.length === 0 && t !== null && hasLines(t)
    ? `Líneas de ${TRANSPORT_LABEL[t]}`
    : null
})

watch(
  transport,
  () => {
    if (transport.value !== null && hasLines(transport.value)) void filterLines.run()
  },
  { immediate: true },
)

const results = computed<StationRefDto[]>(() => search.data.value?.results ?? [])
const routeList = computed<RouteMatchDto[]>(() =>
  isRouteCode.value ? (routes.data.value?.routes ?? []) : [],
)
const visibleRoutes = computed<RouteMatchDto[]>(() =>
  routeList.value.filter((r) => transport.value === null || r.transport === transport.value),
)

// Códigos de Metro y Cercanías, cargados la primera vez que el término parece una línea.
const railCodes = ref<Partial<Record<Transport, string[]>>>({})

async function ensureRailLines(): Promise<void> {
  const targets = RAIL_TRANSPORTS.filter(
    (t) => (transport.value === null || transport.value === t) && railCodes.value[t] === undefined,
  )
  await Promise.all(
    targets.map(async (t) => {
      try {
        const data = await api.lines(t)
        railCodes.value = { ...railCodes.value, [t]: data.lines }
      } catch {
        // Sin códigos de este transporte: no se muestran coincidencias de Metro/Cercanías.
      }
    }),
  )
}

const railLineMatches = computed<{ transport: Transport; code: string }[]>(() => {
  if (!isRouteCode.value) return []
  const needle = lineTerm.value.toLowerCase()
  const matches: { transport: Transport; code: string }[] = []
  for (const t of RAIL_TRANSPORTS) {
    if (transport.value !== null && transport.value !== t) continue
    const code = (railCodes.value[t] ?? []).find((c) => c.toLowerCase() === needle)
    if (code !== undefined) matches.push({ transport: t, code })
  }
  return matches
})

watch(
  [term, transport],
  () => {
    if (eligible.value) void search.run()
    if (isRouteCode.value) {
      void routes.run()
      void ensureRailLines()
    }
  },
  { immediate: true },
)

watch([query, transport], () => {
  void router.replace({
    query: {
      ...route.query,
      q: query.value.length > 0 ? query.value : undefined,
      t: transport.value ?? undefined,
    },
  })
})

// Búsquedas recientes: solo texto de consulta, guardado tras una pausa para no registrar prefijos.
const recent = ref<string[]>(loadRecent())
let recentTimer: ReturnType<typeof setTimeout> | undefined

function loadRecent(): string[] {
  try {
    const raw = localStorage.getItem(RECENT_KEY)
    const parsed: unknown = raw === null ? [] : JSON.parse(raw)
    if (!Array.isArray(parsed)) return []
    return parsed.filter((v): v is string => typeof v === 'string').slice(0, RECENT_MAX)
  } catch {
    return []
  }
}

function saveRecent(list: string[]): void {
  try {
    localStorage.setItem(RECENT_KEY, JSON.stringify(list))
  } catch {
    // Almacenamiento no disponible: la búsqueda sigue funcionando sin historial.
  }
}

function pushRecent(value: string): void {
  const next = [value, ...recent.value.filter((v) => v !== value)].slice(0, RECENT_MAX)
  recent.value = next
  saveRecent(next)
}

function clearRecent(): void {
  recent.value = []
  try {
    localStorage.removeItem(RECENT_KEY)
  } catch {
    // Sin almacenamiento no hay nada que borrar.
  }
}

function clearRecentTimer(): void {
  if (recentTimer !== undefined) {
    clearTimeout(recentTimer)
    recentTimer = undefined
  }
}

watch(term, (value) => {
  clearRecentTimer()
  if (!eligible.value) return
  recentTimer = setTimeout(() => {
    recentTimer = undefined
    pushRecent(value)
  }, RECENT_DELAY_MS)
})

function fillQuery(value: string): void {
  query.value = value
}

// Los ejemplos numéricos son líneas: se muestran con etiqueta, pero rellenan solo el número.
function exampleLabel(value: string): string {
  return /^\d+$/.test(value) ? `Línea ${value}` : value
}

// Los ejemplos que ya aparecen en recientes se omiten para no repetirlos.
const examples = computed<readonly string[]>(() => {
  const base = transport.value === null ? EXAMPLES_ALL : EXAMPLES[transport.value]
  const seen = new Set(recent.value.map((v) => v.toLowerCase()))
  return base.filter((v) => !seen.has(v.toLowerCase()))
})

const emptyMessage = computed(
  () =>
    `Sin resultados para «${term.value}»${transport.value !== null ? ` en ${TRANSPORT_LABEL[transport.value]}` : ''}.`,
)

function favoriteAlias(stop: StationRefDto): string | undefined {
  return favorites.find(stop.transport, stop.stationId)?.alias || undefined
}

function routePath(r: RouteMatchDto): string {
  return `/ruta/${r.transport}/${encodeURIComponent(r.routeId)}`
}

function capitalize(value: string): string {
  return value.charAt(0).toUpperCase() + value.slice(1)
}

// Con alias distinto, el subtítulo sigue mostrando el nombre real de la parada.
function stopSubtitle(stop: StationRefDto): string {
  const alias = favoriteAlias(stop)
  if (alias !== undefined && alias !== stop.name) return stop.name
  const noun = capitalize(STOP_NOUN[stop.transport])
  const label = TRANSPORT_LABEL[stop.transport]
  return hasLines(stop.transport)
    ? `${noun} · ${label}`
    : `${noun} ${stop.stationId} · ${label}`
}

function isStopFavorite(stop: StationRefDto): boolean {
  return favorites.isFavorite(stop.transport, stop.stationId)
}

async function undoRemove(stop: StationRefDto, alias: string): Promise<void> {
  try {
    await favorites.rename(stop, alias)
  } catch {
    toast.show({ message: 'No se pudo deshacer' })
  }
}

async function toggleFavorite(stop: StationRefDto): Promise<void> {
  const was = isStopFavorite(stop)
  // Alias previo, por si hay que deshacer el borrado.
  const alias = favorites.find(stop.transport, stop.stationId)?.alias ?? stop.name
  // toggle ya lanza haptic y devuelve el estado final (si falla, el anterior).
  const now = await favorites.toggle(stop)
  if (now === was) return
  if (now) {
    toast.show({ message: 'Guardado en favoritos' })
  } else {
    toast.show({
      message: 'Quitado de favoritos',
      actionLabel: 'Deshacer',
      onAction: () => void undoRemove(stop, alias),
    })
  }
}

// Agrupación por transporte cuando no hay filtro; límite de filas por grupo.
interface ResultGroup {
  transport: Transport
  items: StationRefDto[]
  visible: StationRefDto[]
  hidden: number
  grouped: boolean
}

const expanded = ref<Set<Transport>>(new Set())

watch([term, transport], () => {
  expanded.value = new Set()
})

const resultGroups = computed<ResultGroup[]>(() => {
  const list = results.value
  const filter = transport.value
  if (filter !== null) {
    return [{ transport: filter, items: list, visible: list, hidden: 0, grouped: false }]
  }
  return TRANSPORT_ORDER.map((t) => {
    const items = list.filter((s) => s.transport === t)
    const limited = !expanded.value.has(t) && items.length > GROUP_PREVIEW
    const visible = limited ? items.slice(0, GROUP_PREVIEW) : items
    return {
      transport: t,
      items,
      visible,
      hidden: items.length - visible.length,
      grouped: true,
    }
  }).filter((g) => g.items.length > 0)
})

function expandGroup(t: Transport): void {
  expanded.value = new Set([...expanded.value, t])
}

// Próxima llegada solo del primer resultado visible (una petición por cambio de parada).
interface FirstArrival {
  key: string
  line: string
  destination: string
  seconds: number | null
  fetchedAt: string
}

function stopKey(stop: StationRefDto): string {
  return `${stop.transport}:${stop.stationId}`
}

const firstStop = computed<StationRefDto | null>(() => resultGroups.value[0]?.visible[0] ?? null)
const firstStopKey = computed<string | null>(() => {
  const s = firstStop.value
  return s === null ? null : stopKey(s)
})
const firstArrival = ref<FirstArrival | null>(null)
let firstArrivalSeq = 0

// Mismo orden que HomeView.nextArrivals: por segundos, null al final.
function soonest(arrivals: ArrivalDto[]): ArrivalDto | undefined {
  let best: ArrivalDto | undefined
  for (const arrival of arrivals) {
    if (best === undefined || (arrival.seconds ?? Number.MAX_SAFE_INTEGER) < (best.seconds ?? Number.MAX_SAFE_INTEGER)) {
      best = arrival
    }
  }
  return best
}

watch(firstStopKey, async (key) => {
  const seq = ++firstArrivalSeq
  firstArrival.value = null
  const stop = firstStop.value
  if (key === null || stop === null) return
  try {
    const res = await api.arrivals(stop.transport, stop.stationId)
    if (seq !== firstArrivalSeq) return
    // BiciMAD puede no traer llegadas: no se muestra línea.
    if (!Array.isArray(res.arrivals)) return
    const next = soonest(res.arrivals)
    if (next === undefined) return
    firstArrival.value = {
      key,
      line: next.line,
      destination: next.destination,
      seconds: next.seconds,
      fetchedAt: res.fetchedAt,
    }
  } catch {
    // Errores en silencio: la fila sigue sin línea de llegada.
  }
})

onMounted(() => {
  void favorites.load()
  updateChipsAtEnd()
})

onBeforeUnmount(clearRecentTimer)
</script>

<template>
  <section class="flex flex-col gap-4 pb-6 md:gap-6">
    <PageHeader title="Buscar" />

    <div class="sticky top-0 z-10 flex flex-col gap-3 bg-bg px-4 pt-2 pb-3 md:px-6">
      <SearchBox v-model="query" placeholder="Parada o línea" autofocus />

      <div
        ref="chipsRow"
        :class="[
          '-mr-4 flex min-w-0 snap-x gap-2 overflow-x-auto pr-4 pb-1 md:-mr-6 md:pr-6 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden',
          !chipsAtEnd && '[mask-image:linear-gradient(to_right,black_calc(100%-20px),transparent)] [-webkit-mask-image:linear-gradient(to_right,black_calc(100%-20px),transparent)]',
        ]"
        role="group"
        aria-label="Filtrar por transporte"
        @scroll="updateChipsAtEnd"
      >
        <UiChip class="snap-start" :selected="transport === null" :aria-pressed="transport === null" @click="transport = null">
          Todos
        </UiChip>
        <UiChip
          v-for="t in TRANSPORT_ORDER"
          :key="t"
          class="snap-start"
          :selected="transport === t"
          :aria-pressed="transport === t"
          @click="transport = t"
        >
          <template #icon>
            <component :is="TRANSPORT_ICON[t]" :size="16" aria-hidden="true" />
          </template>
          {{ TRANSPORT_LABEL[t] }}
        </UiChip>
      </div>
    </div>

    <div class="flex flex-col gap-6 px-4 md:px-6">
      <!-- Estado sin consulta: ejemplos y búsquedas recientes -->
      <template v-if="term.length === 0">
        <section v-if="linesHeader !== null" aria-label="Líneas del filtro" class="flex flex-col gap-2">
          <SkeletonList v-if="filterLines.loading.value && filterLineCodes === null" :rows="2" />
          <StateViews
            v-else-if="filterLines.error.value && filterLineCodes === null"
            :kind="filterLines.notStarted.value ? 'not-started' : 'error'"
            @retry="filterLines.run"
          />
          <ListGroup v-else-if="filterLineCodes !== null && filterLineCodes.length > 0" :header="linesHeader">
            <ListRow
              v-for="code in filterLineCodes"
              :key="code"
              :title="`Línea ${code}`"
              :to="`/linea/${transport}/${encodeURIComponent(code)}`"
              chevron
            >
              <template #leading>
                <LineBadge v-if="transport !== null" :transport="transport" :line="code" size="md" />
              </template>
            </ListRow>
          </ListGroup>
        </section>

        <section v-if="examples.length > 0" aria-labelledby="search-examples-title" class="flex flex-col gap-2">
          <h2 id="search-examples-title" class="px-1 text-footnote text-hint">Prueba con…</h2>
          <ul class="flex flex-wrap gap-2">
            <li v-for="example in examples" :key="example">
              <UiChip as="button" @click="fillQuery(example)">
                {{ exampleLabel(example) }}
              </UiChip>
            </li>
          </ul>
        </section>

        <section
          v-if="recent.length > 0"
          aria-labelledby="search-recent-title"
          class="flex flex-col gap-2"
        >
          <div class="flex items-center justify-between gap-2 px-1">
            <h2 id="search-recent-title" class="text-footnote text-hint">Búsquedas recientes</h2>
            <button
              type="button"
              aria-label="Borrar búsquedas recientes"
              class="inline-flex min-h-11 items-center gap-1 rounded-control px-3 text-footnote font-medium text-brand transition-opacity duration-150 ease-out active:opacity-80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
              @click="clearRecent"
            >
              <Trash2 class="size-4" aria-hidden="true" />
              <span>Borrar</span>
            </button>
          </div>
          <ListGroup>
            <ListRow v-for="item in recent" :key="item" :title="item" @click="fillQuery(item)">
              <template #leading>
                <History :size="20" class="shrink-0 text-hint" aria-hidden="true" />
              </template>
            </ListRow>
          </ListGroup>
        </section>
      </template>

      <p v-else-if="!eligible" class="px-1 py-6 text-center text-sm text-hint">
        Escribe el nombre de una parada o el número de una línea.
      </p>

      <template v-else>
        <section
          v-if="isRouteCode && (routes.loading.value || routes.error.value || visibleRoutes.length > 0 || railLineMatches.length > 0)"
          aria-labelledby="search-routes-title"
          class="flex flex-col gap-2"
        >
          <h2 id="search-routes-title" class="px-1 text-footnote text-hint">Líneas</h2>

          <SkeletonList v-if="routes.loading.value" :rows="1" />
          <StateViews
            v-else-if="routes.error.value"
            :kind="routes.notStarted.value ? 'not-started' : 'error'"
            @retry="routes.run"
          />
          <ListGroup v-if="visibleRoutes.length > 0 || railLineMatches.length > 0">
            <ListRow
              v-for="line in railLineMatches"
              :key="`${line.transport}-${line.code}`"
              :title="`Línea ${line.code}`"
              :subtitle="TRANSPORT_LABEL[line.transport]"
              chevron
              :to="`/linea/${line.transport}/${encodeURIComponent(line.code)}`"
            >
              <template #leading>
                <LineBadge :transport="line.transport" :line="line.code" size="md" />
              </template>
            </ListRow>
            <ListRow
              v-for="r in visibleRoutes"
              :key="`${r.transport}-${r.routeId}`"
              :title="r.name"
              :subtitle="TRANSPORT_LABEL[r.transport]"
              chevron
              :to="routePath(r)"
            >
              <template #leading>
                <LineBadge :transport="r.transport" :line="r.code" size="md" />
              </template>
            </ListRow>
          </ListGroup>
        </section>

        <SkeletonList v-if="search.loading.value" />
        <StateViews
          v-else-if="search.error.value"
          :kind="search.notStarted.value ? 'not-started' : 'error'"
          @retry="search.run"
        />
        <p v-else-if="isRouteCode && visibleRoutes.length > 0 && results.length === 0" class="px-1 text-sm text-hint">
          Sin paradas con ese nombre. Abre una línea para ver sus paradas.
        </p>
        <div
          v-else-if="results.length === 0 && visibleRoutes.length === 0 && railLineMatches.length === 0"
          class="flex flex-col gap-3"
        >
          <StateViews kind="empty" :message="emptyMessage" />
          <UiButton v-if="transport !== null" variant="secondary" block @click="transport = null">
            Buscar en todos los transportes
          </UiButton>
          <p v-else class="text-sm text-hint text-center">
            Prueba con otro nombre o abre Metro › Líneas.
          </p>
        </div>
        <template v-else-if="results.length > 0">
          <div v-for="group in resultGroups" :key="group.transport" class="flex flex-col gap-2">
            <ListGroup :header="group.grouped ? TRANSPORT_LABEL[group.transport] : undefined">
              <li
                v-for="stop in group.visible"
                :key="`${stop.transport}-${stop.stationId}`"
                class="list-row relative flex items-start"
              >
                <div class="flex min-w-0 flex-1 flex-col">
                  <ListRow
                    as="div"
                    :title="favoriteAlias(stop) ?? stop.name"
                    :subtitle="stopSubtitle(stop)"
                    :to="stopPath(stop.transport, stop.stationId)"
                  >
                    <template #leading>
                      <span class="flex size-8 shrink-0 items-center justify-center rounded-[8px] bg-brand-soft text-brand">
                        <component :is="TRANSPORT_ICON[stop.transport]" :size="18" aria-hidden="true" />
                      </span>
                    </template>
                  </ListRow>
                  <div
                    v-if="firstArrival !== null && firstArrival.key === stopKey(stop)"
                    class="flex min-w-0 items-center gap-2 pr-2 pb-3 pl-[60px] text-sm text-text"
                  >
                    <LineBadge :transport="stop.transport" :line="firstArrival.line" size="sm" />
                    <UiMarquee as="span" class="min-w-0 flex-1">{{ firstArrival.destination }}</UiMarquee>
                    <CountdownTime
                      :seconds="firstArrival.seconds"
                      :fetched-at="firstArrival.fetchedAt"
                      size="sm"
                    />
                  </div>
                </div>
                <button
                  type="button"
                  :aria-pressed="isStopFavorite(stop)"
                  :aria-label="isStopFavorite(stop) ? 'Quitar de favoritos' : 'Guardar en favoritos'"
                  :class="[
                    'mt-1.5 mr-1 flex size-11 shrink-0 items-center justify-center rounded-control transition-colors duration-150 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel',
                    isStopFavorite(stop) ? 'text-brand' : 'text-hint',
                  ]"
                  @click="toggleFavorite(stop)"
                >
                  <Star :size="20" :class="isStopFavorite(stop) ? 'fill-current' : undefined" aria-hidden="true" />
                </button>
              </li>
            </ListGroup>
            <button
              v-if="group.hidden > 0"
              type="button"
              class="min-h-11 w-full rounded-control text-footnote font-medium text-brand transition-opacity duration-150 ease-out active:opacity-80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
              @click="expandGroup(group.transport)"
            >
              Ver {{ group.hidden }} más en {{ TRANSPORT_LABEL[group.transport] }}
            </button>
          </div>
        </template>
      </template>
    </div>
  </section>
</template>
