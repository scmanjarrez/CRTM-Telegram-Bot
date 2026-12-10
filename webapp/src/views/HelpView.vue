<script setup lang="ts">
import { CircleHelp, Clock, Info, MapPin, ShieldCheck, Star } from "@lucide/vue";
import { useRouter } from "vue-router";
import PageHeader from "@/components/ui/PageHeader.vue";
import UiCard from "@/components/ui/UiCard.vue";
import ListGroup from "@/components/ui/ListGroup.vue";
import ListRow from "@/components/ui/ListRow.vue";
import { t } from "@/i18n";

interface HelpCommand {
  command: string;
  descriptionKey: string;
}

const router = useRouter();

function goBack(): void {
  if (typeof window.history.state?.back === "string") {
    router.back();
  } else {
    router.push("/");
  }
}

const COMMANDS: readonly HelpCommand[] = [
  { command: "/tiempo", descriptionKey: "help.cmdTiempo" },
  { command: "/bici", descriptionKey: "help.cmdBici" },
  { command: "/metro", descriptionKey: "help.cmdMetro" },
  { command: "/cercanias", descriptionKey: "help.cmdCercanias" },
  { command: "/emt", descriptionKey: "help.cmdEmt" },
  { command: "/interurbano", descriptionKey: "help.cmdInterurbano" },
  { command: "/cerca", descriptionKey: "help.cmdCerca" },
  { command: "/linea", descriptionKey: "help.cmdLinea" },
  { command: "/planos", descriptionKey: "help.cmdPlanos" },
  { command: "/tarifas", descriptionKey: "help.cmdTarifas" },
  { command: "/favoritos", descriptionKey: "help.cmdFavoritos" },
  { command: "/renombrar", descriptionKey: "help.cmdRenombrar" },
  { command: "/start", descriptionKey: "help.cmdStart" },
  { command: "/ayuda", descriptionKey: "help.cmdAyuda" },
  { command: "/sugerir", descriptionKey: "help.cmdSugerir" },
  { command: "/informar", descriptionKey: "help.cmdInformar" },
  { command: "/donar", descriptionKey: "help.cmdDonar" },
  { command: "/borrar", descriptionKey: "help.cmdBorrar" },
];
</script>

<template>
  <article class="flex flex-col">
    <PageHeader back :title="t('help.title')" @back="goBack" />

    <div
      class="mx-auto grid w-full max-w-6xl gap-4 p-4 md:grid-cols-2 md:gap-6 md:p-6 lg:p-8"
    >
      <UiCard as="section" class="flex flex-col gap-4 md:col-span-2">
        <header class="flex items-center gap-2">
          <Info :size="20" class="shrink-0 text-brand" aria-hidden="true" />
          <h2 class="text-title text-text">{{ t("help.usageTitle") }}</h2>
        </header>

        <div class="flex items-start gap-3">
          <Clock :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="text-headline text-text">{{ t("help.whenTitle") }}</h3>
            <p class="text-sm text-hint text-pretty">
              {{ t("help.whenBody") }}
            </p>
          </div>
        </div>

        <div class="flex items-start gap-3">
          <MapPin :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="text-headline text-text">{{ t("help.nearbyTitle") }}</h3>
            <p class="text-sm text-hint text-pretty">
              {{ t("help.nearbyBody") }}
            </p>
          </div>
        </div>

        <div class="flex items-start gap-3">
          <Star :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="text-headline text-text">{{ t("help.saveTitle") }}</h3>
            <p class="text-sm text-hint text-pretty">
              {{ t("help.saveBody") }}
            </p>
          </div>
        </div>

        <div class="flex items-start gap-3">
          <CircleHelp :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="text-headline text-text">{{ t("help.noTimesTitle") }}</h3>
            <p class="text-sm text-hint text-pretty">
              {{ t("help.noTimesBody") }}
            </p>
          </div>
        </div>
      </UiCard>

      <UiCard as="section" class="flex flex-col gap-3 md:col-span-2">
        <header class="flex items-center gap-2">
          <ShieldCheck :size="20" class="shrink-0 text-brand" aria-hidden="true" />
          <h2 class="text-title text-text">{{ t("help.privacyTitle") }}</h2>
        </header>
        <p class="text-sm text-text">
          {{ t("help.privacyBody") }}
        </p>
      </UiCard>

      <details class="md:col-span-2">
        <summary
          class="flex min-h-11 cursor-pointer items-center px-4 text-footnote font-medium text-hint"
        >
          {{ t("help.inlineSummary") }}
        </summary>
        <div class="flex flex-col gap-3 pt-2">
          <p class="px-4 text-sm text-hint">
            {{ t("help.inlinePrefix") }}
            <code class="font-mono text-brand">@crtmadrid_bot</code>
            {{ t("help.inlineSuffix") }}
          </p>
          <ListGroup>
            <ListRow
              v-for="item in COMMANDS"
              :key="item.command"
              :title="item.command"
              :subtitle="t(item.descriptionKey)"
            >
              <template #title>
                <code class="truncate font-mono text-sm text-brand">{{ item.command }}</code>
              </template>
            </ListRow>
          </ListGroup>
        </div>
      </details>

      <UiCard as="section" class="flex flex-col gap-2 md:col-span-2">
        <h2 class="text-title text-text">{{ t("help.creditsTitle") }}</h2>
        <p class="text-footnote text-hint text-pretty">
          {{ t("help.creditsBrands") }}
        </p>
        <p class="text-footnote text-hint text-pretty">
          {{ t("help.creditsSources") }}
        </p>
      </UiCard>
    </div>
  </article>
</template>
