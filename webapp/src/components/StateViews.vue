<script setup lang="ts">
import { computed } from "vue";
import { CloudOff, MessageCircle, RefreshCw, SearchX } from "@lucide/vue";
import UiButton from "@/components/ui/UiButton.vue";
import { t } from "@/i18n";

type StateKind = "empty" | "error" | "not-started";

const props = defineProps<{
  kind: StateKind;
  message?: string;
}>();

const emit = defineEmits<{
  retry: [];
}>();

const MESSAGE_KEYS = {
  empty: "stateViews.emptyMessage",
  error: "stateViews.errorMessage",
  "not-started": "stateViews.notStartedMessage",
} as const;

const TITLE_KEYS = {
  empty: "stateViews.emptyTitle",
  error: "stateViews.errorTitle",
  "not-started": "stateViews.notStartedTitle",
} as const;

const text = computed(() => props.message ?? t(MESSAGE_KEYS[props.kind]));
const title = computed(() => t(TITLE_KEYS[props.kind]));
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
      :aria-label="t('stateViews.retryAria')"
      class="mt-2"
      @click="emit('retry')"
    >
      <template #icon>
        <RefreshCw :size="18" aria-hidden="true" />
      </template>
      {{ t('common.retry') }}
    </UiButton>
  </div>
</template>
