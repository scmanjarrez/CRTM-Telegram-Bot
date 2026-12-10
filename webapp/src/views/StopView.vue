<script setup lang="ts">
import { computed, onMounted, ref, watch } from 'vue'
import { RouterLink, useRoute, useRouter } from 'vue-router'
import { Bike, ExternalLink, Navigation, Pencil, RefreshCw, Star } from '@lucide/vue'
import { api, ApiError } from '@/api/client'
import type { ArrivalDto, StationRefDto, Transport } from '@/api/types'
import LineBadge from '@/components/LineBadge.vue'
import MiniMap from '@/components/MiniMap.vue'
import SkeletonList from '@/components/SkeletonList.vue'
import StateViews from '@/components/StateViews.vue'
import CountdownTime from '@/components/ui/CountdownTime.vue'
import ListGroup from '@/components/ui/ListGroup.vue'
import ListRow from '@/components/ui/ListRow.vue'
import PageHeader from '@/components/ui/PageHeader.vue'
import PullToRefresh from '@/components/ui/PullToRefresh.vue'
import UiButton from '@/components/ui/UiButton.vue'
import UiCard from '@/components/ui/UiCard.vue'
import { useAsync } from '@/composables/useAsync'
import { useFavorites } from '@/composables/useFavorites'
import { usePolling } from '@/composables/usePolling'
import { useRecents } from '@/composables/useRecents'
import { useToast } from '@/composables/useToast'
import { formatClock, prettifyName } from '@/lib/format'
import { hasLines, isTransport, STOP_NOUN, TRANSPORT_LABEL } from '@/lib/transports'
import { haptic, hasNativeBack, openLink } from '@/telegram'
import { t, tn } from '@/i18n'

const POLL_INTERVAL_MS = 30_000

const route = useRoute()
const router = useRouter()
const favs = useFavorites()
const recentStops = useRecents()
const toast = useToast()

const rawTransport = computed(() => String(route.params.t ?? ''))
const transport = computed<Transport | null>(() =>
  isTransport(rawTransport.value) ? rawTransport.value : null,
)
const stopId = computed(() => String(route.params.id ?? ''))
const isBici = computed(() => transport.value === 'bicimad')

function requireTransport(): Transport {
  if (transport.value === null) {
    throw new ApiError(400, 'invalid_transport', t('stop.invalidTransport'))
  }
  return transport.value
}

function goBack(): void {
  const previous: unknown = window.history.state?.back
  if (typeof previous === 'string') {
    router.back()
  } else {
    void router.push('/')
  }
}

const stop = useAsync(() => api.stop(requireTransport(), stopId.value), { immediate: false })
const ARRIVALS_TIMEOUT_MS = 8000

const arrivals = useAsync(
  () => {
    let timer: ReturnType<typeof setTimeout> | undefined
    const timeout = new Promise<never>((_, reject) => {
      timer = setTimeout(
        () => reject(new ApiError(504, 'timeout', t('stop.timeout'))),
        ARRIVALS_TIMEOUT_MS,
      )
    })
    return Promise.race([api.arrivals(requireTransport(), stopId.value), timeout]).finally(() =>
      clearTimeout(timer),
    )
  },
  { immediate: false },
)

const detail = computed(() => stop.data.value)
const bici = computed(() => arrivals.data.value?.bici ?? null)
const arrivalList = computed(() => arrivals.data.value?.arrivals ?? [])
const fetchedAt = computed<string | undefined>(() => arrivals.data.value?.fetchedAt)
const isNotFound = computed(() => stop.error.value?.status === 404)

const favorite = computed(() =>
  transport.value === null ? undefined : favs.find(transport.value, stopId.value),
)
const displayName = computed(() => favorite.value?.alias || detail.value?.ref.name || '')
const nounLabel = computed(() => {
  const noun = transport.value === null ? 'parada' : STOP_NOUN[transport.value]
  return noun.charAt(0).toUpperCase() + noun.slice(1)
})
const transportLabel = computed(() =>
  transport.value === null ? '' : TRANSPORT_LABEL[transport.value],
)
const subtitle = computed(() => `${nounLabel.value} ${stopId.value} · ${transportLabel.value}`)
const linksToSearch = computed(
  () => transport.value === 'emt' || transport.value === 'interurbanos',
)
const linksToLine = computed(() => transport.value !== null && hasLines(transport.value))

