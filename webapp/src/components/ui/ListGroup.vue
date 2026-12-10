<script setup lang="ts">
defineProps<{
  header?: string;
  footer?: string;
}>();
</script>

<template>
  <section class="list-group">
    <p v-if="header" class="text-footnote text-hint px-4 pb-1.5">
      {{ header }}
    </p>
    <ul role="list" class="bg-surface rounded-[20px] shadow-card overflow-hidden">
      <slot />
    </ul>
    <p v-if="footer" class="text-footnote text-hint px-4 pt-1.5">
      {{ footer }}
    </p>
  </section>
</template>

<style scoped>
.list-group :deep(li + li)::before {
  content: "";
  position: absolute;
  top: 0;
  right: 0;
  left: 16px;
  height: 0.5px;
  background-color: var(--color-separator);
  z-index: 1;
  pointer-events: none;
}

.list-group :deep(li) {
  position: relative;
}

.list-group :deep(li + li.list-row--indent)::before {
  left: 60px;
}
</style>
