<script setup lang="ts">
import { LocateFixed } from "@lucide/vue";
import { h, onBeforeUnmount, onMounted, ref, render, watch } from "vue";
import type * as Leaflet from "leaflet";
import type { Transport } from "@/api/types";
import { TRANSPORT_COLOR, TRANSPORT_ICON } from "@/lib/transports";

export interface MapMarker {
  id: string;
  lat: number;
  lon: number;
  label?: string;
  kind?: "stop" | "me" | "selected";
  transport?: Transport;
}

export interface MapSearchPoint {
  lat: number;
  lon: number;
  radiusM?: number;
}

const BRAND = "#2347E8";
const TOOLTIP_OPTIONS: Leaflet.TooltipOptions = {
  permanent: true,
  direction: "top",
  offset: [0, -22] as [number, number],
  className: "crtm-tip",
};
const TILE_LIGHT = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const TILE_ATTRIBUTION = "© OpenStreetMap";

const props = withDefaults(
  defineProps<{
    markers: MapMarker[];
    line?: [number, number][];
    heightClass?: string;
    interactive?: boolean;
    selectedId?: string;
    userLocation?: { lat: number; lon: number } | null;
    fitPadding?: { top: number; right: number; bottom: number; left: number };
    rounded?: boolean;
    searchPoint?: MapSearchPoint | null;
    center?: { lat: number; lon: number };
    zoom?: number;
    fit?: boolean;
    showLabel?: boolean;
  }>(),
  {
    line: () => [],
    heightClass: "h-56",
    interactive: true,
    userLocation: null,
    fitPadding: () => ({ top: 40, right: 40, bottom: 40, left: 40 }),
    rounded: true,
    searchPoint: null,
    center: () => ({ lat: 40.4168, lon: -3.7038 }),
    zoom: 13,
    fit: true,
    showLabel: true,
  },
);

const emit = defineEmits<{
  select: [id: string];
  tap: [pos: { lat: number; lon: number }];
  moveend: [view: { lat: number; lon: number; zoom: number }];
}>();

const container = ref<HTMLDivElement | null>(null);
const failed = ref(false);

let lib: typeof Leaflet | null = null;
let map: Leaflet.Map | null = null;
let tiles: Leaflet.TileLayer | null = null;
let overlay: Leaflet.LayerGroup | null = null;
let markerRefs = new Map<string, { marker: Leaflet.Marker; data: MapMarker }>();
let themeObserver: MutationObserver | null = null;
let darkQuery: MediaQueryList | null = null;
let resizeObserver: ResizeObserver | null = null;
let programmatic = false;
let unmounted = false;
let userMoved = false;
let lastFit: { points: [number, number][]; animate: boolean } | null = null;

function isSelected(marker: MapMarker): boolean {
  return marker.kind === "selected" || marker.id === props.selectedId;
}

function isDark(): boolean {
  const theme = document.documentElement.dataset.theme;
  if (theme === undefined) return window.matchMedia("(prefers-color-scheme: dark)").matches;
  return theme === "dark";
}

function makeTiles(l: typeof Leaflet): Leaflet.TileLayer {
  return l.tileLayer(TILE_LIGHT, {
    maxZoom: 19,
    attribution: TILE_ATTRIBUTION,
    className: "crtm-tiles",
  });
}

function syncTheme(): void {
  const m = map;
  const l = lib;
  if (!m || !l) return;
  m.getContainer().classList.toggle("crtm-dark-tiles", isDark());
  tiles ??= makeTiles(l).addTo(m);
}

// HTML del icono de transporte en blanco, cacheado por transporte y tamaño.
const iconHtmlCache = new Map<string, string>();

function transportIconHtml(transport: Transport, iconSize: number): string {
  const key = `${transport}:${iconSize}`;
  const cached = iconHtmlCache.get(key);
  if (cached !== undefined) return cached;
  const el = document.createElement("div");
  render(h(TRANSPORT_ICON[transport], { size: iconSize, color: "white", "stroke-width": 2.5 }), el);
  const html = el.innerHTML;
  render(null, el);
  iconHtmlCache.set(key, html);
  return html;
}

