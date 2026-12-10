<script setup lang="ts">
import { computed } from "vue";

const props = withDefaults(
  defineProps<{
    as?: string;
    padding?: "none" | "sm" | "md";
    interactive?: boolean;
    variant?: "card" | "panel" | "inset";
  }>(),
  {
    as: "div",
    padding: "md",
    interactive: false,
    variant: "card",
  },
);

const paddingClass = computed(() => {
  switch (props.padding) {
    case "none":
      return "";
    case "sm":
      return "p-3";
    default:
      return props.variant === "panel" ? "p-3" : "p-4";
  }
});

const variantClass = computed(() => {
  switch (props.variant) {
    case "panel":
      return "bg-panel rounded-[28px]";
    case "inset":
      return "bg-surface rounded-[20px]";
    default:
      return "bg-surface rounded-[20px] shadow-card";
  }
});
</script>

<template>
  <component
    :is="props.as"
    :class="[
      variantClass,
      paddingClass,
      props.interactive
        ? 'cursor-pointer active:scale-[0.98] active:bg-surface-3 transition duration-[120ms] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel'
        : '',
    ]"
  >
    <slot />
  </component>
</template>
