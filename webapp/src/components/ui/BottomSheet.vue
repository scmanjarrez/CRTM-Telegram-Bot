<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { t } from "@/i18n";

export type SheetState = "peek" | "half" | "full";

const props = withDefaults(
  defineProps<{
    modelValue: SheetState;
    peekHeight?: number;
  }>(),
  { peekHeight: 140 },
);

const emit = defineEmits<{
  "update:modelValue": [value: SheetState];
}>();

const ORDER: readonly SheetState[] = ["peek", "half", "full"];
const SWIPE_VELOCITY = 0.5; // px/ms
const TAP_THRESHOLD = 4; // px

const desktopQuery = window.matchMedia("(min-width: 1024px)");
const desktop = ref(desktopQuery.matches);

const panel = ref<HTMLElement | null>(null);
const dragging = ref(false);
const dragPx = ref(0);

let startY = 0;
let startPx = 0;
let startState: SheetState = props.modelValue;
let lastY = 0;
let lastT = 0;
let velocity = 0;
let moved = false;

// Móvil: la hoja se apoya sobre la barra de navegación (--nav-h: 60px de barra + 12px de margen; el safe-area no se suma aquí).
const NAV_OFFSET_PX = 72;

function targetPx(state: SheetState): number {
  if (state === "peek") return props.peekHeight;
  if (state === "half") return window.innerHeight * 0.5 - (desktop.value ? 0 : NAV_OFFSET_PX / 2);
  return window.innerHeight * 0.88 - (desktop.value ? 0 : NAV_OFFSET_PX);
}

function nearest(px: number): SheetState {
  let best: SheetState = ORDER[0] ?? "peek";
  let bestDist = Number.POSITIVE_INFINITY;
  for (const state of ORDER) {
    const dist = Math.abs(targetPx(state) - px);
    if (dist < bestDist) {
      bestDist = dist;
      best = state;
    }
  }
  return best;
}

const transitionClass = computed(() =>
  dragging.value ? "" : "transition-[height] duration-200 ease-out motion-reduce:transition-none",
);

const heightStyle = computed(() => {
  if (desktop.value) return undefined;
  if (dragging.value) return { height: `${dragPx.value}px` };
  if (props.modelValue === "peek") return { height: `${props.peekHeight}px` };
  if (props.modelValue === "half") return { height: "50dvh" };
  return { height: "88dvh" };
});

function onPointerDown(e: PointerEvent): void {
  if (desktop.value || e.button !== 0) return;
  const zone = e.currentTarget as HTMLElement;
  // Los controles interactivos de la cabecera (p. ej. leyenda de Cerca) no deben iniciar arrastre ni alternar la hoja.
  const control = (e.target as HTMLElement).closest(
    "button, a, input, select, textarea, [data-no-drag]",
  );
  if (control && control !== zone) return;
  zone.setPointerCapture(e.pointerId);
  startY = e.clientY;
  lastY = e.clientY;
  lastT = e.timeStamp;
  velocity = 0;
  moved = false;
  startState = props.modelValue;
  startPx = panel.value?.getBoundingClientRect().height ?? targetPx(startState);
  dragPx.value = startPx;
  dragging.value = true;
}

function onPointerMove(e: PointerEvent): void {
  if (!dragging.value) return;
  const dy = e.clientY - startY;
  if (Math.abs(dy) > TAP_THRESHOLD) moved = true;
  const dt = Math.max(e.timeStamp - lastT, 1);
  // Positivo = hacia arriba (expandir).
  velocity = ((e.clientY - lastY) / dt) * -1;
  lastY = e.clientY;
  lastT = e.timeStamp;
  const min = props.peekHeight;
  const max = window.innerHeight * 0.88;
  dragPx.value = Math.min(Math.max(startPx - dy, min), max);
}

function endDrag(e: PointerEvent): void {
  const zone = e.currentTarget as HTMLElement;
  if (zone.hasPointerCapture(e.pointerId)) zone.releasePointerCapture(e.pointerId);
}

