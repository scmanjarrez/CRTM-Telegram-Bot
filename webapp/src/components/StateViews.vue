<script setup lang="ts">
import { computed } from "vue";
import { CloudOff, MessageCircle, RefreshCw, SearchX } from "@lucide/vue";
import UiButton from "@/components/ui/UiButton.vue";

type StateKind = "empty" | "error" | "not-started";

const props = defineProps<{
  kind: StateKind;
  message?: string;
}>();

const emit = defineEmits<{
  retry: [];
}>();

const DEFAULT_MESSAGES: Record<StateKind, string> = {
  empty: "No hay resultados.",
  error: "No se pudo cargar. Inténtalo de nuevo.",
  "not-started": "Abre el chat con el bot y pulsa /start para empezar.",
};

const TITLES: Record<StateKind, string> = {
  empty: "Nada por aquí",
  error: "Algo ha fallado",
  "not-started": "Empieza aquí",
};

const text = computed(() => props.message ?? DEFAULT_MESSAGES[props.kind]);
const title = computed(() => TITLES[props.kind]);
</script>

<template>
  <div
    class="flex flex-col items-center justify-center gap-2 px-6 py-8 text-center"
    role="status"
  >
    <SearchX v-if="kind === 'empty'" :size="28" class="text-hint" aria-hidden="true" />
    <CloudOff v-else-if="kind === 'error'" :size="28" class="text-hint" aria-hidden="true" />
    <MessageCircle v-else :size="28" class="text-hint" aria-hidden="true" />

    <h2 class="text-headline text-text">{{ title }}</h2>
    <p class="max-w-xs text-[15px] text-hint">{{ text }}</p>

    <UiButton
      v-if="kind === 'error'"
      variant="secondary"
      aria-label="Reintentar la carga"
      class="mt-2"
      @click="emit('retry')"
    >
      <template #icon>
        <RefreshCw :size="18" aria-hidden="true" />
      </template>
      Reintentar
    </UiButton>
  </div>
</template>
