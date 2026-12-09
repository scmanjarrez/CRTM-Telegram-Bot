<script setup lang="ts">
import { computed, onBeforeUnmount, ref, watch } from "vue";
import { RouterLink, useRouter, useRoute } from "vue-router";
import { X } from "@lucide/vue";
import { api } from "@/api/client";
import type {
  LinesDto,
  NearbyStopDto,
  RouteMatchDto,
  SearchDto,
  StationRefDto,
  Transport,
} from "@/api/types";
import { useAsync } from "@/composables/useAsync";
import { GeoError, useGeo } from "@/composables/useGeo";
import LineBadge from "@/components/LineBadge.vue";
import SearchBox from "@/components/SearchBox.vue";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import StopListItem from "@/components/StopListItem.vue";
import StopPeek from "@/components/StopPeek.vue";
import StopsMap from "@/components/StopsMap.vue";
import SegmentedControl from "@/components/ui/SegmentedControl.vue";
import ListGroup from "@/components/ui/ListGroup.vue";
import ListRow from "@/components/ui/ListRow.vue";
import PageHeader from "@/components/ui/PageHeader.vue";
import UiCard from "@/components/ui/UiCard.vue";
import UiMarquee from "@/components/ui/UiMarquee.vue";
import { TRANSPORT_LABEL, hasLines, isTransport } from "@/lib/transports";
import { t } from "@/i18n";

const route = useRoute();
const router = useRouter();

const transport = computed<Transport | null>(() => {
  const raw = String(route.params.t ?? "");
  return isTransport(raw) ? raw : null;
});

const title = computed(() =>
  transport.value === null ? t("transport.invalid") : TRANSPORT_LABEL[transport.value],
);

function goBack(): void {
  if (typeof window.history.state?.back === "string") {
    router.back();
  } else {
    void router.push("/");
  }
}

const query = ref("");
const trimmedQuery = computed(() => query.value.trim());
const hasQuery = computed(() => trimmedQuery.value.length > 0);

// Código de línea EMT/interurbanos: letra opcional, 1-3 dígitos, letra opcional (p. ej. 27, C1, N2).
const ROUTE_CODE_RE = /^[A-Za-z]?\d{1,3}[A-Za-z]?$/;
const SEARCH_SKIN =
  "[&_input]:min-h-11 [&_input]:h-11 [&_input]:rounded-[14px] [&_input]:bg-surface-2 [&_input]:pl-10 [&_input]:text-base [&_svg]:size-5";
const ROUTE_EXAMPLES = ["27", "C1", "N2"] as const;
const showLines = computed(() => transport.value !== null && hasLines(transport.value));
const supportsRoutes = computed(
  () => transport.value === "emt" || transport.value === "interurbanos",
);
const isRouteMode = computed(() => supportsRoutes.value && ROUTE_CODE_RE.test(trimmedQuery.value));
const showStops = computed(() => hasQuery.value && !isRouteMode.value);
const showRoutes = computed(() => hasQuery.value && isRouteMode.value);

type Vista = "lista" | "mapa";
const vista = computed<Vista>(() =>
  transport.value !== null && route.query.vista === "mapa" ? "mapa" : "lista",
);
const isMapa = computed(() => vista.value === "mapa");
const vistaOptions = computed<{ value: Vista; label: string }[]>(() => [
  { value: "lista", label: showLines.value ? t("common.lines") : t("common.search") },
  { value: "mapa", label: t("transport.tabMap") },
]);

function setVista(next: Vista): void {
  void router.replace({
    query: { ...route.query, vista: next === "mapa" ? "mapa" : undefined },
  });
}

const mapTransports = computed<Transport[]>(() =>
  transport.value === null ? [] : [transport.value],
);
const selected = ref<NearbyStopDto | null>(null);
const selectedKey = computed<string | null>(() =>
  selected.value === null ? null : `${selected.value.ref.transport}:${selected.value.ref.stationId}`,
);
watch(transport, () => {
  selected.value = null;
});

