<script setup lang="ts">
import { Maximize } from "@lucide/vue";
import { onBeforeUnmount, onMounted, ref, watch } from "vue";
import type * as Leaflet from "leaflet";
import { t } from "@/i18n";

const props = defineProps<{
  src: string;
  width: number;
  height: number;
  alt: string;
}>();

const MARGIN_RATIO = 0.5;

const container = ref<HTMLDivElement | null>(null);
const failed = ref(false);

let lib: typeof Leaflet | null = null;
let map: Leaflet.Map | null = null;
let overlay: Leaflet.ImageOverlay | null = null;
let resizeObserver: ResizeObserver | null = null;
let unmounted = false;

function imageBounds(): Leaflet.LatLngBoundsExpression {
  return [
    [0, 0],
    [props.height, props.width],
  ];
}

function paddedBounds(): Leaflet.LatLngBoundsExpression {
  const mx = props.width * MARGIN_RATIO;
  const my = props.height * MARGIN_RATIO;
  return [
    [-my, -mx],
    [props.height + my, props.width + mx],
  ];
}

function fit(): void {
  const m = map;
  if (!m) return;
  m.invalidateSize({ animate: false });
  m.fitBounds(imageBounds(), { animate: true });
}

function placeOverlay(): void {
  const m = map;
  const l = lib;
  if (!m || !l) return;
  overlay?.remove();
  overlay = l.imageOverlay(props.src, imageBounds(), { alt: props.alt }).addTo(m);
  m.setMaxBounds(paddedBounds());
  fit();
}

onMounted(async () => {
  if (!container.value) return;
  try {
    const l = await import("leaflet");
    await import("leaflet/dist/leaflet.css");
    if (unmounted || !container.value) return;

    const m = l.map(container.value, {
      crs: l.CRS.Simple,
      minZoom: -3,
      maxZoom: 2,
      zoomSnap: 0,
      zoomControl: false,
      attributionControl: false,
      center: [props.height / 2, props.width / 2],
      zoom: 0,
    });

    lib = l;
    map = m;
    placeOverlay();

    resizeObserver = new ResizeObserver(() => {
      map?.invalidateSize({ animate: false });
    });
    resizeObserver.observe(container.value);
  } catch {
    failed.value = true;
    map = null;
  }
});

watch(
  () => [props.src, props.width, props.height] as const,
  () => {
    if (map && lib) placeOverlay();
  },
);

defineExpose({ fit });

onBeforeUnmount(() => {
  unmounted = true;
  resizeObserver?.disconnect();
  resizeObserver = null;
  map?.remove();
  map = null;
  overlay = null;
  lib = null;
});
</script>

<template>
  <div class="relative h-full w-full overflow-hidden bg-surface-2">
    <div ref="container" class="h-full w-full" role="img" :aria-label="alt" />
    <p
      v-if="failed"
      class="absolute inset-0 flex items-center justify-center p-4 text-center text-sm text-hint"
      role="status"
    >
      {{ t("planviewer.unavailable") }}
    </p>
    <button
      v-else
      type="button"
      class="absolute right-3 bottom-6 z-[500] flex h-11 w-11 items-center justify-center rounded-full bg-surface text-text shadow-float outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
      :aria-label="t('planviewer.fit')"
      :title="t('planviewer.fitTitle')"
      @click="fit"
    >
      <Maximize :size="20" aria-hidden="true" />
    </button>
  </div>
</template>
