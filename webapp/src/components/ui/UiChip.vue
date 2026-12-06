<script setup lang="ts">
const props = withDefaults(
  defineProps<{
    selected?: boolean;
    as?: string;
  }>(),
  {
    selected: false,
    as: "button",
  },
);
</script>

<template>
  <component
    :is="props.as"
    :aria-pressed="props.as === 'button' ? props.selected : undefined"
    :class="[
      'relative inline-flex min-h-9 items-center gap-1.5 px-4 rounded-full text-[15px] font-medium whitespace-nowrap transition duration-[120ms] active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel before:absolute before:inset-x-0 before:-inset-y-1.5 before:content-[\'\']',
      props.selected ? 'bg-brand-pastel text-on-brand-pastel' : 'bg-surface-2 text-text',
    ]"
  >
    <slot name="icon" />
    <slot />
  </component>
</template>