const geo = useGeo();
const mapRef = ref<InstanceType<typeof StopsMap> | null>(null);
const locateNotice = ref<string | null>(null);
let noticeTimer: ReturnType<typeof setTimeout> | undefined;

function setNotice(message: string | null): void {
  clearTimeout(noticeTimer);
  locateNotice.value = message;
  if (message !== null) {
    noticeTimer = setTimeout(() => {
      locateNotice.value = null;
    }, 5000);
  }
}

async function locate(): Promise<void> {
  try {
    const c = await geo.locate();
    mapRef.value?.flyTo(c.lat, c.lon, 15);
    setNotice(null);
  } catch (err) {
    setNotice(
      err instanceof GeoError && err.code === "denied"
        ? t("transport.locationDenied")
        : t("transport.locationError"),
    );
  }
}

onBeforeUnmount(() => {
  clearTimeout(noticeTimer);
});

async function loadLines(): Promise<LinesDto> {
  const t = transport.value;
  if (t === null || !hasLines(t)) return { lines: [] };
  return api.lines(t);
}

async function loadStops(): Promise<SearchDto> {
  const t = transport.value;
  if (t === null || !showStops.value) return { results: [] };
  return api.search(trimmedQuery.value, t);
}

async function loadRoutes(): Promise<RouteMatchDto[]> {
  const t = transport.value;
  if (t === null || !showRoutes.value) return [];
  const data = await api.routeSearch(trimmedQuery.value);
  return data.routes.filter((r) => r.transport === t);
}

const lines = useAsync(loadLines, { immediate: false });
const stops = useAsync(loadStops, { immediate: false });
const routes = useAsync(loadRoutes, { immediate: false });

const lineCodes = computed<string[]>(() => lines.data.value?.lines ?? []);
const stopResults = computed<StationRefDto[]>(() => stops.data.value?.results ?? []);
const routeResults = computed<RouteMatchDto[]>(() => routes.data.value ?? []);

watch(
  transport,
  () => {
    void lines.run();
  },
  { immediate: true },
);

watch(
  [transport, trimmedQuery],
  () => {
    void stops.run();
    void routes.run();
  },
  { immediate: true },
);
</script>

