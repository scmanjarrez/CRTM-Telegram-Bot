<script setup lang="ts">
import { computed, onMounted, ref, type Component } from "vue";
import { RouterLink, useRouter } from "vue-router";
import {
  ChevronRight,
  Cloud,
  MapPin,
  Search,
  Star,
} from "@lucide/vue";
import { api } from "@/api/client";
import type { ArrivalDto, FavoriteDto, StationRefDto } from "@/api/types";
import LineBadge from "@/components/LineBadge.vue";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import PageHeader from "@/components/ui/PageHeader.vue";
import PullToRefresh from "@/components/ui/PullToRefresh.vue";
import CountdownTime from "@/components/ui/CountdownTime.vue";
import UiButton from "@/components/ui/UiButton.vue";
import UiCard from "@/components/ui/UiCard.vue";
import { useAsync } from "@/composables/useAsync";
import { useFavorites } from "@/composables/useFavorites";
import { usePolling } from "@/composables/usePolling";
import {
  TRANSPORT_ICON,
  TRANSPORT_LABEL,
  TRANSPORT_ORDER,
  stopPath,
} from "@/lib/transports";
import { formatPercent, formatTemp } from "@/lib/weather";
import { weatherIconFor } from "@/lib/weatherIcons";

const MAX_CONCURRENT = 3;
const MAX_ARRIVALS = 3;
const POLL_MS = 30_000;

interface CardState {
  status: "loading" | "ok" | "error";
  rows: ArrivalDto[];
  fetchedAt: string | null;
}

const router = useRouter();
const me = useAsync(() => api.me());
const weather = useAsync(() => api.weather());
const favs = useFavorites();
const favsReady = ref(false);
const cards = ref<Record<string, CardState>>({});

const greeting = computed(() =>
  me.data.value ? `Hola, ${me.data.value.firstName}` : "Inicio",
);

