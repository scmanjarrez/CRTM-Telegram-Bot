<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, onUpdated, ref } from "vue";

const props = withDefaults(
  defineProps<{
    as?: string;
  }>(),
  {
    as: "span",
  },
);

const SCROLL_SPEED = 70; // px/s
const HOLD_SECONDS = 0.7;
const EXTRA_PX = 16;
const FADE_PX = 8;

const root = ref<HTMLElement | null>(null);
const inner = ref<HTMLElement | null>(null);
const overflowing = ref(false);

let observer: ResizeObserver | null = null;
let anim: Animation | null = null;
let lastDiff = -1;

function stopAnimation(): void {
  anim?.cancel();
  anim = null;
}

function measure(): void {
  const rootEl = root.value;
  const innerEl = inner.value;
  if (!rootEl || !innerEl) {
    return;
  }
  const reduced = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  // El padding de fundido solo está aplicado en el DOM si la clase está puesta y no hay reduced-motion.
  // Se lee del DOM (no de overflowing.value) porque el re-render puede estar pendiente.
  const fadeApplied = rootEl.classList.contains("is-overflowing") && !reduced;
  const contentWidth = rootEl.clientWidth - (fadeApplied ? 2 * FADE_PX : 0);
  const diff = innerEl.scrollWidth - contentWidth;
  // El ancho de contenido es invariante al estado (padding y margen se compensan), así que
  // el mismo umbral sirve para entrar y salir: no hay parpadeo overflowing <-> no overflowing.
  const isOverflowing = diff > 1;
  overflowing.value = isOverflowing;
  // Evita reiniciar el movimiento en cada re-render del padre si nada ha cambiado.
  if (isOverflowing && anim && diff === lastDiff) {
    return;
  }
  lastDiff = diff;
  stopAnimation();
  if (!isOverflowing || reduced) {
    return;
  }
  const distance = diff + EXTRA_PX;
  const scroll = distance / SCROLL_SPEED;
  const total = 2 * scroll + 2 * HOLD_SECONDS;
  const holdEnd = HOLD_SECONDS / total;
  const scrollEnd = (HOLD_SECONDS + scroll) / total;
  const returnStart = (2 * HOLD_SECONDS + scroll) / total;
  const shifted = `translateX(-${distance}px)`;
  anim = innerEl.animate(
    [
      { offset: 0, transform: "translateX(0)", easing: "linear" },
      { offset: holdEnd, transform: "translateX(0)", easing: "ease-in-out" },
      { offset: scrollEnd, transform: shifted, easing: "linear" },
      { offset: returnStart, transform: shifted, easing: "ease-in-out" },
      { offset: 1, transform: "translateX(0)" },
    ],
    { duration: total * 1000, iterations: Infinity, delay: 300, fill: "backwards" },
  );
}

onMounted(() => {
  measure();
  nextTick(measure);
  if (document.fonts) {
    void document.fonts.ready.then(measure);
  }
  if (typeof ResizeObserver !== "undefined") {
    observer = new ResizeObserver(measure);
    if (root.value) {
      observer.observe(root.value);
    }
    if (inner.value) {
      observer.observe(inner.value);
    }
  }
});

onUpdated(measure);

onBeforeUnmount(() => {
  observer?.disconnect();
  observer = null;
  stopAnimation();
});
</script>

<template>
  <component
    :is="props.as"
    ref="root"
    :class="['ui-marquee', { 'is-overflowing': overflowing }]"
  >
    <span ref="inner" class="ui-marquee__inner">
      <slot />
    </span>
  </component>
</template>

<style scoped>
.ui-marquee {
  display: block;
  min-width: 0;
  max-width: 100%;
  overflow: hidden;
  white-space: nowrap;
}

.ui-marquee.is-overflowing {
  margin-inline: -8px;
  padding-inline: 8px;
  -webkit-mask-image: linear-gradient(to right, transparent, #000 8px, #000 calc(100% - 8px), transparent);
  mask-image: linear-gradient(to right, transparent, #000 8px, #000 calc(100% - 8px), transparent);
}

.ui-marquee__inner {
  display: inline-block;
}

.ui-marquee.is-overflowing .ui-marquee__inner {
  will-change: transform;
}

@media (prefers-reduced-motion: reduce) {
  .ui-marquee.is-overflowing {
    margin-inline: 0;
    padding-inline: 0;
    -webkit-mask-image: none;
    mask-image: none;
    text-overflow: ellipsis;
  }

  .ui-marquee.is-overflowing .ui-marquee__inner {
    will-change: auto;
  }
}
</style>
