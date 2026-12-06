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
import UiCard from "@/components/ui/UiCard.vue";
import { useAsync } from "@/composables/useAsync";
import { useTheme } from "@/composables/useTheme";
import type { ThemeMode } from "@/telegram";

interface MoreItem {
  to: string;
  label: string;
  description: string;
  icon: typeof MapIcon;
  /** Clases de la tesela 30x30 (fondo de color + icono en contraste). */
  tileClass: string;
}

const INFO_ITEMS: readonly MoreItem[] = [
  {
    to: "/planos",
    label: "Planos",
    description: "Mapas de la red de transporte",
    icon: MapIcon,
    tileClass: "bg-t-metro text-white",
  },
  {
    to: "/tarifas",
    label: "Tarifas",
    description: "Billetes y abonos",
    icon: Ticket,
    tileClass: "bg-t-emt text-white",
  },
  {
    to: "/tiempo",
    label: "Tiempo",
    description: "Previsión meteorológica",
    icon: CloudSun,
    tileClass: "bg-brand-pastel text-on-brand-pastel",
  },
  {
    to: "/ayuda",
    label: "Ayuda",
    description: "Comandos y privacidad",
    icon: CircleHelp,
    tileClass: "bg-brand text-white",
  },
];

const THEME_OPTIONS: readonly { value: ThemeMode; label: string }[] = [
  { value: "auto", label: "Auto" },
  { value: "light", label: "Claro" },
  { value: "dark", label: "Oscuro" },
];

const COMMANDS: readonly string[] = [
  "/metro",
  "/cercanias",
  "/bici",
  "/emt",
  "/interurbano",
  "/cerca",
  "/linea",
  "/favoritos",
];

const { mode, setMode } = useTheme();

const me = useAsync(() => api.me());

const firstName = computed(() => me.data.value?.firstName?.trim() ?? "");

const initial = computed(() =>
  firstName.value ? firstName.value.charAt(0).toUpperCase() : "",
);
</script>

<template>
  <div class="flex flex-col">
    <PageHeader mode="large" title="Más">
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
      <section aria-label="Ajustes" class="flex flex-col">
        <ListGroup header="Ajustes">
          <li class="flex min-h-14 items-center gap-3 bg-surface px-4 py-2">
            <span class="min-w-0 flex-1 text-[16px] text-text">Tema</span>
            <SegmentedControl
              :model-value="mode"
              :options="THEME_OPTIONS"
              aria-label="Tema de la aplicación"
              @update:model-value="setMode"
            />
          </li>
        </ListGroup>
      </section>

      <section aria-label="Información" class="flex flex-col">
        <ListGroup header="Información">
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

      <section aria-labelledby="more-commands" class="flex flex-col gap-2">
        <h2 id="more-commands" class="px-1 text-footnote text-hint">
          Comandos del bot
        </h2>
        <UiCard>
          <ul class="flex flex-wrap gap-2">
            <li v-for="cmd in COMMANDS" :key="cmd">
              <code
                class="inline-flex min-h-9 items-center rounded-full bg-surface-2 px-3 font-mono text-sm text-brand"
              >
                {{ cmd }}
              </code>
            </li>
          </ul>
        </UiCard>
      </section>

      <footer class="pt-2 text-center text-xs text-hint md:col-span-2">
        CRTM · Transporte público de Madrid
      </footer>
    </div>
  </div>
</template>
