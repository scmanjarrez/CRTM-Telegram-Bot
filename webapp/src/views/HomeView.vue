<script setup lang="ts">
import { computed, onMounted, onUnmounted, ref, watch, type Component } from "vue";
import { RouterLink } from "vue-router";
import {
  ChevronRight,
  Cloud,
  MapPin,
  Search,
  Trash2,
  X,
} from "@lucide/vue";
import { api } from "@/api/client";
import type { ArrivalDto, BiciDto, FavoriteDto, StationRefDto } from "@/api/types";
import LineBadge from "@/components/LineBadge.vue";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import StopListItem from "@/components/StopListItem.vue";
import PageHeader from "@/components/ui/PageHeader.vue";
import PullToRefresh from "@/components/ui/PullToRefresh.vue";
import CountdownTime from "@/components/ui/CountdownTime.vue";
import UiCard from "@/components/ui/UiCard.vue";
import { useAsync } from "@/composables/useAsync";
import { useFavorites } from "@/composables/useFavorites";
import { useRecents } from "@/composables/useRecents";
import { usePolling } from "@/composables/usePolling";
import { useToast } from "@/composables/useToast";
import {
  TRANSPORT_ICON,
  TRANSPORT_LABEL,
  TRANSPORT_ORDER,
  stopPath,
} from "@/lib/transports";
import { prettifyName } from "@/lib/format";
import { weatherIconFor } from "@/lib/weatherIcons";
import { haptic } from "@/telegram";
import { t, bcp47 } from "@/i18n";

const MAX_CONCURRENT = 3;
const MAX_ARRIVALS = 2;
const POLL_MS = 30_000;
const LOAD_TIMEOUT_MS = 8_000;

interface CardState {
  status: "loading" | "ok" | "stale" | "error";
  rows: ArrivalDto[];
  bici: BiciDto | null;
  fetchedAt: string | null;
}

const me = useAsync(() => api.me());
const weather = useAsync(() => api.weather());
const favs = useFavorites();
const { recents, remove } = useRecents();
const toast = useToast();
const favsReady = ref(false);
const editing = ref(false);
const cards = ref<Record<string, CardState>>({});

const greeting = computed(() =>
  me.data.value
    ? t("home.greeting", { name: me.data.value.firstName })
    : t("home.title"),
);

const todayLabel = computed(() =>
  new Date().toLocaleDateString(bcp47.value, {
    weekday: "long",
    day: "numeric",
    month: "long",
  }),
);

const now = computed(() => weather.data.value?.now ?? null);

const weatherIcon = computed<Component>(() => {
  const n = now.value;
  if (n === null) return Cloud;
  return weatherIconFor(n.iconId, n.weatherConditionCode, n.summary);
});

const weatherTemp = computed(() => {
  const temp = now.value?.temperature;
  return temp === null || temp === undefined
    ? "—"
    : t("home.tempC", { temp: Math.round(temp) });
});

// 403 en cualquiera de las dos fuentes => el usuario aún no ha hecho /start.
const blocked = computed(
  () => me.notStarted.value || favs.error.value?.code === "not_started",
);

const favError = computed(
  () => favs.error.value !== null && favs.error.value.code !== "not_started",
);

// Estado vacío sin favoritos: la navegación por transportes pasa a teselas.
const emptyFavs = computed(
  () => favsReady.value && !favError.value && favs.favorites.value.length === 0,
);

// Próximas llegadas: ordenadas por tiempo (null al final), una por línea+destino
// y como máximo MAX_ARRIVALS.
function nextArrivals(arrivals: ArrivalDto[]): ArrivalDto[] {
  const sorted = [...arrivals].sort(
    (a, b) => (a.seconds ?? Number.MAX_SAFE_INTEGER) - (b.seconds ?? Number.MAX_SAFE_INTEGER),
  );
  const seen = new Set<string>();
  const unique: ArrivalDto[] = [];
  for (const arrival of sorted) {
    const combo = `${arrival.line}\u0000${arrival.destination}`;
    if (seen.has(combo)) continue;
    seen.add(combo);
    unique.push(arrival);
  }
  return unique.slice(0, MAX_ARRIVALS);
}

function keyOf(station: StationRefDto): string {
  return `${station.transport}:${station.stationId}`;
}

