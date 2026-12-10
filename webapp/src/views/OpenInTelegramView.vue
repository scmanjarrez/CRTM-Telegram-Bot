<script setup lang="ts">
import { computed } from "vue";
import { Send } from "@lucide/vue";
import { t } from "@/i18n";

const BOT_USERNAME_RE = /^[A-Za-z0-9_]{3,64}$/;

const botUrl = computed<string | undefined>(() => {
  const raw: unknown = import.meta.env.VITE_BOT_USERNAME;
  if (typeof raw !== "string") return undefined;
  const user = raw.trim().replace(/^@/, "");
  return BOT_USERNAME_RE.test(user) ? `https://t.me/${user}` : undefined;
});
</script>

<template>
  <main
    class="flex min-h-dvh flex-col items-center justify-center gap-4 p-6 text-center bg-bg text-text"
  >
    <Send :size="48" class="text-brand" aria-hidden="true" />
    <h1 class="text-title text-text">{{ t("openInTelegram.title") }}</h1>
    <p class="max-w-sm text-sm text-hint text-pretty">{{ t("openInTelegram.body") }}</p>
    <a
      v-if="botUrl"
      :href="botUrl"
      rel="noopener"
      class="inline-flex min-h-11 items-center justify-center gap-2 rounded-full bg-brand-pastel px-4 font-semibold text-on-brand-pastel transition duration-150 ease-out active:scale-[0.98] active:opacity-80 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
    >
      {{ t("openInTelegram.button") }}
    </a>
  </main>
</template>