// Llegadas en una sola lista, ordenadas por tiempo (sin estimación al final).
const sortedArrivals = computed<ArrivalDto[]>(() =>
  [...arrivalList.value].sort(
    (a, b) => (a.seconds ?? Number.MAX_SAFE_INTEGER) - (b.seconds ?? Number.MAX_SAFE_INTEGER),
  ),
)
// Llegadas con estimación; si ninguna la tiene, se muestran todas para no dejar la ficha vacía.
const liveArrivals = computed<ArrivalDto[]>(() => {
  const live = sortedArrivals.value.filter((a) => a.seconds !== null)
  return live.length > 0 ? live : sortedArrivals.value
})
// Una sola llegada por línea, destino y andén (la más próxima).
const uniqueArrivals = computed<ArrivalDto[]>(() => {
  const seen = new Set<string>()
  return liveArrivals.value.filter((a) => {
    const key = `${a.line}\u0000${a.destination}\u0000${a.platform ?? ''}`
    if (seen.has(key)) return false
    seen.add(key)
    return true
  })
})
// Llegadas sin estimación ocultas, solo si hay alguna con estimación.
const hiddenCount = computed<number>(() => {
  if (!liveArrivals.value.some((a) => a.seconds !== null)) return 0
  return sortedArrivals.value.filter((a) => a.seconds === null).length
})
// Próxima llegada (panel destacado) y resto (lista).
const nextArrival = computed<ArrivalDto | null>(() => uniqueArrivals.value[0] ?? null)
// Esperas de 2 h o más no son una llegada inminente: se etiquetan como servicio.
const heroLabel = computed(() =>
  nextArrival.value?.seconds !== null &&
  nextArrival.value?.seconds !== undefined &&
  nextArrival.value.seconds >= 7200
    ? t('stop.nextService')
    : t('stop.next'),
)
const otherArrivals = computed<ArrivalDto[]>(() => uniqueArrivals.value.slice(1))
// Líneas que pasan: las de la ficha y las de las llegadas, sin repetir.
const passingLines = computed<string[]>(() => {
  const lines = new Set<string>(detail.value?.lines ?? [])
  for (const arrival of arrivalList.value) lines.add(arrival.line)
  return [...lines]
})

function platformLabel(arrival: ArrivalDto): string | undefined {
  if (!arrival.platform || transport.value === null) return undefined
  if (transport.value === 'metro') return t('stop.platform', { platform: arrival.platform })
  if (transport.value === 'cercanias') return t('stop.track', { platform: arrival.platform })
  return undefined
}

const biciBikesPct = computed(() => {
  const current = bici.value
  return current && current.total > 0 ? Math.round((current.bikes / current.total) * 100) : 0
})
const biciDocksPct = computed(() => {
  const current = bici.value
  return current && current.total > 0 ? Math.round((current.docks / current.total) * 100) : 0
})

const mapMarkers = computed<
  { id: string; lat: number; lon: number; label: string; kind: 'selected'; transport?: Transport }[]
>(() => {
  const current = detail.value
  if (!current) return []
  return [
    {
      id: current.ref.stationId,
      lat: current.lat,
      lon: current.lon,
      label: displayName.value,
      kind: 'selected',
      transport: transport.value ?? undefined,
    },
  ]
})

const arrivalsErrorText = computed(() => {
  const timeout =
    arrivals.error.value?.status === 502 || arrivals.error.value?.status === 504
  if (isBici.value) {
    return timeout ? t('stop.errorAvailabilityTimeout') : t('stop.errorAvailability')
  }
  return timeout ? t('stop.errorArrivalsTimeout') : t('stop.errorArrivals')
})