function cardOf(fav: FavoriteDto): CardState | undefined {
  return cards.value[keyOf(fav.ref)];
}

function fetchedOf(fav: FavoriteDto): string {
  return cardOf(fav)?.fetchedAt ?? new Date().toISOString();
}

// Marca única de "Actualizado": la más reciente entre las tarjetas cargadas.
const lastUpdated = computed<string | null>(() => {
  let latest: string | null = null;
  let latestMs = Number.NaN;
  for (const card of Object.values(cards.value)) {
    if (!card.fetchedAt) continue;
    const ms = Date.parse(card.fetchedAt);
    if (Number.isNaN(ms)) continue;
    if (Number.isNaN(latestMs) || ms > latestMs) {
      latest = card.fetchedAt;
      latestMs = ms;
    }
  }
  return latest;
});

function updatedLabel(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleTimeString(bcp47.value, { hour: "2-digit", minute: "2-digit" });
}

// Temporizadores activos; se limpian al resolver y al desmontar.
const timers = new Set<ReturnType<typeof setTimeout>>();

function withTimeout<T>(p: Promise<T>, ms: number): Promise<T> {
  return new Promise<T>((resolve, reject) => {
    const id = setTimeout(() => {
      timers.delete(id);
      reject(new Error("timeout"));
    }, ms);
    timers.add(id);
    p.then(
      (value) => {
        clearTimeout(id);
        timers.delete(id);
        resolve(value);
      },
      (err: unknown) => {
        clearTimeout(id);
        timers.delete(id);
        reject(err);
      },
    );
  });
}

onUnmounted(() => {
  for (const id of timers) clearTimeout(id);
  timers.clear();
});

async function loadOne(fav: FavoriteDto): Promise<void> {
  const key = keyOf(fav.ref);
  if (cards.value[key] === undefined) {
    cards.value[key] = { status: "loading", rows: [], bici: null, fetchedAt: null };
  }
  try {
    const res = await withTimeout(
      api.arrivals(fav.ref.transport, fav.ref.stationId),
      LOAD_TIMEOUT_MS,
    );
    cards.value[key] = {
      status: "ok",
      rows: nextArrivals(res.arrivals),
      bici: res.bici,
      fetchedAt: res.fetchedAt,
    };
  } catch {
    const prev = cards.value[key];
    if (prev && (prev.status === "ok" || prev.status === "stale") && (prev.rows.length > 0 || prev.bici !== null)) {
      cards.value[key] = { status: "stale", rows: prev.rows, bici: prev.bici, fetchedAt: prev.fetchedAt };
    } else {
      cards.value[key] = { status: "error", rows: [], bici: null, fetchedAt: null };
    }
  }
}

async function refreshArrivals(): Promise<void> {
  const queue = [...favs.favorites.value];
  const worker = async (): Promise<void> => {
    let next = queue.shift();
    while (next !== undefined) {
      await loadOne(next);
      next = queue.shift();
    }
  };
  const workers = Math.min(MAX_CONCURRENT, queue.length);
  await Promise.all(Array.from({ length: workers }, () => worker()));
}

async function loadFavorites(): Promise<void> {
  try {
    await favs.load(true);
  } finally {
    favsReady.value = true;
  }
  if (!favError.value && !blocked.value) {
    await refreshArrivals();
  }
}

async function retryFavorites(): Promise<void> {
  await loadFavorites();
}

async function refreshAll(): Promise<void> {
  await Promise.all([loadFavorites(), weather.run()]);
}

// Sin favoritos no hay nada que editar: salir del modo edición.
watch(
  () => favs.favorites.value.length,
  (count) => {
    if (count === 0) editing.value = false;
  },
);

// Blur antes de alternar: el `change` del input de nombre guarda al pulsar "Listo".
function toggleEditing(): void {
  (document.activeElement as HTMLElement | null)?.blur();
  editing.value = !editing.value;
}

function blurOnEnter(event: Event): void {
  (event.target as HTMLInputElement).blur();
}

async function renameFromInput(fav: FavoriteDto, event: Event): Promise<void> {
  const value = (event.target as HTMLInputElement).value;
  try {
    await favs.rename(fav.ref, value);
  } catch {
    toast.show({ message: t("home.renameError") });
  }
}