const todayLabel = computed(() =>
  new Date().toLocaleDateString("es-ES", {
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
  const t = now.value?.temperature;
  return t === null || t === undefined ? "—" : `${Math.round(t)} ºC`;
});

const weatherDetail = computed(() => {
  const parts: string[] = [];
  const felt = formatTemp(now.value?.feltTemperature ?? null);
  if (felt) parts.push(`Sensación ${felt}`);
  const rain = formatPercent(now.value?.precipProbability ?? null);
  if (rain) parts.push(`Lluvia ${rain}`);
  return parts.length > 0 ? parts.join(" · ") : null;
});

// 403 en cualquiera de las dos fuentes => el usuario aún no ha hecho /start.
const blocked = computed(
  () => me.notStarted.value || favs.error.value?.code === "not_started",
);

const favError = computed(
  () => favs.error.value !== null && favs.error.value.code !== "not_started",
);

function keyOf(station: StationRefDto): string {
  return `${station.transport}:${station.stationId}`;
}

function cardOf(fav: FavoriteDto): CardState | undefined {
  return cards.value[keyOf(fav.ref)];
}

function fetchedOf(fav: FavoriteDto): string {
  return cardOf(fav)?.fetchedAt ?? new Date().toISOString();
}

function updatedLabel(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "—";
  return date.toLocaleTimeString("es-ES", { hour: "2-digit", minute: "2-digit" });
}

async function loadOne(fav: FavoriteDto): Promise<void> {
  const key = keyOf(fav.ref);
  if (cards.value[key] === undefined) {
    cards.value[key] = { status: "loading", rows: [], fetchedAt: null };
  }
  try {
    const res = await api.arrivals(fav.ref.transport, fav.ref.stationId);
    cards.value[key] = {
      status: "ok",
      rows: res.arrivals.slice(0, MAX_ARRIVALS),
      fetchedAt: res.fetchedAt,
    };
  } catch {
    cards.value[key] = { status: "error", rows: [], fetchedAt: null };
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

function goSearch(): void {
  void router.push("/buscar");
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
      <PageHeader :title="greeting" :subtitle="todayLabel" mode="large" />

      <div class="flex flex-col gap-6 px-4 pb-4 md:px-6">
        <StateViews
          v-if="me.error.value && !me.data.value"
          kind="error"
          @retry="me.run"
        />

        <RouterLink
          v-if="now"
          to="/tiempo"
          class="block rounded-card text-text no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
        >
          <UiCard interactive class="flex min-h-14 items-center justify-between gap-4">
            <div class="flex min-w-0 items-center gap-3">
              <component :is="weatherIcon" class="size-7 shrink-0 text-brand" aria-hidden="true" />
              <div class="min-w-0">
                <p class="truncate text-headline text-text">{{ now.summary }}</p>
                <p v-if="weatherDetail" class="text-footnote text-hint">{{ weatherDetail }}</p>
              </div>
            </div>
            <span class="shrink-0 text-title font-semibold tabular-nums text-text">
              {{ weatherTemp }}
            </span>
          </UiCard>
        </RouterLink>

        <section class="flex flex-col gap-2" aria-labelledby="home-fav-title">
          <h2 id="home-fav-title" class="px-1 text-headline text-text">
            Favoritos
          </h2>

          <SkeletonList v-if="!favsReady" :rows="2" />

          <StateViews
            v-else-if="favError"
            kind="error"
            @retry="retryFavorites"
          />

          <UiCard v-else-if="favs.favorites.value.length === 0" variant="panel" class="flex flex-col items-start gap-3">
            <Star :size="28" class="text-hint" aria-hidden="true" />
            <p class="text-headline text-text">Aún no tienes favoritos</p>
            <p class="text-sm text-hint">Marca ⭐ en una parada para verla aquí</p>
            <UiButton variant="secondary" @click="goSearch">
              <template #icon>
                <Search :size="18" aria-hidden="true" />
              </template>
              Buscar paradas
            </UiButton>
          </UiCard>

          <UiCard v-else variant="panel">
            <ul
              class="-mx-3 flex snap-x snap-mandatory gap-3 overflow-x-auto px-3 pb-1 md:mx-0 md:grid md:grid-cols-2 md:overflow-visible md:px-0 lg:grid-cols-3"
            >
              <li
                v-for="fav in favs.favorites.value"
                :key="keyOf(fav.ref)"
                class="min-w-[280px] snap-start md:min-w-0"
              >
                <RouterLink
                  :to="stopPath(fav.ref.transport, fav.ref.stationId)"
                  class="block h-full rounded-card text-text no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
                >
                  <UiCard variant="inset" interactive class="flex h-full flex-col gap-3">
                    <div class="flex items-center gap-3">
                      <span
                        class="flex size-10 shrink-0 items-center justify-center rounded-full"
                        :style="{ backgroundColor: `var(--t-${fav.ref.transport}-soft)` }"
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
                        <p class="truncate text-headline text-text">{{ fav.alias }}</p>
                        <p class="truncate text-footnote text-hint">
                          {{ TRANSPORT_LABEL[fav.ref.transport] }}<template v-if="fav.alias !== fav.ref.name"> · {{ fav.ref.name }}</template>
                        </p>
                      </div>
                    </div>

                    <template v-if="cardOf(fav)?.status === 'ok'">
                      <p
                        v-if="cardOf(fav)?.rows.length === 0"
                        class="py-2 text-sm text-hint"
                      >
                        Sin llegadas previstas
                      </p>
                      <ul v-else class="flex flex-col gap-2">
                        <li
                          v-for="(arrival, index) in cardOf(fav)?.rows"
                          :key="index"
                          class="flex items-center gap-3"
                        >
                          <LineBadge
                            :transport="fav.ref.transport"
                            :line="arrival.line"
                            size="sm"
                          />
                          <p class="min-w-0 flex-1 truncate text-sm text-text">
                            {{ arrival.destination }}
                          </p>
                          <CountdownTime
                            :seconds="arrival.seconds"
                            :fetched-at="fetchedOf(fav)"
                            size="sm"
                          />
                        </li>
                      </ul>
                      <p class="mt-auto pt-1 text-caption text-hint">
                        Actualizado {{ updatedLabel(fetchedOf(fav)) }}
                      </p>
                    </template>
                    <p
                      v-else-if="cardOf(fav)?.status === 'error'"
                      class="py-2 text-sm text-hint"
                    >
                      Sin datos
                    </p>
                    <div
                      v-else
                      class="flex flex-col gap-2 py-2"
                      aria-label="Cargando"
                      aria-busy="true"
                    >
                      <div class="h-3 w-full animate-pulse rounded-full bg-surface-2" />
                      <div class="h-3 w-4/5 animate-pulse rounded-full bg-surface-2" />
                      <div class="h-3 w-3/5 animate-pulse rounded-full bg-surface-2" />
                    </div>
                  </UiCard>
                </RouterLink>
              </li>
            </ul>
          </UiCard>
        </section>

        <section class="flex flex-col gap-2" aria-labelledby="home-nearby-title">
          <h2 id="home-nearby-title" class="px-1 text-headline text-text">
            Paradas cerca de ti
          </h2>
          <RouterLink
            to="/cerca"
            class="block rounded-card text-text no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
          >
            <UiCard interactive class="flex min-h-14 items-center gap-3">
              <MapPin :size="24" class="shrink-0 text-brand" aria-hidden="true" />
              <div class="min-w-0 flex-1">
                <p class="text-headline text-text">Ver paradas cercanas</p>
                <p class="text-footnote text-hint">Paradas y llegadas de tu alrededor</p>
              </div>
              <ChevronRight :size="16" class="shrink-0 text-hint" aria-hidden="true" />
            </UiCard>
          </RouterLink>
        </section>

        <section class="flex flex-col gap-2" aria-labelledby="home-explore-title">
          <h2 id="home-explore-title" class="px-1 text-headline text-text">
            Explorar
          </h2>
          <ul class="grid grid-cols-2 gap-3">
            <li
              v-for="t in TRANSPORT_ORDER"
              :key="t"
              class="last:odd:col-span-2"
            >
              <RouterLink
                :to="`/transporte/${t}`"
                class="block h-full rounded-card text-text no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
              >
                <UiCard interactive class="flex h-full min-h-28 flex-col justify-between gap-3">
                  <span
                    class="flex size-10 items-center justify-center rounded-full"
                    :style="{ backgroundColor: `var(--t-${t}-soft)` }"
                  >
                    <component
                      :is="TRANSPORT_ICON[t]"
                      :size="22"
                      :style="{ color: `var(--t-${t})` }"
                      aria-hidden="true"
                    />
                  </span>
                  <span class="text-headline text-text">{{ TRANSPORT_LABEL[t] }}</span>
                </UiCard>
              </RouterLink>
            </li>
          </ul>
        </section>
      </div>
    </PullToRefresh>
  </section>
</template>
