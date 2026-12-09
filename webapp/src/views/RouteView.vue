<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api, ApiError } from "@/api/client";
import type { RouteVariantDto } from "@/api/types";
import { useAsync } from "@/composables/useAsync";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import LineBadge from "@/components/LineBadge.vue";
import MiniMap from "@/components/MiniMap.vue";
import type { MapMarker } from "@/components/MiniMap.vue";
import RouteDiagram from "@/components/RouteDiagram.vue";
import UiButton from "@/components/ui/UiButton.vue";
import UiCard from "@/components/ui/UiCard.vue";
import UiMarquee from "@/components/ui/UiMarquee.vue";
import PageHeader from "@/components/ui/PageHeader.vue";
import SegmentedControl from "@/components/ui/SegmentedControl.vue";
import { isTransport, stopPath } from "@/lib/transports";
import { t } from "@/i18n";

const route = useRoute();
const router = useRouter();

const routeParams = computed(() => ({
  t: String(route.params.t),
  routeId: String(route.params.routeId),
}));

const load = useAsync(() => {
  const { t: transport, routeId } = routeParams.value;
  if (!isTransport(transport)) {
    return Promise.reject(new ApiError(404, "not_found", t("route.notFound")));
  }
  return api.route(transport, routeId);
});

// Sentido elegido por el usuario; null = primera variante.
const selectedDirection = ref<number | null>(null);
// Parada resaltada (desde el mapa o el diagrama); null = ninguna.
const selectedStopId = ref<string | null>(null);

watch(
  () => [routeParams.value.t, routeParams.value.routeId],
  () => {
    selectedDirection.value = null;
    selectedStopId.value = null;
    void load.run();
  },
);

const notFound = computed(() => load.error.value?.status === 404);

const variant = computed<RouteVariantDto | null>(() => {
  const data = load.data.value;
  if (!data || data.variants.length === 0) return null;
  return (
    data.variants.find((v) => v.direction === selectedDirection.value) ??
    data.variants[0]
  );
});

const markers = computed<MapMarker[]>(() => {
  const transportCode = routeParams.value.t;
  const transport = isTransport(transportCode) ? transportCode : undefined;
  return (variant.value?.stops ?? []).map((stop) => ({
    id: String(stop.id),
    lat: stop.lat,
    lon: stop.lon,
    label: stop.name,
    kind: "stop",
    transport,
  }));
});

const line = computed<[number, number][]>(() =>
  (variant.value?.stops ?? []).map((stop): [number, number] => [stop.lat, stop.lon]),
);

const directionOptions = computed(() =>
  (load.data.value?.variants ?? []).map((v) => ({
    value: String(v.direction),
    label: v.headsign,
  })),
);

const selectedDirectionValue = computed<string>({
  get: () => String(variant.value?.direction ?? ""),
  set: (value: string) => selectDirection(Number(value)),
});

const selectedStop = computed(
  () =>
    variant.value?.stops.find((stop) => String(stop.id) === selectedStopId.value) ??
    null,
);

const activeStopNumber = computed<number | undefined>(() =>
  selectedStop.value ? selectedStop.value.id : undefined,
);

const diagramRef = ref<HTMLDivElement | null>(null);

function selectDirection(direction: number): void {
  selectedDirection.value = direction;
  selectedStopId.value = null;
}

// Marcador del mapa: resalta la parada en el diagrama y hace scroll hasta ella.
async function onMarkerSelect(id: string): Promise<void> {
  selectedStopId.value = id;
  await nextTick();
  diagramRef.value
    ?.querySelector('[aria-current="step"]')
    ?.scrollIntoView({ block: "center", behavior: "smooth" });
}

// Parada del diagrama: solo la selecciona; la navegacion va por el boton «Ver parada».
function onDiagramClick(event: MouseEvent): void {
  const anchor = (event.target as Element | null)?.closest("a[href]");
  if (!anchor) return;
  event.preventDefault();
  const id = decodeURIComponent(anchor.getAttribute("href")?.split("/").pop() ?? "");
  if (id.length > 0) selectedStopId.value = id;
}

