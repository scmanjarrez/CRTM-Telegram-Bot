// Base de mapa Leaflet compartida: import perezoso, tiles OSM, tema oscuro,
// ResizeObserver y limpieza. Sin marcadores ni lógica de dominio.
// NOTA: MiniMap.vue duplica esta lógica hasta un refactor posterior (R5).
import { onBeforeUnmount, onMounted, ref, shallowRef, type Ref, type ShallowRef } from "vue";
import type * as Leaflet from "leaflet";

export interface LeafletBaseOptions {
  center: { lat: number; lon: number };
  zoom: number;
  interactive?: boolean;
  preferCanvas?: boolean;
  zoomPosition?: "topleft" | "topright" | "bottomleft" | "bottomright";
}

export interface LeafletBase {
  lib: ShallowRef<typeof Leaflet | null>;
  map: ShallowRef<Leaflet.Map | null>;
  ready: Ref<boolean>;
  failed: Ref<boolean>;
  recenter: (lat: number, lon: number, zoom?: number) => void;
}

const TILE_LIGHT = "https://tile.openstreetmap.org/{z}/{x}/{y}.png";
const TILE_ATTRIBUTION = "© OpenStreetMap";

function isDark(): boolean {
  const theme = document.documentElement.dataset.theme;
  if (theme === undefined) return window.matchMedia("(prefers-color-scheme: dark)").matches;
  return theme === "dark";
}

export function useLeafletBase(
  container: Ref<HTMLElement | null>,
  opts: LeafletBaseOptions,
): LeafletBase {
  const lib = shallowRef<typeof Leaflet | null>(null);
  const map = shallowRef<Leaflet.Map | null>(null);
  const ready = ref(false);
  const failed = ref(false);

  let tiles: Leaflet.TileLayer | null = null;
  let themeObserver: MutationObserver | null = null;
  let darkQuery: MediaQueryList | null = null;
  let resizeObserver: ResizeObserver | null = null;
  let disposed = false;

  function syncTheme(): void {
    const m = map.value;
    const l = lib.value;
    if (!m || !l) return;
    m.getContainer().classList.toggle("crtm-dark-tiles", isDark());
    if (!tiles) {
      tiles = l
        .tileLayer(TILE_LIGHT, {
          maxZoom: 19,
          attribution: TILE_ATTRIBUTION,
          className: "crtm-tiles",
        })
        .addTo(m);
    }
  }

  function recenter(lat: number, lon: number, zoom?: number): void {
    const m = map.value;
    if (!m) return;
    m.setView([lat, lon], zoom ?? m.getZoom(), { animate: true });
  }

  onMounted(async () => {
    if (!container.value) return;
    try {
      const l = await import("leaflet");
      await import("leaflet/dist/leaflet.css");
      if (disposed || !container.value) return;

      const interactive = opts.interactive ?? true;
      const m = l.map(container.value, {
        zoomControl: false,
        attributionControl: true,
        center: [opts.center.lat, opts.center.lon],
        zoom: opts.zoom,
        dragging: interactive,
        touchZoom: interactive,
        scrollWheelZoom: interactive,
        doubleClickZoom: interactive,
        boxZoom: interactive,
        keyboard: interactive,
        tapTolerance: 15,
        zoomSnap: 0.5,
        preferCanvas: opts.preferCanvas ?? false,
      });
      if (interactive)
        l.control.zoom({ position: opts.zoomPosition ?? "bottomright" }).addTo(m);

      lib.value = l;
      map.value = m;
      syncTheme();

      resizeObserver = new ResizeObserver(() => {
        map.value?.invalidateSize();
      });
      resizeObserver.observe(container.value);

      themeObserver = new MutationObserver(syncTheme);
      themeObserver.observe(document.documentElement, {
        attributes: true,
        attributeFilter: ["data-theme"],
      });
      darkQuery = window.matchMedia("(prefers-color-scheme: dark)");
      darkQuery.addEventListener("change", syncTheme);

      ready.value = true;
    } catch {
      failed.value = true;
      map.value = null;
    }
  });

  onBeforeUnmount(() => {
    disposed = true;
    themeObserver?.disconnect();
    themeObserver = null;
    darkQuery?.removeEventListener("change", syncTheme);
    darkQuery = null;
    resizeObserver?.disconnect();
    resizeObserver = null;
    map.value?.remove();
    map.value = null;
    tiles = null;
    lib.value = null;
    ready.value = false;
  });

  return { lib, map, ready, failed, recenter };
}
