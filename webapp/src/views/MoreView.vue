<script setup lang="ts">
import { computed } from "vue";
import {
  CircleHelp,
  CloudSun,
  Map as MapIcon,
  Ticket,
} from "@lucide/vue";
import { api } from "@/api/client";
import ListGroup from "@/components/ui/ListGroup.vue";
import ListRow from "@/components/ui/ListRow.vue";
import PageHeader from "@/components/ui/PageHeader.vue";
import SegmentedControl from "@/components/ui/SegmentedControl.vue";
import { useAsync } from "@/composables/useAsync";
import { RADII, type Radius, useSettings } from "@/composables/useSettings";
import { useTheme } from "@/composables/useTheme";
import { locale, localeOptions, setLocale, t } from "@/i18n";
import { formatDistance } from "@/lib/format";
import type { ThemeMode } from "@/telegram";

interface MoreItem {
  to: string;
  label: string;
  description: string;
  icon: typeof MapIcon;
  /** Clases de la tesela 30x30 (fondo de color + icono en contraste). */
  tileClass: string;
}

const INFO_ITEMS = computed<readonly MoreItem[]>(() => [
  {
    to: "/planos",
    label: t("more.planos"),
    description: t("more.planosDesc"),
    icon: MapIcon,
    tileClass: "bg-brand-pastel text-on-brand-pastel",
  },
  {
    to: "/tarifas",
    label: t("more.tarifas"),
    description: t("more.tarifasDesc"),
    icon: Ticket,
    tileClass: "bg-brand-pastel text-on-brand-pastel",
  },
  {
    to: "/tiempo",
    label: t("more.tiempo"),
    description: t("more.tiempoDesc"),
    icon: CloudSun,
    tileClass: "bg-brand-pastel text-on-brand-pastel",
  },
  {
    to: "/ayuda",
    label: t("more.ayuda"),
    description: t("more.ayudaDesc"),
    icon: CircleHelp,
    tileClass: "bg-brand-pastel text-on-brand-pastel",
  },
]);

const THEME_OPTIONS = computed<readonly { value: ThemeMode; label: string }[]>(() => [
  { value: "auto", label: t("more.themeAuto") },
  { value: "light", label: t("more.themeLight") },
  { value: "dark", label: t("more.themeDark") },
]);

const RADIUS_OPTIONS = computed(() =>
  RADII.map((r) => ({
    value: String(r),
    // Espacio duro: evita que "300 m" se parta en dos líneas en el SegmentedControl.
    label: formatDistance(r).replace(/ /g, " "),
  })),
);

const { mode, setMode } = useTheme();
const { radius, setRadius } = useSettings();

const radiusValue = computed(() => String(radius.value));

function onRadiusChange(value: string): void {
  setRadius(Number(value) as Radius);
}

function onLocaleChange(event: Event): void {
  setLocale((event.target as HTMLSelectElement).value);
}

const me = useAsync(() => api.me());

const firstName = computed(() => me.data.value?.firstName?.trim() ?? "");

const initial = computed(() =>
  firstName.value ? firstName.value.charAt(0).toUpperCase() : "",
);
</script>

<template>
  <div class="flex flex-col">
    <PageHeader mode="large" :title="t('more.title')">
      <template #actions>
        <span
          v-if="initial"
          aria-hidden="true"
          class="flex size-10 items-center justify-center rounded-full bg-brand-pastel text-lg font-semibold text-on-brand-pastel"
        >
          {{ initial }}
        </span>
      </template>
    </PageHeader>

    <div
      class="mx-auto grid w-full max-w-6xl gap-6 p-4 md:grid-cols-2 md:gap-6 md:p-6 lg:p-8"
    >
      <section :aria-label="t('more.settings')" class="flex flex-col">
        <ListGroup :header="t('more.settings')">
          <li class="flex min-h-14 items-center gap-3 bg-surface px-4 py-2">
            <span class="min-w-0 flex-1 text-[16px] text-text">{{ t("more.theme") }}</span>
            <SegmentedControl
              :model-value="mode"
              :options="THEME_OPTIONS"
              :aria-label="t('more.themeAria')"
              @update:model-value="setMode"
            />
          </li>

          <li class="flex min-h-14 items-center gap-3 bg-surface px-4 py-2">
            <span class="min-w-0 flex-1 text-[16px] text-text">{{ t("more.language") }}</span>
            <select
              :value="locale"
              :aria-label="t('more.language')"
              class="rounded-[8px] border-0 bg-surface py-1 pr-2 pl-1 text-[16px] text-text focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel"
              @change="onLocaleChange"
            >
              <option v-for="o in localeOptions" :key="o.value" :value="o.value">
                {{ o.label }}
              </option>
            </select>
          </li>

          <li class="flex min-h-14 flex-col items-start gap-2 bg-surface px-4 py-2 sm:flex-row sm:items-center sm:gap-3">
            <span class="flex min-w-0 flex-1 flex-col">
              <span class="text-[16px] text-text">{{ t("more.defaultRadius") }}</span>
              <span class="text-[13px] text-hint">{{ t("more.defaultRadiusHint") }}</span>
            </span>
            <SegmentedControl
              :model-value="radiusValue"
              :options="RADIUS_OPTIONS"
              :aria-label="t('more.defaultRadius')"
              @update:model-value="onRadiusChange"
            />
          </li>
        </ListGroup>
      </section>

      <section :aria-label="t('more.info')" class="flex flex-col">
        <ListGroup :header="t('more.info')">
          <ListRow
            v-for="item in INFO_ITEMS"
            :key="item.to"
            :to="item.to"
            :title="item.label"
            :subtitle="item.description"
            chevron
            indent
          >
            <template #leading>
              <span
                aria-hidden="true"
                :class="[
                  'flex size-[30px] shrink-0 items-center justify-center rounded-[8px]',
                  item.tileClass,
                ]"
              >
                <component :is="item.icon" :size="18" aria-hidden="true" />
              </span>
            </template>
          </ListRow>
        </ListGroup>
      </section>

      <footer class="pt-2 text-center text-xs text-hint md:col-span-2">
        {{ t("more.footer") }}
      </footer>
    </div>
  </div>
</template>
