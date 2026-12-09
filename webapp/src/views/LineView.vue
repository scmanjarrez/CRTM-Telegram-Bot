<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRouter, useRoute } from "vue-router";
import { Search } from "@lucide/vue";
import { ApiError, api } from "@/api/client";
import type { StationRefDto, StationsDto, Transport } from "@/api/types";
import { useAsync } from "@/composables/useAsync";
import LineBadge from "@/components/LineBadge.vue";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import PageHeader from "@/components/ui/PageHeader.vue";
import ListGroup from "@/components/ui/ListGroup.vue";
import ListRow from "@/components/ui/ListRow.vue";
import { TRANSPORT_LABEL, isTransport, stopPath } from "@/lib/transports";
import { bcp47, t } from "@/i18n";

const route = useRoute();
const router = useRouter();

function goBack(): void {
  if (typeof window.history.state?.back === "string") {
    router.back();
  } else {
    void router.push("/");
  }
}

const transport = computed<Transport | null>(() => {
  const raw = String(route.params.t ?? "");
  return isTransport(raw) ? raw : null;
});

const line = computed(() => String(route.params.line ?? ""));

const title = computed(() =>
  transport.value === null ? "" : TRANSPORT_LABEL[transport.value],
);

async function loadStations(): Promise<StationsDto> {
  const current = transport.value;
  if (current === null || line.value.length === 0) {
    throw new ApiError(404, "not_found", t("line.notFound"));
  }
  return api.lineStations(current, line.value);
}

const stations = useAsync(loadStations, { immediate: false });

// La fuente de datos no trae el orden del recorrido; se ordena alfabéticamente.
const sortedStations = computed<StationRefDto[]>(() =>
  [...(stations.data.value?.stations ?? [])].sort((a, b) =>
    a.name.localeCompare(b.name, bcp47.value),
  ),
);

const filter = ref("");

const filteredStations = computed<StationRefDto[]>(() => {
  const query = filter.value.trim().toLocaleLowerCase(bcp47.value);
  if (query.length === 0) return sortedStations.value;
  return sortedStations.value.filter((s) =>
    s.name.toLocaleLowerCase(bcp47.value).includes(query),
  );
});

const notFound = computed(
  () => stations.error.value !== null && stations.error.value.status === 404,
);

const showHeader = computed(() => transport.value !== null && !notFound.value);

const headerTitle = computed(() =>
  showHeader.value
    ? `${title.value} · ${t("common.lineCode", { code: line.value })}`
    : t("line.title"),
);

watch(
  [transport, line],
  () => {
    filter.value = "";
    void stations.run();
  },
  { immediate: true },
);
</script>

<template>
  <section class="flex flex-col gap-4 pb-6">
    <PageHeader mode="nav" back :title="headerTitle" @back="goBack">
      <div v-if="showHeader" class="flex items-center justify-center gap-2 pb-2">
        <LineBadge
          v-if="transport !== null"
          :transport="transport"
          :line="line"
          size="lg"
        />
        <p v-if="stations.data.value" class="text-subhead text-hint">
          {{ t("line.stationsCount", { count: sortedStations.length }) }}
        </p>
      </div>
    </PageHeader>

    <div class="mx-auto flex w-full max-w-6xl flex-col gap-4 px-4 md:px-6">
      <div v-if="sortedStations.length > 0" class="relative">
        <Search
          class="pointer-events-none absolute top-1/2 left-4 size-4 -translate-y-1/2 text-hint"
          aria-hidden="true"
        />
        <input
          v-model="filter"
          type="search"
          enterkeyhint="search"
          maxlength="64"
          :placeholder="t('line.filterPlaceholder')"
          :aria-label="t('line.filterPlaceholder')"
          class="h-11 w-full rounded-control bg-surface-2 pr-4 pl-10 text-base text-text transition placeholder:text-hint focus:outline-none focus-visible:ring-2 focus-visible:ring-brand"
        />
      </div>

      <SkeletonList v-if="stations.loading.value && !stations.data.value" :rows="4" />

      <StateViews v-else-if="notFound" kind="empty" :message="t('line.notFound')" />

      <StateViews
        v-else-if="stations.error.value"
        :kind="stations.notStarted.value ? 'not-started' : 'error'"
        @retry="stations.run"
      />

      <StateViews v-else-if="sortedStations.length === 0" kind="empty" />

      <StateViews
        v-else-if="filteredStations.length === 0"
        kind="empty"
        :message="t('line.noMatch', { filter })"
      />

      <ListGroup v-else>
        <ListRow
          v-for="item in filteredStations"
          :key="`${item.transport}-${item.stationId}`"
          :title="item.name"
          :to="stopPath(item.transport, item.stationId)"
          chevron
        />
      </ListGroup>
    </div>
  </section>
</template>
