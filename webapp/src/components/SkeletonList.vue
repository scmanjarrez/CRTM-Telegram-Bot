<script setup lang="ts">
withDefaults(defineProps<{
  rows?: number;
}>(), {
  rows: 3,
});
</script>

<template>
  <ul class="flex flex-col gap-3 p-4" aria-busy="true" aria-label="Cargando">
    <li
      v-for="index in rows"
      :key="index"
      class="flex items-center gap-3 rounded-[20px] bg-surface p-4 shadow-card"
    >
      <div
        class="shimmer h-10 w-10 shrink-0 rounded-full"
      />
      <div class="flex flex-1 flex-col gap-2">
        <div class="shimmer h-3.5 w-3/5 rounded-full" />
        <div class="shimmer h-3 w-2/5 rounded-full" />
      </div>
    </li>
  </ul>
</template>

<style scoped>
.shimmer {
  background-image: linear-gradient(
    90deg,
    var(--color-surface-2) 0%,
    var(--color-surface-3) 50%,
    var(--color-surface-2) 100%
  );
  background-size: 200% 100%;
  animation: shimmer 1.4s linear infinite;
}

@media (prefers-reduced-motion: reduce) {
  .shimmer {
    animation: none;
  }
}
</style>
