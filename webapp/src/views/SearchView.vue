<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { History, Star, Trash2 } from '@lucide/vue'
import { api } from '@/api/client'
import type { RouteMatchDto, StationRefDto, Transport } from '@/api/types'
import { useAsync } from '@/composables/useAsync'
import { useFavorites } from '@/composables/useFavorites'
import LineBadge from '@/components/LineBadge.vue'
import SearchBox from '@/components/SearchBox.vue'
import SkeletonList from '@/components/SkeletonList.vue'
import StateViews from '@/components/StateViews.vue'
import ListGroup from '@/components/ui/ListGroup.vue'
import ListRow from '@/components/ui/ListRow.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import UiChip from '@/components/ui/UiChip.vue'
import {
  STOP_NOUN,
  TRANSPORT_ICON,
  TRANSPORT_LABEL,
  TRANSPORT_ORDER,
  isTransport,
  stopPath,
} from '@/lib/transports'

const CODE_PATTERN = /^[A-Za-z0-9]{1,5}$/
const DIGIT_PATTERN = /^\d$/

const RECENT_KEY = 'crtm-recent-searches'
const RECENT_MAX = 6
const RECENT_DELAY_MS = 1200

const EXAMPLES = ['Sol', 'Atocha', 'Casal', '27', '5'] as const


const route = useRoute()
const router = useRouter()
const favorites = useFavorites()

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
const isRouteCode = computed(() => eligible.value && CODE_PATTERN.test(term.value))

const search = useAsync(
  () => api.search(term.value, transport.value ?? undefined),
  { immediate: false },
)
const routes = useAsync(() => api.routeSearch(term.value), { immediate: false })

const results = computed<StationRefDto[]>(() => search.data.value?.results ?? [])
const routeList = computed<RouteMatchDto[]>(() =>
  isRouteCode.value ? (routes.data.value?.routes ?? []) : [],
)

watch(
  [term, transport],
  () => {
    if (eligible.value) void search.run()
    if (isRouteCode.value) void routes.run()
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

function favoriteAlias(stop: StationRefDto): string | undefined {
  return favorites.find(stop.transport, stop.stationId)?.alias || undefined
}

function routePath(r: RouteMatchDto): string {
  return `/ruta/${r.transport}/${encodeURIComponent(r.routeId)}`
}

onMounted(() => {
  void favorites.load()
})

onBeforeUnmount(clearRecentTimer)
</script>

<template>
  <section class="flex flex-col gap-4 pb-6 md:gap-6">
    <PageHeader title="Buscar" />

    <div class="sticky top-0 z-10 flex flex-col gap-3 bg-bg px-4 pt-2 pb-3 md:px-6">
      <SearchBox v-model="query" placeholder="Parada o línea" autofocus />

      <div class="-mr-4 flex min-w-0 snap-x gap-2 overflow-x-auto pr-4 pb-1 md:-mr-6 md:pr-6 [scrollbar-width:none] [&::-webkit-scrollbar]:hidden" role="group" aria-label="Filtrar por transporte">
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
        <section aria-labelledby="search-examples-title" class="flex flex-col gap-2">
          <h2 id="search-examples-title" class="px-1 text-footnote text-hint">Prueba con…</h2>
          <ul class="flex flex-wrap gap-2">
            <li v-for="example in EXAMPLES" :key="example">
              <UiChip as="button" @click="fillQuery(example)">
                {{ example }}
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
        <section v-if="isRouteCode" aria-labelledby="search-routes-title" class="flex flex-col gap-2">
          <h2 id="search-routes-title" class="px-1 text-footnote text-hint">Líneas de bus</h2>

          <SkeletonList v-if="routes.loading.value" :rows="1" />
          <StateViews
            v-else-if="routes.error.value"
            :kind="routes.notStarted.value ? 'not-started' : 'error'"
            @retry="routes.run"
          />
          <ListGroup v-else-if="routeList.length > 0">
            <ListRow
              v-for="r in routeList"
              :key="`${r.transport}-${r.routeId}`"
              :title="r.name"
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
        <StateViews v-else-if="results.length === 0 && routeList.length === 0" kind="empty" />
        <ListGroup v-else-if="results.length > 0">
          <ListRow
            v-for="stop in results"
            :key="`${stop.transport}-${stop.stationId}`"
            :title="favoriteAlias(stop) ?? stop.name"
            :subtitle="favoriteAlias(stop) !== undefined && favoriteAlias(stop) !== stop.name ? stop.name : STOP_NOUN[stop.transport] + ' · ' + TRANSPORT_LABEL[stop.transport]"
            chevron
            :to="stopPath(stop.transport, stop.stationId)"
          >
            <template #leading>
              <span class="flex size-8 shrink-0 items-center justify-center rounded-[8px] bg-brand-soft text-brand">
                <component :is="TRANSPORT_ICON[stop.transport]" :size="18" aria-hidden="true" />
              </span>
            </template>
            <template #trailing>
              <Star
                v-if="favorites.isFavorite(stop.transport, stop.stationId)"
                :size="14"
                class="shrink-0 fill-current text-brand"
                aria-label="Favorita"
                role="img"
              />
            </template>
          </ListRow>
        </ListGroup>
      </template>
    </div>
  </section>
</template>