function onPointerUp(e: PointerEvent): void {
  if (!dragging.value) return;
  endDrag(e);
  dragging.value = false;

  let next: SheetState;
  if (!moved) {
    // Toque simple: alterna peek <-> half.
    next = startState === "peek" ? "half" : "peek";
  } else {
    const base = ORDER.indexOf(nearest(dragPx.value));
    if (Math.abs(velocity) > SWIPE_VELOCITY) {
      const idx = velocity > 0 ? Math.min(base + 1, ORDER.length - 1) : Math.max(base - 1, 0);
      next = ORDER[idx] ?? "peek";
    } else {
      next = nearest(dragPx.value);
    }
  }
  emit("update:modelValue", next);
}

function onPointerCancel(e: PointerEvent): void {
  if (!dragging.value) return;
  endDrag(e);
  dragging.value = false;
}

function onZoneKeydown(e: KeyboardEvent): void {
  if (desktop.value) return;
  if (e.key === "Enter" || e.key === " ") {
    e.preventDefault();
    emit("update:modelValue", props.modelValue === "peek" ? "half" : "peek");
  }
}

function onKeydown(e: KeyboardEvent): void {
  if (desktop.value) return;
  if (e.key === "Escape" && props.modelValue !== "peek") {
    emit("update:modelValue", "peek");
  }
}

// Deslizar hacia arriba sobre el contenido en peek expande la hoja (atajo; el asa sigue siendo el arrastre completo).
const BODY_EXPAND_PX = 24;
let touchStartY = 0;
let bodyExpanded = false;

function onBodyTouchStart(e: TouchEvent): void {
  if (desktop.value || props.modelValue !== "peek") return;
  touchStartY = e.touches[0]?.clientY ?? 0;
  bodyExpanded = false;
}

function onBodyTouchMove(e: TouchEvent): void {
  if (desktop.value || props.modelValue !== "peek" || bodyExpanded) return;
  const y = e.touches[0]?.clientY ?? touchStartY;
  if (touchStartY - y > BODY_EXPAND_PX) {
    bodyExpanded = true;
    emit("update:modelValue", "half");
  }
}

function onQueryChange(e: MediaQueryListEvent): void {
  desktop.value = e.matches;
  dragging.value = false;
}

onMounted(() => {
  desktopQuery.addEventListener("change", onQueryChange);
  window.addEventListener("keydown", onKeydown);
});

onBeforeUnmount(() => {
  desktopQuery.removeEventListener("change", onQueryChange);
  window.removeEventListener("keydown", onKeydown);
});
</script>

<template>
  <div
    ref="panel"
    :class="[
      'fixed inset-x-0 bottom-[var(--nav-h)] z-40 flex flex-col overflow-hidden rounded-t-[28px] bg-surface shadow-float supports-[backdrop-filter]:bg-material supports-[backdrop-filter]:backdrop-blur-xl',
      'lg:static lg:h-auto lg:rounded-card lg:shadow-card',
      transitionClass,
    ]"
    :style="heightStyle"
  >
    <div
      class="shrink-0 touch-none select-none lg:touch-auto"
      :class="desktop ? '' : 'cursor-grab active:cursor-grabbing'"
      :role="desktop ? undefined : 'button'"
      :tabindex="desktop ? undefined : 0"
      :aria-expanded="desktop ? undefined : modelValue !== 'peek'"
      :aria-label="t('ui.togglePanel')"
      @pointerdown="onPointerDown"
      @pointermove="onPointerMove"
      @pointerup="onPointerUp"
      @pointercancel="onPointerCancel"
      @keydown="onZoneKeydown"
    >
      <div class="flex min-h-6 items-center justify-center py-3 lg:hidden" aria-hidden="true">
        <span class="h-1.5 w-12 rounded-full bg-surface-3" />
      </div>
      <slot name="header" />
    </div>
    <div
      class="min-h-0 flex-1 overflow-y-auto overscroll-contain px-4"
      @touchstart.passive="onBodyTouchStart"
      @touchmove.passive="onBodyTouchMove"
    >
      <slot />
    </div>
  </div>
</template>