function openStop(id: string): void {
  const data = load.data.value;
  if (!data) return;
  void router.push(stopPath(data.transport, id));
}

// Igual que App.vue: vuelve atrás si hay historial de la app, si no a Inicio.
function goBack(): void {
  const previous: unknown = window.history.state?.back;
  if (typeof previous === "string") {
    router.back();
  } else {
    void router.push("/");
  }
}
</script>

<template>
  <section class="flex flex-col gap-4 pb-6 lg:grid lg:grid-cols-[1fr_440px] lg:items-start lg:gap-6 lg:p-6">
    <PageHeader
      mode="nav"
      back
      :title="load.data.value?.name ?? t('route.title')"
      class="lg:col-span-2"
      @back="goBack"
    />

    <SkeletonList
      v-if="load.loading.value && !load.data.value"
      :rows="3"
      class="lg:col-span-2"
    />

    <StateViews
      v-else-if="notFound"
      kind="empty"
      :message="t('route.notFound')"
      class="lg:col-span-2"
    />

    <StateViews
      v-else-if="load.error.value"
      :kind="load.notStarted.value ? 'not-started' : 'error'"
      class="lg:col-span-2"
      @retry="load.run"
    />

    <template v-else-if="load.data.value">
      <div class="flex items-center gap-3 px-4 lg:col-span-2 lg:px-0">
        <LineBadge
          :transport="load.data.value.transport"
          :line="load.data.value.code"
          size="lg"
          class="shrink-0"
        />
      </div>

      <StateViews
        v-if="!variant"
        kind="empty"
        :message="t('route.noStops')"
        class="lg:col-span-2"
      />

      <template v-else>
        <div class="px-4 lg:sticky lg:top-6 lg:px-0">
          <div class="overflow-hidden rounded-[20px] shadow-card">
            <MiniMap
              :markers="markers"
              :line="line"
              :selected-id="selectedStopId ?? undefined"
              height-class="h-56 lg:h-[calc(100dvh-8rem)]"
              rounded
              class="transition-all duration-300"
              @select="onMarkerSelect"
            />
          </div>
        </div>

        <div
          class="flex flex-col gap-4 px-4 lg:max-h-[calc(100dvh-8rem)] lg:overflow-y-auto lg:px-0 lg:pr-1"
        >
          <div
            v-if="load.data.value.variants.length > 1"
            class="sticky top-0 z-10 -mx-1 flex flex-col gap-2 bg-bg px-1 py-2"
          >
            <p class="text-footnote text-hint">{{ t("route.direction") }}</p>
            <SegmentedControl
              v-model="selectedDirectionValue"
              :options="directionOptions"
              :aria-label="t('route.directionAria')"
              class="flex w-full [&>button]:flex-1"
            />
          </div>

          <UiCard
            v-if="selectedStop"
            padding="sm"
            class="flex items-center justify-between gap-3"
          >
            <UiMarquee as="span" class="min-w-0 flex-1 text-sm font-semibold text-text">
              {{ selectedStop.name }}
            </UiMarquee>
            <UiButton size="sm" class="shrink-0" @click="openStop(String(selectedStop.id))">
              {{ t("route.viewStop") }}
            </UiButton>
          </UiCard>

          <div>
            <p class="mb-2 text-footnote text-hint">
              {{ t("route.stopsCount", { count: variant.stops.length }) }}
            </p>
            <UiCard variant="panel">
              <div ref="diagramRef" @click.capture="onDiagramClick">
                <RouteDiagram
                  :stops="variant.stops"
                  :transport="load.data.value.transport"
                  :line="load.data.value.code"
                  :active-id="activeStopNumber"
                />
              </div>
            </UiCard>
          </div>
        </div>
      </template>
    </template>
  </section>
</template>