function stopIcon(l: typeof Leaflet, marker: MapMarker | undefined, selected: boolean): Leaflet.DivIcon {
  // Con muchas paradas, las no seleccionadas usan un punto compacto sin icono para evitar solapes.
  if (!selected && props.markers.length > 12) {
    const color = marker?.transport === undefined ? BRAND : TRANSPORT_COLOR[marker.transport];
    return l.divIcon({
      className: "crtm-marker",
      html: `<div class="rounded-full border-2 border-white shadow-float" style="width:14px;height:14px;background-color:${color}"></div>`,
      iconSize: [14, 14],
      iconAnchor: [7, 7],
    });
  }
  if (marker?.transport === undefined) {
    const size = selected ? 32 : 24;
    const cls = selected ? "h-8 w-8 ring-4 ring-brand-pastel crtm-pop" : "h-6 w-6";
    return l.divIcon({
      className: "crtm-marker",
      html: `<div class="flex cursor-pointer items-center justify-center rounded-full border-2 border-white bg-brand shadow-float ${cls}"></div>`,
      iconSize: [size, size],
      iconAnchor: [size / 2, size / 2],
    });
  }
  const size = selected ? 38 : 28;
  const iconSize = selected ? 18 : 14;
  const color = TRANSPORT_COLOR[marker.transport];
  const cls = selected ? "ring-4 ring-brand-pastel crtm-pop" : "";
  return l.divIcon({
    className: "crtm-marker",
    html: `<div class="flex cursor-pointer items-center justify-center rounded-full border-2 border-white shadow-float ${cls}" style="width:${size}px;height:${size}px;background-color:${color}">${transportIconHtml(marker.transport, iconSize)}</div>`,
    iconSize: [size, size],
    iconAnchor: [size / 2, size / 2],
  });
}

// Etiqueta permanente solo en la parada seleccionada (si showLabel lo permite).
function syncTooltip(marker: Leaflet.Marker, data: MapMarker): void {
  marker.unbindTooltip();
  if (props.showLabel && isSelected(data) && data.label) {
    marker.bindTooltip(data.label, TOOLTIP_OPTIONS);
  }
}

function searchIcon(l: typeof Leaflet): Leaflet.DivIcon {
  return l.divIcon({
    className: "crtm-marker",
    html: '<div class="h-5 w-5 rounded-full border-2 border-white bg-brand shadow-float ring-4 ring-brand/30"></div>',
    iconSize: [20, 20],
    iconAnchor: [10, 10],
  });
}

function userIcon(l: typeof Leaflet): Leaflet.DivIcon {
  return l.divIcon({
    className: "crtm-me-icon",
    html: '<div class="crtm-me" role="img" aria-label="Tu ubicación"></div>',
    iconSize: [22, 22],
    iconAnchor: [11, 11],
  });
}

function restyle(): void {
  const l = lib;
  if (!l) return;
  for (const ref of markerRefs.values()) {
    ref.marker.setIcon(stopIcon(l, ref.data, isSelected(ref.data)));
    syncTooltip(ref.marker, ref.data);
  }
}

function collectPoints(): [number, number][] {
  const points: [number, number][] = props.markers.map((m): [number, number] => [m.lat, m.lon]);
  if (props.userLocation) points.push([props.userLocation.lat, props.userLocation.lon]);
  for (const point of props.line) points.push(point);
  if (props.searchPoint) points.push([props.searchPoint.lat, props.searchPoint.lon]);
  return points;
}

// Marks the next moveend as programmatic so it is not emitted as user movement.
// Any user pointer/wheel input clears the flag (see onMounted).
function moveProgrammatically(move: () => void): void {
  programmatic = true;
  move();
}

function fitTo(points: [number, number][], animate: boolean): void {
  const m = map;
  const l = lib;
  if (!m || !l || points.length === 0) return;
  lastFit = { points, animate };
  const [first] = points;
  if (points.length === 1 && first) {
    moveProgrammatically(() => {
      m.invalidateSize({ animate: false });
      m.setView(first, 15, { animate });
    });
    return;
  }
  const pad = props.fitPadding;
  const bounds = l.latLngBounds(points);
  moveProgrammatically(() => {
    m.invalidateSize({ animate: false });
    m.fitBounds(bounds, {
      paddingTopLeft: [pad.left, pad.top],
      paddingBottomRight: [pad.right, pad.bottom],
      maxZoom: 16,
      animate,
    });
  });
}