const editing = ref(false)
const draft = ref('')
const saving = ref(false)
const toggling = ref(false)
const renameError = ref<string | null>(null)
// Se incrementa al marcar favorito para relanzar la animación de la estrella.
const starPop = ref(0)

function loadAll(): void {
  if (transport.value === null) return
  void stop.run()
  void arrivals.run()
}

async function refreshArrivals(): Promise<void> {
  await arrivals.run()
}

async function undoRemove(stationRef: StationRefDto, alias: string): Promise<void> {
  try {
    await favs.rename(stationRef, alias)
    haptic('success')
  } catch {
    toast.show({ message: t('common.undoError') })
  }
}

async function onToggle(): Promise<void> {
  const stationRef = detail.value?.ref
  if (!stationRef || toggling.value) return
  toggling.value = true
  const alias = favorite.value?.alias ?? stationRef.name
  const wasFavorite = favorite.value !== undefined
  try {
    const nowFavorite = await favs.toggle(stationRef)
    if (wasFavorite && nowFavorite) {
      toast.show({ message: t('stop.removeError') })
    } else if (!wasFavorite && !nowFavorite) {
      toast.show({ message: t('stop.saveError') })
    } else if (nowFavorite) {
      starPop.value += 1
      haptic('success')
      toast.show({ message: t('stop.savedFavorite'), durationMs: 2500 })
    } else {
      editing.value = false
      haptic('light')
      toast.show({
        message: t('stop.removedFavorite'),
        actionLabel: t('common.undo'),
        onAction: () => void undoRemove(stationRef, alias),
      })
    }
  } finally {
    toggling.value = false
  }
}

function startRename(): void {
  draft.value = displayName.value
  renameError.value = null
  editing.value = true
}

function cancelRename(): void {
  editing.value = false
  renameError.value = null
}

async function saveRename(): Promise<void> {
  const stationRef = detail.value?.ref
  if (!stationRef || saving.value) return
  saving.value = true
  renameError.value = null
  try {
    await favs.rename(stationRef, draft.value)
    editing.value = false
  } catch {
    renameError.value = t('stop.renameError')
  } finally {
    saving.value = false
  }
}

function mapsUrl(lat: number, lon: number): string {
  return `https://www.google.com/maps/dir/?api=1&destination=${lat},${lon}&travelmode=transit`
}

usePolling(() => {
  if (transport.value === null) return Promise.resolve()
  return arrivals.run()
}, POLL_INTERVAL_MS)

onMounted(async () => {
  await favs.load()
  loadAll()
})

watch(
  () => [rawTransport.value, stopId.value],
  () => {
    editing.value = false
    loadAll()
  },
)

// Registra la parada en recientes una vez por carga.
watch(
  detail,
  (loaded) => {
    if (loaded) recentStops.record(loaded.ref)
  },
  { immediate: true },
)
</script>

