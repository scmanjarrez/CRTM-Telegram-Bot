<script setup lang="ts">
import { AtSign, Clock, Home, Info, MapPin, Search, ShieldCheck, Star, TrainFront } from "@lucide/vue";
import { useRouter } from "vue-router";
import PageHeader from "@/components/ui/PageHeader.vue";
import UiCard from "@/components/ui/UiCard.vue";
import ListGroup from "@/components/ui/ListGroup.vue";
import ListRow from "@/components/ui/ListRow.vue";

interface HelpCommand {
  command: string;
  description: string;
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
  { command: "/tiempo", description: "Información sobre el tiempo" },
  { command: "/bici", description: "Estadísticas de la estación de bicimad" },
  { command: "/metro", description: "Tiempos de la estación de metro" },
  { command: "/cercanias", description: "Tiempos de la estación de cercanías" },
  { command: "/emt", description: "Tiempos de la parada de autobuses" },
  { command: "/interurbano", description: "Tiempos de la parada de interurbano" },
  { command: "/cerca", description: "Paradas cercanas a tu ubicación" },
  { command: "/linea", description: "Paradas de una línea de autobús" },
  { command: "/planos", description: "Planos de transporte" },
  { command: "/tarifas", description: "Billetes y abonos" },
  { command: "/favoritos", description: "Lista de favoritos" },
  { command: "/renombrar", description: "Renombrar un favorito" },
  { command: "/start", description: "Inicia el bot (obligatorio la primera vez)" },
  { command: "/ayuda", description: "Lista de comandos" },
  { command: "/sugerir", description: "Enviar una sugerencia" },
  { command: "/informar", description: "Informar sobre un problema" },
  { command: "/donar", description: "Hacer un donativo (ko-fi)" },
  { command: "/borrar", description: "Elimina toda la información sobre ti" },
];
</script>

<template>
  <article class="flex flex-col">
    <PageHeader mode="nav" back title="Ayuda" @back="goBack" />

    <div
      class="mx-auto grid w-full max-w-6xl gap-4 p-4 md:grid-cols-2 md:gap-6 md:p-6 lg:p-8"
    >
      <UiCard as="section" class="flex flex-col gap-3 md:col-span-2">
        <header class="flex items-center gap-2">
          <Info :size="20" class="shrink-0 text-brand" aria-hidden="true" />
          <h2 class="text-title text-text">Cómo usar la app</h2>
        </header>
        <ul class="flex flex-col gap-3">
          <li class="flex items-start gap-3">
            <Home :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
            <span class="text-sm text-text">Inicio: tus favoritos con sus próximas llegadas (cuando guardes alguno) y accesos a Cerca y a cada transporte.</span>
          </li>
          <li class="flex items-start gap-3">
            <Search :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
            <span class="text-sm text-text">Buscar: escribe el nombre o el número de una parada o línea.</span>
          </li>
          <li class="flex items-start gap-3">
            <MapPin :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
            <span class="text-sm text-text">Cerca: te localiza y lista las paradas a tu alrededor.</span>
          </li>
          <li class="flex items-start gap-3">
            <Star :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
            <span class="text-sm text-text">Favoritos: toca la estrella de una parada para verla en Inicio.</span>
          </li>
          <li class="flex items-start gap-3">
            <TrainFront :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
            <span class="text-sm text-text">Andén / Vía: el andén (Metro) o la vía (Cercanías) desde donde sale el tren.</span>
          </li>
          <li class="flex items-start gap-3">
            <Clock :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
            <span class="text-sm text-text">Tiempos: «5 min» es lo que falta; con más de 1 h verás «1 h 23 min», y con más de 2 h la hora de llegada, «a las 00:18». «Llegando» es menos de 1 minuto.</span>
          </li>
          <li class="flex items-start gap-3">
            <MapPin :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
            <span class="text-sm text-text">«a 37 m» es la distancia en línea recta hasta la parada.</span>
          </li>
          <li class="flex items-start gap-3">
            <Clock :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
            <span class="text-sm text-text">Sin tiempos ahora: el servicio no ha dado tiempos para esa parada; abre la parada y pulsa Reintentar.</span>
          </li>
        </ul>
        <p class="text-sm text-hint">
          Para abrir la app, usa el botón de menú del chat con el bot.
        </p>
      </UiCard>

      <details class="md:col-span-2">
        <summary
          class="flex min-h-11 cursor-pointer items-center px-4 text-footnote font-medium text-hint"
        >
          Comandos del bot (en el chat)
        </summary>
        <ListGroup>
          <ListRow
            v-for="item in COMMANDS"
            :key="item.command"
            :title="item.command"
            :subtitle="item.description"
          >
            <template #title>
              <code class="truncate font-mono text-sm text-brand">{{ item.command }}</code>
            </template>
          </ListRow>
        </ListGroup>
      </details>

      <div class="flex flex-col gap-4">
        <UiCard as="section" class="flex flex-col gap-3">
          <header class="flex items-center gap-2">
            <AtSign :size="20" class="shrink-0 text-brand" aria-hidden="true" />
            <h2 class="text-title text-text">Modo inline</h2>
          </header>
          <p class="text-sm text-hint">
            También puedes usarme en modo inline: escribe
            <code class="font-mono text-brand">@crtmadrid_bot</code> seguido de
            bici, metro, cercanias, emt o interurbano, y un texto (nombre o número
            de parada en bici, emt e interurbano).
          </p>
        </UiCard>

        <UiCard as="section" class="flex flex-col gap-3">
          <header class="flex items-center gap-2">
            <ShieldCheck :size="20" class="shrink-0 text-brand" aria-hidden="true" />
            <h2 class="text-title text-text">Privacidad</h2>
          </header>
          <p class="text-sm text-text">
            La ubicación solo se usa para buscar paradas cercanas. No se guarda ni se
            registra.
          </p>
        </UiCard>
      </div>
    </div>
  </article>
</template>