async function undoRemove(stationRef: StationRefDto, alias: string): Promise<void> {
  try {
    await favs.rename(stationRef, alias);
    haptic("success");
  } catch {
    toast.show({ message: t("home.undoError") });
  }
}

async function removeFav(fav: FavoriteDto): Promise<void> {
  const alias = fav.alias;
  try {
    const stillFavorite = await favs.toggle(fav.ref);
    if (stillFavorite) {
      toast.show({ message: t("home.removeError") });
      return;
    }
    haptic("light");
    toast.show({
      message: t("home.removed"),
      actionLabel: t("common.undo"),
      durationMs: 8000,
      onAction: () => void undoRemove(fav.ref, alias),
    });
  } catch {
    toast.show({ message: t("home.removeError") });
  }
}

usePolling(refreshArrivals, POLL_MS);

onMounted(() => {
  void loadFavorites();
});
</script>

<template>
  <section
    v-if="blocked"
    class="flex min-h-dvh items-center justify-center p-4"
  >
    <StateViews kind="not-started" />
  </section>

  <section v-else class="mx-auto w-full max-w-6xl">
    <PullToRefresh :refresh="refreshAll">
      <PageHeader :title="greeting" :subtitle="todayLabel" mode="large">
        <template #actions>
          <RouterLink
            v-if="now"
            to="/tiempo"
            :aria-label="`${now.summary}, ${weatherTemp}`"
            class="flex h-11 items-center gap-2 rounded-full bg-surface-2 px-3 text-text no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
          >
            <component :is="weatherIcon" class="size-5 text-brand" aria-hidden="true" />
            <span class="text-headline tabular-nums text-text">{{ weatherTemp }}</span>
          </RouterLink>
        </template>
      </PageHeader>

      <div class="flex flex-col gap-6 px-4 pb-4 md:px-6">
        <section class="flex flex-col gap-2" aria-labelledby="home-fav-title">
          <div class="flex items-baseline justify-between gap-3 px-1">
            <h2 id="home-fav-title" class="text-headline text-text">
              {{ t("home.favorites") }}
            </h2>
            <p v-if="lastUpdated && !editing" class="text-footnote text-hint">
              {{ t("home.updated", { time: updatedLabel(lastUpdated) }) }}
            </p>
            <button
              v-if="favsReady && !favError && favs.favorites.value.length > 0"
              type="button"
              class="inline-flex min-h-11 min-w-11 shrink-0 items-center justify-center text-footnote font-medium text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
              @click="toggleEditing"
            >
              {{ editing ? t("common.done") : t("common.edit") }}
            </button>
          </div>

          <SkeletonList v-if="!favsReady" :rows="2" />

          <StateViews
            v-else-if="favError"
            kind="error"
            @retry="retryFavorites"
          />

          <div
            v-else-if="favs.favorites.value.length === 0"
            class="flex flex-col gap-3"
          >
            <RouterLink
              to="/buscar"
              class="block no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel rounded-card"
            >
              <UiCard variant="panel" class="flex flex-row items-center gap-3">
                <Search :size="24" class="shrink-0 text-hint" aria-hidden="true" />
                <div class="min-w-0 flex-1">
                  <p class="text-headline text-text">{{ t("home.firstStopTitle") }}</p>
                  <p class="text-sm text-hint">{{ t("home.firstStopHint") }}</p>
                </div>
                <ChevronRight :size="16" class="shrink-0 text-hint" aria-hidden="true" />
              </UiCard>
            </RouterLink>
          </div>

          <UiCard v-else padding="none" class="overflow-hidden">
            <ul data-no-ptr class="max-h-[46dvh] divide-y divide-separator overflow-y-auto overscroll-contain">
              <li
                v-for="fav in favs.favorites.value"
                :key="keyOf(fav.ref)"
                class="flex items-center"
              >
                <template v-if="editing">
                  <div class="flex min-h-[72px] min-w-0 flex-1 items-center gap-3 px-4 py-3">
                    <span
                      class="flex size-10 shrink-0 items-center justify-center rounded-full bg-surface-2"
                    >
                      <component
                        :is="TRANSPORT_ICON[fav.ref.transport]"
                        class="size-5"
                        :style="{ color: `var(--t-${fav.ref.transport})` }"
                        :aria-label="TRANSPORT_LABEL[fav.ref.transport]"
                        role="img"
                      />
                    </span>
                    <input
                      type="text"
                      maxlength="40"
                      :value="fav.alias"
                      :aria-label="t('home.stationNameAria', { name: fav.ref.name })"
                      class="min-h-11 min-w-0 flex-1 rounded-[10px] bg-surface-2 px-3 text-text outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
                      @change="renameFromInput(fav, $event)"
                      @keydown.enter="blurOnEnter"
                    />
                  </div>
                  <button
                    type="button"
                    class="mr-2 flex size-11 shrink-0 items-center justify-center rounded-full text-danger focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
                    :aria-label="t('home.removeFavAria', { alias: fav.alias })"
                    @click="removeFav(fav)"
                  >
                    <Trash2 :size="20" aria-hidden="true" />
                  </button>
                </template>
                <template v-else>
                <RouterLink
                  :to="stopPath(fav.ref.transport, fav.ref.stationId)"
                  class="flex min-h-[72px] min-w-0 flex-1 items-center gap-3 px-4 py-3 text-text no-underline transition duration-[120ms] active:bg-surface-3 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand-pastel motion-reduce:transition-none"
                >
                  <span
                    class="flex size-10 shrink-0 items-center justify-center rounded-full bg-surface-2"
                  >
                    <component
                      :is="TRANSPORT_ICON[fav.ref.transport]"
                      class="size-5"
                      :style="{ color: `var(--t-${fav.ref.transport})` }"
                      :aria-label="TRANSPORT_LABEL[fav.ref.transport]"
                      role="img"
                    />
                  </span>

                  <div class="min-w-0 flex-1">
                    <p class="line-clamp-2 break-words text-headline text-text">{{ fav.alias }}</p>
                    <p class="line-clamp-1 break-words text-footnote text-hint">
                      {{ fav.alias !== fav.ref.name ? fav.ref.name : TRANSPORT_LABEL[fav.ref.transport] }}
                    </p>

                    <template v-if="cardOf(fav)?.status === 'ok' || cardOf(fav)?.status === 'stale'">
                      <p
                        v-if="fav.ref.transport === 'bicimad' && cardOf(fav)?.bici"
                        class="mt-1 flex flex-wrap gap-x-4 text-sm text-text"
                      >
                        <span>
                          <span class="font-semibold tabular-nums">{{ cardOf(fav)?.bici?.bikes }}</span>
                          <span class="ml-1 text-hint">{{ t("home.bikes") }}</span>
                        </span>
                        <span>
                          <span class="font-semibold tabular-nums">{{ cardOf(fav)?.bici?.docks }}</span>
                          <span class="ml-1 text-hint">{{ t("home.docks") }}</span>
                        </span>
                      </p>
                      <p
                        v-else-if="cardOf(fav)?.rows.length === 0"
                        class="mt-1 text-sm text-hint"
                      >
                        {{ t("home.noArrivals") }}
                      </p>
                      <ul v-else class="mt-2 flex flex-col gap-1">
                        <li
                          v-for="(arrival, index) in cardOf(fav)?.rows"
                          :key="index"
                          class="flex items-center gap-2"
                        >
                          <LineBadge
                            :transport="fav.ref.transport"
                            :line="arrival.line"
                            size="sm"
                          />
                          <p
                            :class="[
                              'line-clamp-2 break-words min-w-0 flex-1',
                              index === 0 ? 'text-[15px] font-medium text-text' : 'text-sm text-hint',
                            ]"
                          >
                            {{ prettifyName(arrival.destination) }}
                          </p>
                          <CountdownTime
                            :seconds="arrival.seconds"
                            :fetched-at="fetchedOf(fav)"
                            :size="index === 0 ? 'md' : 'sm'"
                          />
                        </li>
                      </ul>
                      <p
                        v-if="cardOf(fav)?.status === 'stale'"
                        class="mt-1 text-footnote text-hint"
                      >
                        {{ t("home.staleData", { time: updatedLabel(fetchedOf(fav)) }) }}
                      </p>
                    </template>
                    <p
                      v-else-if="cardOf(fav)?.status === 'error'"
                      class="mt-1 text-sm text-hint"
                    >
                      {{ t("home.loadError") }}
                    </p>
                    <div
                      v-else
                      class="mt-2 flex flex-col gap-2"
                      :aria-label="t('common.loading')"
                      aria-busy="true"
                    >
                      <div class="h-3 w-full animate-pulse rounded-full bg-surface-2 motion-reduce:animate-none" />
                      <div class="h-3 w-3/5 animate-pulse rounded-full bg-surface-2 motion-reduce:animate-none" />
                    </div>
                  </div>
                </RouterLink>
                <button
                  v-if="cardOf(fav)?.status === 'error'"
                  type="button"
                  class="mr-2 min-h-11 shrink-0 rounded-full px-3 text-footnote font-medium text-brand focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
                  @click="loadOne(fav)"
                >
                  {{ t("common.retry") }}
                </button>
                </template>
              </li>
            </ul>
          </UiCard>
        </section>

        <section
          :class="['flex flex-col gap-2', emptyFavs ? 'order-first' : '']"
          :aria-label="t('home.nearbyTitle')"
        >
          <RouterLink
            v-if="emptyFavs"
            to="/cerca"
            class="flex min-h-16 items-center gap-3 rounded-card bg-brand-pastel px-4 text-on-brand-pastel no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
          >
            <MapPin :size="28" class="shrink-0" aria-hidden="true" />
            <span class="min-w-0 flex-1">
              <span class="block text-headline">{{ t("home.nearbyTitle") }}</span>
              <span class="block text-sm opacity-80">{{ t("home.nearbySubtitle") }}</span>
            </span>
            <ChevronRight :size="16" class="shrink-0" aria-hidden="true" />
          </RouterLink>
          <RouterLink
            v-else
            to="/cerca"
            class="flex min-h-11 items-center gap-3 rounded-card bg-surface-2 px-4 text-text no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
          >
            <MapPin :size="20" class="shrink-0 text-brand" aria-hidden="true" />
            <span class="min-w-0 flex-1 text-headline text-text">{{ t("home.nearbyTitle") }}</span>
            <ChevronRight :size="16" class="shrink-0 text-hint" aria-hidden="true" />
          </RouterLink>
        </section>

        <nav
          :aria-label="t('home.transports')"
          :class="emptyFavs ? 'grid grid-cols-2 gap-3' : 'flex flex-wrap gap-2'"
        >
          <RouterLink
            v-for="(t, index) in TRANSPORT_ORDER"
            :key="t"
            :to="`/transporte/${t}`"
            :class="
              emptyFavs
                ? [
                    'flex min-h-[88px] flex-col items-start justify-between gap-2 rounded-card bg-surface-2 p-4 text-text no-underline transition duration-[120ms] active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel motion-reduce:transition-none motion-reduce:active:scale-100',
                    index === TRANSPORT_ORDER.length - 1 ? 'col-span-2' : '',
                  ]
                : 'relative inline-flex min-h-11 items-center gap-1.5 whitespace-nowrap rounded-full bg-surface-2 px-4 text-[15px] font-medium text-text no-underline transition duration-[120ms] active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel motion-reduce:transition-none'
            "
          >
            <component
              :is="TRANSPORT_ICON[t]"
              :size="emptyFavs ? 28 : 18"
              :style="{ color: `var(--t-${t})` }"
              aria-hidden="true"
            />
            <span :class="emptyFavs ? 'text-headline' : ''">{{ TRANSPORT_LABEL[t] }}</span>
          </RouterLink>
        </nav>

        <section
          v-if="favsReady && !favError && recents.length > 0"
          class="flex flex-col gap-2"
          aria-labelledby="home-recents-title"
        >
          <p id="home-recents-title" class="px-1 text-headline text-text">{{ t("home.recents") }}</p>
          <UiCard padding="none" class="overflow-hidden">
            <ul data-no-ptr class="max-h-72 divide-y divide-separator overflow-y-auto overscroll-contain">
              <li
                v-for="r in recents"
                :key="`${r.transport}:${r.stationId}`"
                class="flex items-center"
              >
                <StopListItem :item="r" flat class="min-w-0 flex-1" />
                <button
                  type="button"
                  class="flex size-11 shrink-0 items-center justify-center text-hint active:text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                  :aria-label="t('home.removeRecent', { name: r.name })"
                  @click="remove(r)"
                >
                  <X :size="18" aria-hidden="true" />
                </button>
              </li>
            </ul>
          </UiCard>
        </section>
      </div>
    </PullToRefresh>
  </section>
</template>
