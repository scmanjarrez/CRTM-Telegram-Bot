<script setup lang="ts">
import { computed, type Component } from "vue";
import {
  Cloud,
  CloudRain,
  Droplet,
  Eye,
  Gauge,
  Navigation2,
  Sun,
  Sunrise,
  Sunset,
  Thermometer,
} from "@lucide/vue";
import type { WeatherSnapshotDto } from "@/api/types";
import { t } from "@/i18n";
import {
  compassPoint,
  formatClock,
  formatHpa,
  formatKm,
  formatKmh,
  formatMm,
  formatPercent,
  formatTemp,
  uvLevel,
  windArrowRotation,
  type UvTone,
} from "@/lib/weather";
import UiCard from "@/components/ui/UiCard.vue";
import ListGroup from "@/components/ui/ListGroup.vue";
import ListRow from "@/components/ui/ListRow.vue";

const props = defineProps<{
  now: WeatherSnapshotDto;
  today: WeatherSnapshotDto | null;
}>();

interface DetailTile {
  key: string;
  label: string;
  icon: Component;
  value: string;
  footer: string | null;
  footerClass: string;
  iconStyle?: string;
}

const UV_TONE_CLASS: Record<UvTone, string> = {
  success: "text-success",
  warning: "text-warning",
  danger: "text-danger",
  hint: "text-hint",
};

const DEFAULT_FOOTER_CLASS = "text-caption text-hint";

const PRIMARY_TILE_KEYS = ["wind", "rain", "uv"];

// Teselas cuyo dato principal es null no se pintan.
const tiles = computed<DetailTile[]>(() => {
  const n = props.now;
  const result: DetailTile[] = [];

  const windValue = formatKmh(n.windSpeed);
  if (windValue !== null) {
    const footerParts: string[] = [];
    if (n.windBearing !== null) {
      footerParts.push(compassPoint(n.windBearing));
    }
    const gust = formatKmh(n.windGust);
    if (gust !== null) {
      footerParts.push(t("weather.gust", { gust }));
    }
    result.push({
      key: "wind",
      label: t("weather.wind"),
      icon: Navigation2,
      value: windValue,
      footer: footerParts.length > 0 ? footerParts.join(" · ") : null,
      footerClass: DEFAULT_FOOTER_CLASS,
      iconStyle:
        n.windBearing !== null
          ? `transform: rotate(${windArrowRotation(n.windBearing)}deg)`
          : undefined,
    });
  }

  const uv = uvLevel(n.uvi);
  if (n.uvi !== null && uv !== null) {
    result.push({
      key: "uv",
      label: t("weather.uvIndex"),
      icon: Sun,
      value: String(Math.round(n.uvi)),
      footer: uv.label,
      footerClass: `text-caption ${UV_TONE_CLASS[uv.tone]}`,
    });
  }

  const humidity = formatPercent(n.humidity);
  if (humidity !== null) {
    result.push({
      key: "humidity",
      label: t("weather.humidity"),
      icon: Droplet,
      value: humidity,
      footer: null,
      footerClass: DEFAULT_FOOTER_CLASS,
    });
  }

  const dewPoint = formatTemp(n.dewPoint);
  if (dewPoint !== null) {
    result.push({
      key: "dewPoint",
      label: t("weather.dewPoint"),
      icon: Thermometer,
      value: dewPoint,
      footer: null,
      footerClass: DEFAULT_FOOTER_CLASS,
    });
  }

  const pressure = formatHpa(n.pressure);
  if (pressure !== null) {
    result.push({
      key: "pressure",
      label: t("weather.pressure"),
      icon: Gauge,
      value: pressure,
      footer: null,
      footerClass: DEFAULT_FOOTER_CLASS,
    });
  }

  const visibility = formatKm(n.visibility);
  if (visibility !== null) {
    result.push({
      key: "visibility",
      label: t("weather.visibility"),
      icon: Eye,
      value: visibility,
      footer: null,
      footerClass: DEFAULT_FOOTER_CLASS,
    });
  }

  const clouds = formatPercent(n.clouds);
  if (clouds !== null) {
    result.push({
      key: "clouds",
      label: t("weather.clouds"),
      icon: Cloud,
      value: clouds,
      footer: null,
      footerClass: DEFAULT_FOOTER_CLASS,
    });
  }

  const rain = formatMm(n.rain);
  if (rain !== null) {
    result.push({
      key: "rain",
      label: t("weather.precipitation"),
      icon: CloudRain,
      value: rain,
      footer:
        n.snow !== null && n.snow > 0
          ? t("weather.snow", { value: formatMm(n.snow) ?? "" })
          : null,
      footerClass: DEFAULT_FOOTER_CLASS,
    });
  }

  return result;
});

