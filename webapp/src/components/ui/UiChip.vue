<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    selected?: boolean;
    as?: string;
    compact?: boolean;
  }>(),
  {
    selected: false,
    as: "button",
    compact: false,
  },
);
</script>

<template>
  <component
    :is="props.as"
    :aria-pressed="props.as === 'button' ? props.selected : undefined"
    :class="[
      'inline-flex shrink-0 min-h-11 min-w-11 items-center justify-center gap-1.5 rounded-full text-[15px] font-medium whitespace-nowrap transition duration-[120ms] active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel',
      props.compact ? 'px-3' : 'px-4',
      props.selected ? 'bg-brand-pastel text-on-brand-pastel' : 'bg-surface-2 text-text',
    ]"
  >
    <slot name="icon" />
    <slot />
  </component>
</template>