function paint(): void {
  const l = lib;
  const layer = overlay;
  if (!map || !l || !layer) return;

  layer.clearLayers();
  markerRefs = new Map();

  if (props.line.length > 0) {
    layer.addLayer(
      l.polyline(props.line, { color: BRAND, weight: 4, lineJoin: "round", lineCap: "round" }),
    );
  }

  if (props.searchPoint) {
    const sp = props.searchPoint;
    if (sp.radiusM) {
      layer.addLayer(
        l.circle([sp.lat, sp.lon], {
          radius: sp.radiusM,
          color: BRAND,
          weight: 2,
          fillColor: BRAND,
          fillOpacity: 0.12,
          interactive: false,
        }),
      );
    }
    layer.addLayer(
      l.marker([sp.lat, sp.lon], { icon: searchIcon(l), interactive: false, keyboard: false }),
    );
  }

  for (const marker of props.markers) {
    if (marker.kind === "me") {
      layer.addLayer(
        l.marker([marker.lat, marker.lon], {
          icon: userIcon(l),
          interactive: false,
          keyboard: false,
        }),
      );
      continue;
    }
    const stop = l.marker([marker.lat, marker.lon], {
      icon: stopIcon(l, marker, isSelected(marker)),
      title: marker.label ?? marker.id,
      keyboard: true,
    });
    stop.on("click", () => emit("select", marker.id));
    markerRefs.set(marker.id, { marker: stop, data: marker });
    layer.addLayer(stop);
    syncTooltip(stop, marker);
  }

  if (props.userLocation) {
    layer.addLayer(
      l.marker([props.userLocation.lat, props.userLocation.lon], {
        icon: userIcon(l),
        interactive: false,
        keyboard: false,
      }),
    );
  }

  if (props.fit) fitTo(collectPoints(), false);
}

function currentView(): { lat: number; lon: number; zoom: number } | null {
  if (!map) return null;
  const c = map.getCenter();
  return { lat: c.lat, lon: c.lng, zoom: map.getZoom() };
}

function recenter(): void {
  const m = map;
  if (!m) return;
  const points = collectPoints();
  if (points.length > 0) {
    fitTo(points, true);
    return;
  }
  moveProgrammatically(() => m.setView([props.center.lat, props.center.lon], props.zoom, { animate: true }));
}

onMounted(async () => {
  if (!container.value) return;
  try {
    const l = await import("leaflet");
    await import("leaflet/dist/leaflet.css");
    if (unmounted || !container.value) return;

    const interactive = props.interactive;
    const m = l.map(container.value, {
      zoomControl: false,
      center: [props.center.lat, props.center.lon],
      zoom: props.zoom,
      dragging: interactive,
      touchZoom: interactive,
      scrollWheelZoom: interactive,
      doubleClickZoom: interactive,
      boxZoom: interactive,
      keyboard: interactive,
      tapTolerance: 15,
      zoomSnap: 0.5,
    });
    if (interactive) l.control.zoom({ position: "bottomright" }).addTo(m);

    lib = l;
    map = m;
    overlay = l.layerGroup().addTo(m);
    syncTheme();

    const element = m.getContainer();
    const userTakeover = (): void => {
      programmatic = false;
      userMoved = true;
    };
    element.addEventListener("pointerdown", userTakeover);
    element.addEventListener("wheel", userTakeover, { passive: true });

    m.on("moveend", () => {
      if (programmatic) {
        programmatic = false;
        return;
      }
      const view = currentView();
      if (view) emit("moveend", view);
    });

    m.on("click", (event: Leaflet.LeafletMouseEvent) => {
      if (!interactive) return;
      emit("tap", { lat: event.latlng.lat, lon: event.latlng.lng });
    });

    resizeObserver = new ResizeObserver(() => {
      const current = map;
      if (!current) return;
      current.invalidateSize();
      if (!userMoved && lastFit) fitTo(lastFit.points, false);
    });
    resizeObserver.observe(container.value);

    themeObserver = new MutationObserver(syncTheme);
    themeObserver.observe(document.documentElement, {
      attributes: true,
      attributeFilter: ["data-theme"],
    });
    darkQuery = window.matchMedia("(prefers-color-scheme: dark)");
    darkQuery.addEventListener("change", syncTheme);

    paint();
  } catch {
    failed.value = true;
    map = null;
  }
});