const primaryTiles = computed<DetailTile[]>(() =>
  tiles.value.filter((tile) => PRIMARY_TILE_KEYS.includes(tile.key)),
);

const moreTiles = computed<DetailTile[]>(() =>
  tiles.value.filter((tile) => !PRIMARY_TILE_KEYS.includes(tile.key)),
);

const sunriseTime = computed<string | null>(() =>
  props.today?.sunriseUnixTime != null
    ? formatClock(props.today.sunriseUnixTime)
    : null,
);

const sunsetTime = computed<string | null>(() =>
  props.today?.sunsetUnixTime != null
    ? formatClock(props.today.sunsetUnixTime)
    : null,
);

const showSun = computed(
  () => sunriseTime.value !== null || sunsetTime.value !== null,
);
</script>

<template>
  <div class="flex flex-col gap-3">
    <UiCard variant="panel">
      <div class="grid grid-cols-2 gap-3">
        <UiCard
          v-for="tile in primaryTiles"
          :key="tile.key"
          variant="inset"
          padding="sm"
          role="group"
          :aria-label="`${tile.label}: ${tile.value}`"
        >
          <p class="flex items-center gap-1.5 text-footnote text-hint">
            <component
              :is="tile.icon"
              :size="16"
              :style="tile.iconStyle"
              aria-hidden="true"
            />
            <span>{{ tile.label }}</span>
          </p>
          <p class="mt-1 text-title tabular-nums">{{ tile.value }}</p>
          <p v-if="tile.footer" :class="tile.footerClass">
            {{ tile.footer }}
          </p>
        </UiCard>
      </div>
      <details v-if="moreTiles.length > 0" class="mt-3">
        <summary
          class="flex min-h-11 cursor-pointer items-center px-1 text-footnote font-medium text-hint"
        >
          {{ t("weather.moreDetails") }}
        </summary>
        <div class="grid grid-cols-2 gap-3">
          <UiCard
            v-for="tile in moreTiles"
            :key="tile.key"
            variant="inset"
            padding="sm"
            role="group"
            :aria-label="`${tile.label}: ${tile.value}`"
          >
            <p class="flex items-center gap-1.5 text-footnote text-hint">
              <component
                :is="tile.icon"
                :size="16"
                :style="tile.iconStyle"
                aria-hidden="true"
              />
              <span>{{ tile.label }}</span>
            </p>
            <p class="mt-1 text-title tabular-nums">{{ tile.value }}</p>
            <p v-if="tile.footer" :class="tile.footerClass">
              {{ tile.footer }}
            </p>
          </UiCard>
        </div>
      </details>
    </UiCard>

    <ListGroup v-if="today && showSun">
      <ListRow v-if="sunriseTime !== null" :title="t('weather.sunrise')">
        <template #leading>
          <Sunrise :size="20" class="shrink-0 text-brand" aria-hidden="true" />
        </template>
        <template #trailing>
          <span class="tabular-nums text-hint">{{ sunriseTime }}</span>
        </template>
      </ListRow>
      <ListRow v-if="sunsetTime !== null" :title="t('weather.sunset')">
        <template #leading>
          <Sunset :size="20" class="shrink-0 text-brand" aria-hidden="true" />
        </template>
        <template #trailing>
          <span class="tabular-nums text-hint">{{ sunsetTime }}</span>
        </template>
      </ListRow>
    </ListGroup>
  </div>
</template>
