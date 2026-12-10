<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    variant?: "primary" | "secondary" | "ghost" | "danger";
    size?: "sm" | "md" | "lg";
    loading?: boolean;
    block?: boolean;
    disabled?: boolean;
    type?: "button" | "submit";
  }>(),
  {
    variant: "primary",
    size: "md",
    loading: false,
    block: false,
    disabled: false,
    type: "button",
  },
);

const variantClass = computed(() => {
  switch (props.variant) {
    case "secondary":
      return "bg-surface-2 text-text rounded-[14px]";
    case "ghost":
      return "bg-transparent text-brand rounded-[14px]";
    case "danger":
      return "bg-surface-2 text-danger rounded-[14px]";
    default:
      return "bg-brand-pastel text-on-brand-pastel rounded-full";
  }
});

const sizeClass = computed(() => {
  switch (props.size) {
    case "sm":
      return "min-h-9 px-3 text-sm";
    case "lg":
      return "min-h-12 px-6 text-base";
    default:
      return "min-h-11 px-4";
  }
});
</script>

<template>
  <button
    :type="props.type"
    :disabled="props.disabled || props.loading"
    :aria-disabled="props.disabled || props.loading ? 'true' : undefined"
    :aria-busy="props.loading ? 'true' : undefined"
    :class="[
      'inline-flex items-center justify-center gap-2 font-semibold transition duration-150 ease-out active:scale-[0.98] active:opacity-80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel disabled:opacity-50 disabled:pointer-events-none motion-reduce:transition-none motion-reduce:active:scale-100',
      variantClass,
      sizeClass,
      props.block ? 'w-full' : '',
    ]"
  >
    <svg
      v-if="props.loading"
      class="size-4 shrink-0 animate-spin"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <circle
        cx="12"
        cy="12"
        r="10"
        stroke="currentColor"
        stroke-width="3"
        class="opacity-25"
      />
      <path
        d="M22 12a10 10 0 0 0-10-10"
        stroke="currentColor"
        stroke-width="3"
        stroke-linecap="round"
      />
    </svg>
    <span v-if="$slots.icon" class="inline-flex shrink-0" aria-hidden="true">
      <slot name="icon" />
    </span>
    <slot />
  </button>
</template>
