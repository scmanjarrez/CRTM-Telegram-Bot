<script setup lang="ts">
import { computed } from "vue";
import { useRouter } from "vue-router";
import { t } from "@/i18n";
import { Navigation2 } from "@lucide/vue";
import { api } from "@/api/client";
import type { WeatherSnapshotDto } from "@/api/types";
import { useAsync } from "@/composables/useAsync";
import SkeletonList from "@/components/SkeletonList.vue";
import StateViews from "@/components/StateViews.vue";
import PageHeader from "@/components/ui/PageHeader.vue";
import UiCard from "@/components/ui/UiCard.vue";
import ListGroup from "@/components/ui/ListGroup.vue";
import ListRow from "@/components/ui/ListRow.vue";
import WeatherDetails from "@/components/weather/WeatherDetails.vue";
import {
  formatHour,
  formatKmh,
  formatPercent,
  formatTemp,
  formatWeekday,
  windArrowRotation,
} from "@/lib/weather";
import { weatherIconFor } from "@/lib/weatherIcons";

const router = useRouter();

function goBack(): void {
  if (typeof window.history.state?.back === "string") {
    router.back();
  } else {
    router.push("/");
  }
}

const weather = useAsync(() => api.weather());

const now = computed(() => weather.data.value?.now ?? null);
// La API devuelve el día natural completo: solo mostramos desde la hora en curso.
const hours = computed<WeatherSnapshotDto[]>(() => {
  const cutoff = Date.now() - 3_600_000;
  return (weather.data.value?.hours ?? [])
    .filter((h) => h.unixTime === null || h.unixTime * 1000 > cutoff)
    .slice(0, 24);
});
const days = computed(() => (weather.data.value?.days ?? []).slice(0, 5));
const today = computed<WeatherSnapshotDto | null>(() => days.value[0] ?? null);

function iconOf(snapshot: WeatherSnapshotDto) {
  return weatherIconFor(
    snapshot.iconId,
    snapshot.weatherConditionCode,
    snapshot.summary,
  );
}

// Línea de cabecera: sensación y mín/máx del día; omite los datos ausentes.
const hintLine = computed<string>(() => {
  const parts: string[] = [];
  const felt = formatTemp(now.value?.feltTemperature ?? null);
  if (felt !== null) parts.push(t("weather.feelsLike", { temp: felt }));
  const minMax: string[] = [];
  const min = formatTemp(today.value?.tempMin ?? null);
  const max = formatTemp(today.value?.tempMax ?? null);
  if (min !== null) minMax.push(t("weather.min", { temp: min }));
  if (max !== null) minMax.push(t("weather.max", { temp: max }));
  if (minMax.length > 0) parts.push(minMax.join(" "));
  return parts.join(" · ");
});

function hourLabel(hour: WeatherSnapshotDto, index: number): string | null {
  if (hour.unixTime === null) return null;
  if (index === 0 && hour.unixTime * 1000 <= Date.now()) return t("weather.now");
  return formatHour(hour.unixTime);
}

function weekdayLabel(day: WeatherSnapshotDto, index: number): string {
  return day.unixTime === null ? "" : formatWeekday(day.unixTime, index);
}

// Rango global de temperaturas de la semana para escalar las barras diarias.
const weekRange = computed<{ min: number; max: number } | null>(() => {
  const mins = days.value
    .map((d) => d.tempMin)
    .filter((v): v is number => v !== null);
  const maxs = days.value
    .map((d) => d.tempMax)
    .filter((v): v is number => v !== null);
  if (mins.length === 0 || maxs.length === 0) return null;
  return { min: Math.min(...mins), max: Math.max(...maxs) };
});

function rangeStyle(day: WeatherSnapshotDto): Record<string, string> | null {
  const range = weekRange.value;
  if (!range || day.tempMin === null || day.tempMax === null) return null;
  const span = range.max - range.min;
  const left = span > 0 ? ((day.tempMin - range.min) / span) * 100 : 0;
  const width = span > 0 ? ((day.tempMax - day.tempMin) / span) * 100 : 100;
  return {
    left: `${left}%`,
    width: `${Math.max(width, 6)}%`,
  };
}
</script>

