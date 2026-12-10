<script setup lang="ts">
import { computed, ref } from "vue";
import { useRouter } from "vue-router";
import { ChevronDown, ExternalLink } from "@lucide/vue";
import { api } from "@/api/client";
import { useAsync } from "@/composables/useAsync";
import PageHeader from "@/components/ui/PageHeader.vue";
import UiCard from "@/components/ui/UiCard.vue";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import { openLink } from "@/telegram";
import { t, bcp47 } from "@/i18n";

const router = useRouter();

function goBack(): void {
  const previous: unknown = window.history.state?.back;
  if (typeof previous === "string") {
    router.back();
  } else {
    void router.push("/");
  }
}

const fares = useAsync(() => api.fares());

// Grupos abiertos por índice; el primero arranca abierto.
const openGroups = ref<Set<number>>(new Set([0]));

function toggleGroup(index: number): void {
  const next = new Set(openGroups.value);
  if (next.has(index)) {
    next.delete(index);
  } else {
    next.add(index);
  }
  openGroups.value = next;
}

function isPendingPrice(price: string): boolean {
  return /por confirmar/i.test(price);
}

const validFromText = computed(() => {
  const raw = fares.data.value?.validFrom;
  if (!raw) return "";
  const date = new Date(raw);
  if (Number.isNaN(date.getTime())) return raw;
  return date.toLocaleDateString(bcp47.value, {
    day: "numeric",
    month: "long",
    year: "numeric",
    timeZone: "UTC",
  });
});

const allPending = computed(() => {
  const groups = fares.data.value?.groups ?? [];
  if (groups.length === 0) return false;
  return groups.every((group) =>
    group.items.every((item) => isPendingPrice(item.price)),
  );
});
</script>

<template>
  <section class="flex flex-col gap-4 pb-6 md:gap-6">
    <PageHeader :title="t('fares.title')" back @back="goBack">
      <div class="mt-2 flex flex-col items-start gap-1">
        <p v-if="validFromText && !allPending" class="text-sm text-hint">
          {{ t("fares.validFrom", { date: validFromText }) }}
        </p>
        <button
          v-if="fares.data.value && !allPending"
          type="button"
          class="inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-brand underline underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-brand active:opacity-80"
          :aria-label="t('fares.openSource')"
          @click="openLink(fares.data.value.source)"
        >
          <ExternalLink :size="16" aria-hidden="true" />
          {{ t("fares.officialSource") }}
        </button>
      </div>
    </PageHeader>

    <div class="flex flex-col gap-4 px-4 md:px-6">
      <SkeletonList v-if="fares.loading.value && !fares.data.value" :rows="3" />

      <StateViews
        v-else-if="fares.error.value"
        :kind="fares.notStarted.value ? 'not-started' : 'error'"
        @retry="fares.run"
      />

      <StateViews
        v-else-if="fares.data.value && fares.data.value.groups.length === 0"
        kind="empty"
      />

      <UiCard v-else-if="fares.data.value && allPending" variant="panel" padding="sm">
        <p class="text-sm text-text">
          {{ t("fares.noPrices") }}
        </p>
        <button
          type="button"
          class="mt-2 inline-flex min-h-11 items-center gap-1.5 text-sm font-semibold text-brand underline underline-offset-4 outline-none focus-visible:ring-2 focus-visible:ring-brand active:opacity-80"
          :aria-label="t('fares.openSource')"
          @click="openLink(fares.data.value.source)"
        >
          <ExternalLink :size="16" aria-hidden="true" />
          {{ t("fares.officialSource") }}
        </button>
      </UiCard>

      <div
        v-else-if="fares.data.value"
        class="grid grid-cols-1 items-start gap-3 md:grid-cols-2"
      >
        <UiCard
          v-for="(group, groupIndex) in fares.data.value.groups"
          :key="group.name"
          variant="inset"
          padding="none"
          class="overflow-hidden"
        >
          <button
            type="button"
            class="flex min-h-14 w-full items-center justify-between gap-3 px-4 py-4 text-left outline-none transition-opacity duration-150 focus-visible:ring-2 focus-visible:ring-inset focus-visible:ring-brand active:opacity-80"
            :class="openGroups.has(groupIndex) ? 'border-b border-separator' : ''"
            :aria-expanded="openGroups.has(groupIndex)"
            :aria-controls="`fare-group-${groupIndex}`"
            @click="toggleGroup(groupIndex)"
          >
            <span class="min-w-0 flex-1 text-xl font-semibold leading-snug text-text">{{ group.name }}</span>
            <ChevronDown
              :size="20"
              class="shrink-0 text-hint transition-transform duration-200 ease-out motion-reduce:transition-none"
              :class="openGroups.has(groupIndex) ? 'rotate-180' : ''"
              aria-hidden="true"
            />
          </button>

          <div
            :id="`fare-group-${groupIndex}`"
            class="grid transition-[grid-template-rows] duration-200 ease-out motion-reduce:transition-none"
            :class="openGroups.has(groupIndex) ? 'grid-rows-[1fr]' : 'grid-rows-[0fr]'"
            :inert="!openGroups.has(groupIndex)"
          >
            <div class="overflow-hidden">
              <ul class="flex flex-col divide-y divide-separator">
                <li
                  v-for="item in group.items"
                  :key="item.name"
                  class="flex min-h-14 items-center justify-between gap-3 px-4 py-3"
                >
                  <div class="min-w-0">
                    <p class="text-sm font-medium break-words text-text">
                      {{ item.name }}
                    </p>
                    <p v-if="item.note" class="text-xs text-hint">
                      {{ item.note }}
                    </p>
                  </div>
                  <span
                    v-if="isPendingPrice(item.price)"
                    class="shrink-0 text-sm text-hint"
                  >
                    {{ item.price }}
                  </span>
                  <span
                    v-else
                    class="shrink-0 text-lg font-bold tabular-nums text-text"
                  >
                    {{ item.price }}
                  </span>
                </li>
              </ul>
            </div>
          </div>
        </UiCard>
      </div>
    </div>
  </section>
</template>
