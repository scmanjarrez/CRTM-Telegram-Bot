<script setup lang="ts">
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { RefreshCw } from "@lucide/vue";
import { haptic } from "@/telegram";
import { t } from "@/i18n";

const props = defineProps<{
  refresh: () => Promise<void>;
}>();

const THRESHOLD = 70;
const HOLD = 56;

const root = ref<HTMLDivElement | null>(null);
const dist = ref(0);
const dragging = ref(false);
const refreshing = ref(false);

let active = false;
let armed = false;
let startX = 0;
let startY = 0;
let overscrollTarget: HTMLElement | null = null;
let overscrollPrev = "";

const offset = computed<number>(() => {
  if (refreshing.value) return HOLD;
  if (dragging.value) return Math.pow(dist.value, 0.8);
  return 0;
});
const progress = computed<number>(() => Math.min(dist.value / THRESHOLD, 1));
const indicatorVisible = computed<boolean>(
  () => refreshing.value || (dragging.value && dist.value > 0),
);
const indicatorStyle = computed(() => ({
  transform: `translate(-50%, ${offset.value - HOLD}px)`,
}));
const iconStyle = computed(() =>
  refreshing.value ? undefined : { transform: `rotate(${progress.value * 360}deg)` },
);

function findScroller(el: HTMLElement | null): HTMLElement | null {
  let node = el?.parentElement ?? null;
  while (node && node !== document.body) {
    const { overflowY } = getComputedStyle(node);
    if (/(auto|scroll)/.test(overflowY) && node.scrollHeight > node.clientHeight) {
      return node;
    }
    node = node.parentElement;
  }
  return null;
}

function scrollTopNow(): number {
  const scroller = findScroller(root.value);
  return scroller ? scroller.scrollTop : window.scrollY;
}

function resetGesture(): void {
  active = false;
  armed = false;
  dragging.value = false;
  dist.value = 0;
}

function onTouchStart(e: TouchEvent): void {
  resetGesture();
  if (refreshing.value || e.touches.length !== 1) return;
  // Listas con scroll interno: el gesto es suyo, no un pull-to-refresh.
  if (e.target instanceof Element && e.target.closest("[data-no-ptr]")) return;
  const t = e.touches.item(0);
  if (!t || scrollTopNow() > 0) return;
  startX = t.clientX;
  startY = t.clientY;
  active = true;
}

function onTouchMove(e: TouchEvent): void {
  if (!active) return;
  const t = e.touches.item(0);
  if (!t || e.touches.length !== 1) {
    resetGesture();
    return;
  }
  const dy = t.clientY - startY;
  const dx = t.clientX - startX;
  if (!dragging.value && (dy <= 0 || Math.abs(dx) > dy)) {
    active = false;
    return;
  }
  dragging.value = true;
  dist.value = Math.max(dy, 0);
  const reached = dist.value >= THRESHOLD;
  if (reached && !armed) {
    armed = true;
    haptic("light");
  } else if (!reached) {
    armed = false;
  }
}

async function runRefresh(): Promise<void> {
  refreshing.value = true;
  try {
    await props.refresh();
  } catch {
    // Un fallo de refresh no debe romper la vista; lo gestiona quien llama.
  } finally {
    refreshing.value = false;
  }
}

function onTouchEnd(): void {
  const trigger = active && armed;
  resetGesture();
  if (trigger) void runRefresh();
}

function onTouchCancel(): void {
  resetGesture();
}

onMounted(() => {
  const el = root.value;
  if (!el) return;
  el.addEventListener("touchstart", onTouchStart, { passive: true });
  el.addEventListener("touchmove", onTouchMove, { passive: true });
  el.addEventListener("touchend", onTouchEnd, { passive: true });
  el.addEventListener("touchcancel", onTouchCancel, { passive: true });
  overscrollTarget = findScroller(el) ?? document.documentElement;
  overscrollPrev = overscrollTarget.style.overscrollBehaviorY;
  overscrollTarget.style.overscrollBehaviorY = "contain";
});

onBeforeUnmount(() => {
  const el = root.value;
  if (el) {
    el.removeEventListener("touchstart", onTouchStart);
    el.removeEventListener("touchmove", onTouchMove);
    el.removeEventListener("touchend", onTouchEnd);
    el.removeEventListener("touchcancel", onTouchCancel);
  }
  if (overscrollTarget) {
    overscrollTarget.style.overscrollBehaviorY = overscrollPrev;
  }
});
</script>

<template>
  <div ref="root" class="relative">
    <div
      role="status"
      :aria-label="refreshing ? t('ui.refreshing') : t('ui.pullToRefresh')"
      :aria-hidden="!indicatorVisible"
      class="pointer-events-none absolute left-1/2 top-0 z-10 flex size-11 items-center justify-center rounded-full bg-surface text-brand shadow-float transition-[transform,opacity] duration-200 ease-out motion-reduce:transition-none"
      :class="indicatorVisible ? 'opacity-100' : 'opacity-0'"
      :style="indicatorStyle"
    >
      <RefreshCw
        :size="20"
        aria-hidden="true"
        class="motion-reduce:animate-none"
        :class="refreshing ? 'animate-spin' : ''"
        :style="iconStyle"
      />
    </div>
    <div
      :class="dragging ? 'transition-none' : 'transition-transform duration-200 ease-out motion-reduce:transition-none'"
      :style="{ transform: `translateY(${offset}px)` }"
    >
      <slot />
    </div>
  </div>
</template>