watch(
  () => [props.markers, props.line, props.userLocation, props.searchPoint, props.fit],
  () => {
    paint();
  },
  { deep: true },
);

watch(
  () => props.showLabel,
  () => restyle(),
);

watch(
  () => props.selectedId,
  (id) => {
    restyle();
    const m = map;
    const target = props.markers.find((marker) => marker.id === id);
    if (!id || !target || !m) return;
    moveProgrammatically(() => m.panTo([target.lat, target.lon], { animate: true }));
  },
);

function flyTo(lat: number, lon: number, zoom?: number): void {
  const m = map;
  if (!m) return;
  const targetZoom = zoom ?? m.getZoom();
  moveProgrammatically(() => m.flyTo([lat, lon], targetZoom, { duration: 0.6 }));
}

function getCenter(): { lat: number; lon: number } | null {
  const view = currentView();
  return view ? { lat: view.lat, lon: view.lon } : null;
}

defineExpose({ flyTo, getCenter });

onBeforeUnmount(() => {
  unmounted = true;
  themeObserver?.disconnect();
  themeObserver = null;
  darkQuery?.removeEventListener("change", syncTheme);
  darkQuery = null;
  resizeObserver?.disconnect();
  resizeObserver = null;
  map?.remove();
  map = null;
  tiles = null;
  overlay = null;
  markerRefs = new Map();
  lib = null;
  programmatic = false;
});
</script>

<template>
  <div
    class="relative w-full overflow-hidden bg-surface-2"
    :class="[heightClass, rounded ? 'rounded-card shadow-card' : '']"
  >
    <div ref="container" class="h-full w-full" />
    <p
      v-if="failed"
      class="absolute inset-0 flex items-center justify-center p-4 text-center text-sm text-hint"
      role="status"
    >
      Mapa no disponible
    </p>
    <button
      v-else
      type="button"
      class="absolute right-3 bottom-20 z-[500] flex h-11 w-11 items-center justify-center rounded-full bg-surface text-text shadow-float outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
      aria-label="Centrar mapa"
      title="Centrar mapa"
      @click="recenter"
    >
      <LocateFixed :size="20" aria-hidden="true" />
    </button>
  </div>
</template>

<style>
.crtm-dark-tiles .crtm-tiles {
  filter: invert(1) grayscale(1) brightness(0.85) contrast(0.9);
}

@media (max-width: 1023px) {
  .leaflet-control-zoom {
    display: none;
  }
}

.crtm-me {
  position: relative;
  width: 16px;
  height: 16px;
  border-radius: 9999px;
  background: #2563eb;
  border: 3px solid #ffffff;
  box-shadow: 0 1px 4px rgba(0, 0, 0, 0.3);
}

.crtm-me::before {
  content: "";
  position: absolute;
  inset: -3px;
  border-radius: inherit;
  background: #2563eb;
  opacity: 0.5;
  animation: crtm-pulse 2s ease-out infinite;
}

.crtm-pop {
  animation: crtm-pop 0.35s cubic-bezier(0.2, 0.9, 0.3, 1.3) both;
}

.crtm-tip {
  font-weight: 700;
  font-size: 12px;
  border-radius: 9999px;
  padding: 4px 10px;
  border: 0;
  box-shadow: 0 4px 12px rgb(0 0 0 / 0.2);
  max-width: 220px;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.crtm-tip::before {
  display: none;
}

@keyframes crtm-pulse {
  from {
    transform: scale(1);
    opacity: 0.6;
  }
  to {
    transform: scale(2.6);
    opacity: 0;
  }
}

@keyframes crtm-pop {
  from {
    transform: scale(0.4);
    opacity: 0;
  }
  to {
    transform: scale(1);
    opacity: 1;
  }
}

@media (prefers-reduced-motion: reduce) {
  .crtm-me::before,
  .crtm-pop {
    animation: none;
  }
}
</style>