<template>
  <section class="flex flex-col gap-4 p-4 md:p-6">
    <StateViews v-if="transport === null" kind="empty" :message="t('stop.invalidTransport')" />

    <template v-else>
      <PageHeader v-if="!hasNativeBack()" mode="nav" back :title="transportLabel" @back="goBack" />

      <SkeletonList v-if="stop.loading.value && !detail" :rows="3" />

      <StateViews v-else-if="stop.notStarted.value" kind="not-started" />

      <StateViews v-else-if="isNotFound" kind="empty" :message="t('stop.notFound')" />

      <StateViews v-else-if="stop.error.value && !detail" kind="error" @retry="loadAll" />

      <PullToRefresh v-else-if="detail" :refresh="refreshArrivals" class="flex flex-col gap-4">
        <!-- Cabecera: nombre de la parada con estrella de favoritos y líneas que pasan -->
        <div class="flex items-start justify-between gap-3 px-1">
          <div class="flex min-w-0 flex-col gap-1">
            <h1 class="text-title break-words text-text">{{ displayName }}</h1>
            <p class="text-footnote text-hint">{{ subtitle }}</p>
          </div>
          <button
            type="button"
            class="flex size-11 shrink-0 items-center justify-center rounded-full transition duration-150 ease-out active:scale-[0.96] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand disabled:opacity-50 motion-reduce:transition-none motion-reduce:active:scale-100"
            :class="favorite !== undefined ? 'bg-brand-pastel text-on-brand-pastel' : 'bg-surface-2 text-text'"
            :disabled="toggling || !detail"
            :aria-pressed="favorite !== undefined ? 'true' : 'false'"
            :aria-label="favorite !== undefined ? t('stop.removeFavorite') : t('stop.addFavorite')"
            @click="onToggle"
          >
            <Star
              :key="starPop"
              :size="22"
              :class="[favorite !== undefined ? 'fill-current' : '', starPop > 0 ? 'star-pop' : '']"
              aria-hidden="true"
            />
          </button>
        </div>

        <div class="grid gap-4 lg:grid-cols-[1fr_420px] lg:items-start">
          <!-- Columna izquierda: llegadas -->
          <div class="flex min-w-0 flex-col gap-4">
            <UiCard v-if="editing">
              <form class="flex flex-col gap-3" @submit.prevent="saveRename">
                <input
                  v-model="draft"
                  type="text"
                  :aria-label="t('stop.nameInputAria')"
                  class="min-h-11 w-full rounded-[14px] bg-surface-2 px-3 text-text outline-none focus-visible:ring-2 focus-visible:ring-brand"
                />
                <p v-if="renameError" role="alert" class="text-sm text-danger">
                  {{ renameError }}
                </p>
                <div class="grid grid-cols-2 gap-2">
                  <UiButton type="submit" :disabled="saving">{{ t('common.save') }}</UiButton>
                  <UiButton variant="secondary" @click="cancelRename">{{ t('common.cancel') }}</UiButton>
                </div>
              </form>
            </UiCard>

            <section aria-labelledby="arrivals-title" class="flex flex-col gap-3">
              <div class="flex flex-col">
                <div class="flex min-h-11 items-center justify-between gap-2 px-1">
                  <h2 id="arrivals-title" class="text-headline text-text">{{ isBici ? t('stop.availability') : t('stop.upcomingArrivals') }}</h2>
                  <UiButton
                    v-if="!arrivals.error.value || nextArrival"
                    variant="ghost"
                    size="sm"
                    class="shrink-0 min-w-11 !size-11 !min-h-11 !p-0"
                    :aria-label="isBici ? t('stop.refreshAvailability') : t('stop.refreshArrivals')"
                    :disabled="arrivals.loading.value"
                    @click="arrivals.run"
                  >
                    <RefreshCw
                      :size="20"
                      :class="{ 'animate-spin motion-reduce:animate-none': arrivals.loading.value }"
                      aria-hidden="true"
                    />
                  </UiButton>
                </div>
                <p v-if="fetchedAt" class="text-footnote text-hint px-1">
                  {{ t('stop.updatedAt', { time: formatClock(fetchedAt) }) }}{{ isBici ? '' : t('stop.estimatedSuffix') }}
                </p>
                <p
                  v-else-if="arrivals.loading.value && !arrivals.data.value"
                  class="text-footnote text-hint px-1"
                >
                  {{ isBici ? t('stop.loadingAvailability') : t('stop.loadingArrivals') }}
                </p>
                <p
                  v-else-if="!arrivals.loading.value && !arrivals.error.value"
                  class="text-footnote text-hint px-1"
                >
                  {{ t('stop.noData') }}
                </p>
              </div>

              <SkeletonList v-if="arrivals.loading.value && !arrivals.data.value" :rows="3" />

              <StateViews v-else-if="arrivals.notStarted.value" kind="not-started" />

              <template v-else>
                <div
                  v-if="arrivals.error.value"
                  role="status"
                  :class="
                    nextArrival
                      ? 'flex flex-wrap items-center justify-between gap-2 px-1 text-sm text-text'
                      : 'flex flex-col gap-3 px-1 py-4 text-left text-sm text-text'
                  "
                >
                  <span>{{ arrivalsErrorText }}</span>
                  <UiButton
                    v-if="nextArrival"
                    variant="secondary"
                    size="sm"
                    class="!min-h-11"
                    @click="arrivals.run"
                  >
                    {{ t('common.retry') }}
                  </UiButton>
                  <UiButton v-else block variant="secondary" @click="arrivals.run">
                    {{ t('common.retry') }}
                  </UiButton>
                </div>

                <template v-if="nextArrival">
                  <UiCard variant="panel" padding="none" class="flex flex-col gap-3 p-4">
                    <div class="flex flex-col items-start gap-1">
                      <p class="text-footnote text-hint">{{ heroLabel }}</p>
                      <CountdownTime
                        v-if="fetchedAt"
                        class="shrink-0"
                        :seconds="nextArrival.seconds"
                        :fetched-at="fetchedAt"
                        size="lg"
                      />
                    </div>
                    <div class="flex min-w-0 items-center gap-3">
                      <LineBadge
                        :transport="transport"
                        :line="nextArrival.line"
                        size="lg"
                      />
                      <p class="min-w-0 flex-1 line-clamp-2 break-words text-title text-text">{{ prettifyName(nextArrival.destination) }}</p>
                    </div>
                    <p v-if="platformLabel(nextArrival)" class="text-footnote text-hint">
                      {{ platformLabel(nextArrival) }}
                    </p>
                  </UiCard>
                  <p
                    v-if="(transport === 'metro' || transport === 'cercanias') && uniqueArrivals.length === 1"
                    class="px-1 text-footnote text-hint"
                  >
                    {{ t('stop.onlyOneTrain') }}
                  </p>
                </template>

                <ListGroup v-if="otherArrivals.length > 0">
                  <ListRow
                    v-for="(arrival, index) in otherArrivals"
                    :key="`${arrival.line}|${arrival.destination}|${index}`"
                    :title="prettifyName(arrival.destination)"
                    :subtitle="platformLabel(arrival)"
                  >
                    <template #leading>
                      <LineBadge :transport="transport" :line="arrival.line" size="lg" />
                    </template>
                    <template #trailing>
                      <CountdownTime
                        v-if="fetchedAt"
                        :seconds="arrival.seconds"
                        :fetched-at="fetchedAt"
                        size="sm"
                      />
                    </template>
                  </ListRow>
                </ListGroup>

                <p
                  v-else-if="sortedArrivals.length === 0 && !arrivals.error.value && !isBici"
                  class="px-1 py-2 text-sm text-hint"
                >
                  {{ t('stop.noArrivals') }}
                </p>

                <p v-if="hiddenCount > 0" class="px-1 text-footnote text-hint">
                  {{ tn('stop.noEstimate', hiddenCount) }}
                </p>
              </template>
            </section>

            <UiCard v-if="bici" class="flex flex-col gap-4">
              <div class="flex items-center justify-between gap-2">
                <div class="flex items-center gap-2 text-text">
                  <Bike :size="20" aria-hidden="true" />
                  <h2 class="font-bold">BiciMAD</h2>
                </div>
                <span class="flex items-center gap-2 text-sm font-medium text-text">
                  <span
                    class="inline-block size-2.5 rounded-full"
                    :class="bici.active ? 'bg-success' : 'bg-danger'"
                    aria-hidden="true"
                  />
                  {{ bici.active ? t('stop.active') : t('stop.inactive') }}
                </span>
              </div>

              <p class="text-sm text-hint">{{ t('stop.address', { address: bici.address }) }}</p>

              <div class="grid grid-cols-2 gap-3">
                <div class="flex flex-col gap-2 rounded-2xl bg-surface-2 p-3">
                  <p class="text-footnote text-hint">{{ t('stop.bikes') }}</p>
                  <p class="text-3xl font-extrabold tabular-nums text-text">
                    {{ bici.bikes }}<span class="text-base font-semibold text-hint">/{{ bici.total }}</span>
                  </p>
                  <div class="h-1.5 overflow-hidden rounded-full bg-surface-3" role="presentation">
                    <div
                      class="h-full rounded-full bg-brand transition-[width] duration-300 ease-out"
                      :style="{ width: `${biciBikesPct}%` }"
                    />
                  </div>
                </div>
                <div class="flex flex-col gap-2 rounded-2xl bg-surface-2 p-3">
                  <p class="text-footnote text-hint">{{ t('stop.freeDocks') }}</p>
                  <p class="text-3xl font-extrabold tabular-nums text-text">
                    {{ bici.docks }}<span class="text-base font-semibold text-hint">/{{ bici.total }}</span>
                  </p>
                  <div class="h-1.5 overflow-hidden rounded-full bg-surface-3" role="presentation">
                    <div
                      class="h-full rounded-full bg-success transition-[width] duration-300 ease-out"
                      :style="{ width: `${biciDocksPct}%` }"
                    />
                  </div>
                </div>
              </div>
            </UiCard>
          </div>

          <!-- Columna derecha: mapa, acciones y líneas -->
          <div class="flex min-w-0 flex-col gap-4 lg:sticky lg:top-4">
            <!-- Móvil: acciones antes que el mapa; escritorio: mapa arriba -->
            <div class="grid grid-cols-2 gap-2 max-lg:order-1 lg:order-2">
              <UiButton
                v-if="favorite !== undefined && !editing"
                block
                variant="secondary"
                :aria-label="t('stop.renameAria')"
                @click="startRename"
              >
                <Pencil :size="18" aria-hidden="true" />
                {{ t('stop.rename') }}
              </UiButton>
              <UiButton
                block
                variant="secondary"
                :class="{ 'col-span-2': favorite === undefined || editing }"
                @click="openLink(mapsUrl(detail.lat, detail.lon))"
              >
                <Navigation :size="18" aria-hidden="true" />
                {{ t('stop.directions') }}
                <ExternalLink :size="14" class="text-hint" aria-hidden="true" />
              </UiButton>
            </div>

            <UiCard padding="none" class="overflow-hidden max-lg:order-3 lg:order-1">
              <MiniMap
                :markers="mapMarkers"
                :selected-id="mapMarkers[0]?.id"
                height-class="h-64 lg:h-[24rem]"
                :interactive="false"
                :show-label="false"
                rounded
              />
            </UiCard>

            <section
              v-if="passingLines.length > 1"
              aria-labelledby="lines-title"
              class="max-lg:order-2 lg:order-3 flex flex-col gap-2"
            >
              <h2 id="lines-title" class="text-headline text-text">{{ t('stop.linesPassing') }}</h2>
              <div class="flex flex-wrap gap-2">
                <template v-if="linksToSearch">
                  <RouterLink
                    v-for="line in passingLines"
                    :key="line"
                    :to="{ path: '/buscar', query: { q: line } }"
                    class="inline-flex min-h-11 items-center rounded-md transition duration-200 ease-out active:scale-[0.97] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                    :aria-label="t('stop.searchLine', { line })"
                  >
                    <LineBadge :transport="transport" :line="line" />
                  </RouterLink>
                </template>
                <template v-else-if="linksToLine">
                  <RouterLink
                    v-for="line in passingLines"
                    :key="line"
                    :to="`/linea/${transport}/${encodeURIComponent(line)}`"
                    class="inline-flex min-h-11 items-center rounded-md transition duration-200 ease-out active:scale-[0.97] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                    :aria-label="t('stop.viewLine', { line })"
                  >
                    <LineBadge :transport="transport" :line="line" />
                  </RouterLink>
                </template>
                <template v-else>
                  <LineBadge
                    v-for="line in passingLines"
                    :key="line"
                    :transport="transport"
                    :line="line"
                  />
                </template>
              </div>
            </section>
          </div>
        </div>
      </PullToRefresh>

    </template>
  </section>
</template>

<style scoped>
.star-pop {
  animation: star-pop 450ms ease-out;
}

@keyframes star-pop {
  0% {
    transform: scale(0.6);
  }
  50% {
    transform: scale(1.35);
  }
  100% {
    transform: scale(1);
  }
}

@media (prefers-reduced-motion: reduce) {
  .star-pop {
    animation: none;
  }
}
</style>
