<script setup lang="ts">
import { useToast } from "@/composables/useToast";

const { toast, dismiss } = useToast();

function runAction(): void {
  const current = toast.value;
  if (!current) return;
  current.onAction?.();
  dismiss();
}
</script>

<template>
  <div
    class="pointer-events-none fixed inset-x-0 z-[1300] flex justify-center px-4"
    style="bottom: calc(var(--nav-h) + 12px)"
  >
    <Transition
      mode="out-in"
      enter-active-class="transition duration-200 ease-out motion-reduce:transition-none"
      enter-from-class="opacity-0 translate-y-2 motion-reduce:translate-y-0"
      enter-to-class="opacity-100 translate-y-0"
      leave-active-class="transition duration-200 ease-out motion-reduce:transition-none"
      leave-from-class="opacity-100 translate-y-0"
      leave-to-class="opacity-0 translate-y-2 motion-reduce:translate-y-0"
    >
      <div
        v-if="toast"
        :key="toast.id"
        role="status"
        aria-live="polite"
        class="pointer-events-auto flex w-full max-w-md items-center gap-2 rounded-2xl bg-surface px-4 py-2 shadow-float"
      >
        <p class="min-w-0 flex-1 text-sm text-text">{{ toast.message }}</p>
        <button
          v-if="toast.actionLabel"
          type="button"
          class="min-h-11 shrink-0 px-3 font-semibold text-brand"
          @click="runAction"
        >
          {{ toast.actionLabel }}
        </button>
      </div>
    </Transition>
  </div>
</template>