<template>
  <section :class="isMapa ? 'flex h-[100dvh] flex-col gap-3' : 'flex flex-col gap-5 pb-4'">
    <PageHeader :title="title" back @back="goBack" />

    <div v-if="transport !== null" class="px-4 md:px-6">
      <SegmentedControl
        :model-value="vista"
        :options="vistaOptions"
        :aria-label="t('transport.viewAria')"
        @update:model-value="setVista"
      />
    </div>

    <div v-if="!isMapa" class="flex flex-col gap-5 px-4 md:px-6">
      <template v-if="transport === null">
        <StateViews kind="empty" :message="t('transport.invalidMessage')" />
      </template>

      <template v-else>
        <!-- Buscador destacado -->
        <div class="flex flex-col gap-2">
          <div :class="SEARCH_SKIN">
            <SearchBox v-model="query" :placeholder="t('transport.searchIn', { title })" />
          </div>

          <p v-if="!hasQuery" class="text-xs text-hint">
            <template v-if="supportsRoutes">{{ t("transport.hintRoutes") }}</template>
            <template v-else>{{ t("transport.hintStops") }}</template>
          </p>

          <ul v-if="transport === 'emt' && supportsRoutes && !hasQuery" class="flex flex-wrap gap-2" :aria-label="t('transport.examplesAria')">
            <li v-for="example in ROUTE_EXAMPLES" :key="example">
              <button
                type="button"
                class="inline-flex min-h-11 items-center rounded-full bg-surface-2 px-3 text-sm font-medium text-text active:opacity-80 transition-opacity duration-150 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand"
                @click="query = example"
              >
                {{ example }}
              </button>
            </li>
          </ul>
        </div>

        <!-- Metro / Cercanías: lista agrupada de líneas -->
        <section v-if="showLines" :aria-label="t('common.lines')" class="flex flex-col gap-3">
          <SkeletonList v-if="lines.loading.value && !lines.data.value" :rows="2" />
          <StateViews
            v-else-if="lines.error.value"
            :kind="lines.notStarted.value ? 'not-started' : 'error'"
            @retry="lines.run"
          />
          <StateViews v-else-if="lineCodes.length === 0" kind="empty" />
          <ListGroup v-else :header="t('common.lines')">
            <ListRow
              v-for="code in lineCodes"
              :key="code"
              :title="t('common.lineCode', { code })"
              :to="`/linea/${transport}/${encodeURIComponent(code)}`"
              chevron
            >
              <template #leading>
                <LineBadge :transport="transport" :line="code" size="md" />
              </template>
            </ListRow>
          </ListGroup>
        </section>

        <!-- EMT / interurbanos: resultados de línea por código -->
        <section v-if="showRoutes" :aria-label="t('transport.routesAria')" class="flex flex-col gap-3">
          <SkeletonList v-if="routes.loading.value && !routes.data.value" :rows="2" />
          <StateViews
            v-else-if="routes.error.value"
            :kind="routes.notStarted.value ? 'not-started' : 'error'"
            @retry="routes.run"
          />
          <StateViews v-else-if="routeResults.length === 0" kind="empty" />
          <ul v-else class="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            <li v-for="r in routeResults" :key="`${r.transport}-${r.routeId}`">
              <UiCard
                as="RouterLink"
                :to="`/ruta/${r.transport}/${encodeURIComponent(r.routeId)}`"
                padding="sm"
                interactive
                class="flex min-h-14 items-center gap-3 text-text no-underline"
              >
                <LineBadge :transport="r.transport" :line="r.code" size="lg" />
                <UiMarquee as="span" class="min-w-0 flex-1 font-semibold">{{ r.name }}</UiMarquee>
              </UiCard>
            </li>
          </ul>
        </section>

        <!-- Búsqueda de paradas por nombre / nº -->
        <section v-if="showStops" :aria-label="t('transport.stopsAria')" class="flex flex-col gap-3">
          <SkeletonList v-if="stops.loading.value && !stops.data.value" :rows="3" />
          <StateViews
            v-else-if="stops.error.value"
            :kind="stops.notStarted.value ? 'not-started' : 'error'"
            @retry="stops.run"
          />
          <StateViews v-else-if="stopResults.length === 0" kind="empty" />
          <ul v-else class="grid grid-cols-1 gap-3 md:grid-cols-2 lg:grid-cols-3">
            <li v-for="item in stopResults" :key="`${item.transport}-${item.stationId}`">
              <StopListItem :item="item" />
            </li>
          </ul>
        </section>
      </template>
    </div>

    <div v-else class="relative min-h-0 flex-1">
      <StopsMap
        ref="mapRef"
        :transports="mapTransports"
        :selected-key="selectedKey"
        locatable
        :user-location="geo.position.value"
        @select="selected = $event"
        @tap="selected = null"
        @locate="locate"
      />
      <p
        v-if="locateNotice"
        role="status"
        class="pointer-events-none absolute top-16 left-1/2 z-[500] -translate-x-1/2 rounded-full bg-surface px-3 py-1.5 whitespace-nowrap text-footnote shadow-float"
      >
        {{ locateNotice }}
      </p>
      <UiCard
        v-if="selected"
        variant="card"
        padding="none"
        class="absolute inset-x-4 bottom-4 z-[600] shadow-float"
      >
        <div class="flex justify-end px-2 pt-2">
          <button
            type="button"
            class="flex size-10 items-center justify-center rounded-full text-hint focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
            :aria-label="t('common.close')"
            @click="selected = null"
          >
            <X :size="20" aria-hidden="true" />
          </button>
        </div>
        <StopPeek :stop="selected" />
      </UiCard>
    </div>
  </section>
</template>