<template>
  <article class="flex flex-col">
    <PageHeader back :title="t('weather.title')" @back="goBack" />

    <div class="mx-auto flex w-full max-w-6xl flex-col gap-6 p-4 lg:p-6">
      <SkeletonList v-if="weather.loading.value && !weather.data.value" :rows="3" />

      <StateViews
        v-else-if="weather.error.value"
        :kind="weather.notStarted.value ? 'not-started' : 'error'"
        @retry="weather.run"
      />

      <div
        v-else-if="weather.data.value && now"
        class="grid gap-6 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:items-start"
      >
        <!-- Panel cabecera: estado actual -->
        <UiCard
          as="article"
          variant="panel"
          class="flex flex-col gap-4 lg:sticky lg:top-6"
          :aria-label="t('weather.nowAria')"
        >
          <div class="flex items-center gap-5">
            <component
              :is="iconOf(now)"
              :size="56"
              class="shrink-0 text-brand"
              aria-hidden="true"
            />
            <span
              v-if="formatTemp(now.temperature)"
              class="text-[48px] font-semibold leading-none tabular-nums text-text"
            >{{ formatTemp(now.temperature) }}</span>
          </div>
          <span class="text-headline text-text">{{ now.summary }}</span>
          <span v-if="hintLine" class="text-subhead tabular-nums text-hint">
            {{ hintLine }}
          </span>
        </UiCard>

        <div class="flex min-w-0 flex-col gap-6">
          <!-- Próximas horas -->
          <div class="flex flex-col gap-2">
            <h2 class="text-title text-text">{{ t("weather.nextHours") }}</h2>
            <p v-if="hours.length === 0" class="text-sm text-hint">{{ t("weather.noHourly") }}</p>
            <ul
              v-else
              class="-mx-4 flex snap-x snap-mandatory scroll-px-4 gap-2 overflow-x-auto overscroll-x-contain px-4 pb-1 [scrollbar-width:none] md:mx-0 md:px-0 [&::-webkit-scrollbar]:hidden"
              :aria-label="t('weather.nextHours')"
            >
              <UiCard
                v-for="(hour, index) in hours"
                :key="`h-${index}`"
                as="li"
                variant="inset"
                padding="sm"
                class="flex w-[68px] shrink-0 snap-start flex-col items-center gap-1.5"
              >
                <span
                  v-if="hourLabel(hour, index)"
                  class="text-subhead tabular-nums text-hint"
                >
                  {{ hourLabel(hour, index) }}
                </span>
                <component
                  :is="iconOf(hour)"
                  :size="24"
                  class="text-brand"
                  aria-hidden="true"
                />
                <span
                  v-if="formatTemp(hour.temperature)"
                  class="text-xl font-bold tabular-nums text-text"
                >
                  {{ formatTemp(hour.temperature) }}
                </span>
                <span
                  v-if="hour.precipProbability !== null && hour.precipProbability > 0"
                  class="text-xs text-brand tabular-nums"
                >
                  {{ formatPercent(hour.precipProbability) }}
                </span>
                <span
                  v-if="hour.windSpeed !== null"
                  class="flex items-center gap-0.5 whitespace-nowrap text-xs tabular-nums text-hint"
                >
                  <Navigation2
                    v-if="hour.windBearing !== null"
                    :size="12"
                    :style="{ transform: `rotate(${windArrowRotation(hour.windBearing)}deg)` }"
                    aria-hidden="true"
                  />
                  {{ formatKmh(hour.windSpeed) }}
                </span>
              </UiCard>
            </ul>
          </div>

          <!-- Detalles del momento actual -->
          <WeatherDetails :now="now" :today="today" />

          <!-- Próximos días: grupo de lista -->
          <ListGroup v-if="days.length > 0" :header="t('weather.nextDays')">
            <ListRow
              v-for="(day, index) in days"
              :key="`d-${index}`"
              :title="weekdayLabel(day, index)"
            >
              <template #title>
                <span
                  class="min-w-14 whitespace-nowrap text-[16px] text-text"
                >{{ weekdayLabel(day, index) }}</span>
              </template>
              <template #leading>
                <component
                  :is="iconOf(day)"
                  :size="24"
                  class="shrink-0 text-brand"
                  role="img"
                  :aria-label="day.summary ?? undefined"
                  :title="day.summary ?? undefined"
                />
              </template>
              <template #trailing>
                <span class="flex min-w-0 shrink-0 items-center justify-end gap-2">
                  <span
                    v-if="day.precipProbability !== null && day.precipProbability > 0"
                    class="whitespace-nowrap text-caption tabular-nums text-brand"
                  >{{ formatPercent(day.precipProbability) }}</span>
                  <span
                    v-if="day.uvi !== null"
                    class="whitespace-nowrap text-caption tabular-nums text-hint"
                  >{{ t("weather.uv", { value: Math.round(day.uvi) }) }}</span>
                  <span
                    v-if="formatTemp(day.tempMin)"
                    class="w-8 shrink-0 whitespace-nowrap text-right text-subhead tabular-nums text-hint"
                  >{{ formatTemp(day.tempMin) }}</span>
                  <span
                    v-if="rangeStyle(day)"
                    class="relative h-1 w-10 rounded-full bg-surface-2"
                    aria-hidden="true"
                  >
                    <span
                      class="absolute top-0 h-full rounded-full bg-brand"
                      :style="rangeStyle(day) ?? undefined"
                    />
                  </span>
                  <span
                    v-if="formatTemp(day.tempMax)"
                    class="w-8 shrink-0 whitespace-nowrap text-right text-headline tabular-nums text-text"
                  >{{ formatTemp(day.tempMax) }}</span>
                </span>
              </template>
            </ListRow>
          </ListGroup>
          <div v-else class="flex flex-col gap-2">
            <h2 class="text-title text-text">{{ t("weather.nextDays") }}</h2>
            <p class="text-sm text-hint">{{ t("weather.noDaily") }}</p>
          </div>
        </div>
      </div>

      <StateViews v-else kind="empty" />
    </div>
  </article>
</template>
