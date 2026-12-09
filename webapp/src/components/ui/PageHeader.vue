<script setup lang="ts">
import { ChevronLeft } from "@lucide/vue";
import UiMarquee from "@/components/ui/UiMarquee.vue";
import { t } from "@/i18n";
import { hasNativeBack } from "@/telegram";

withDefaults(
  defineProps<{
    title: string;
    subtitle?: string;
    mode?: "large" | "nav";
    back?: boolean;
    /** @deprecated Ignorado. Se mantiene por compatibilidad con pantallas v2. */
    hero?: boolean;
  }>(),
  { mode: "large", back: false, hero: false },
);

const emit = defineEmits<{ back: [] }>();
</script>

<template>
  <!-- safe-top fija padding-top (unlayered CSS), por eso el padding visual va en el div interior. -->
  <header v-if="mode === 'large'" class="safe-top text-text">
    <div class="px-4 pt-2 pb-3">
      <div class="flex items-start justify-between gap-3">
        <div class="min-w-0">
          <h1 class="text-large-title break-words text-text">
            <slot name="title">{{ title }}</slot>
          </h1>
          <p v-if="subtitle" class="mt-1 text-footnote text-hint">
            {{ subtitle }}
          </p>
        </div>
        <div v-if="$slots.actions" class="flex shrink-0 items-center gap-2">
          <slot name="actions" />
        </div>
      </div>
      <slot />
    </div>
  </header>

  <header v-else class="safe-top bg-bg text-text">
    <div class="grid h-[44px] grid-cols-[44px_1fr_44px] items-center">
      <div class="flex h-[44px] w-[44px] items-center justify-center">
        <button
          v-if="back && !hasNativeBack()"
          type="button"
          class="flex h-[44px] w-[44px] items-center justify-center text-brand"
          :aria-label="t('common.back')"
          @click="emit('back')"
        >
          <ChevronLeft :size="24" aria-hidden="true" />
        </button>
      </div>
      <UiMarquee as="h1" class="text-center text-headline text-text">
        <slot name="title">{{ title }}</slot>
      </UiMarquee>
      <div class="flex h-[44px] w-[44px] items-center justify-center">
        <slot name="actions" />
      </div>
    </div>
    <slot />
  </header>
</template>
