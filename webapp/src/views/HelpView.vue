<script setup lang="ts">
import { CircleHelp, Clock, Info, MapPin, ShieldCheck, Star } from "@lucide/vue";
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
  { command: "/borrar", description: "Elimina toda la información sobre ti. No se puede deshacer." },
];
</script>

<template>
  <article class="flex flex-col">
    <PageHeader back title="Ayuda" @back="goBack" />

    <div
      class="mx-auto grid w-full max-w-6xl gap-4 p-4 md:grid-cols-2 md:gap-6 md:p-6 lg:p-8"
    >
      <UiCard as="section" class="flex flex-col gap-4 md:col-span-2">
        <header class="flex items-center gap-2">
          <Info :size="20" class="shrink-0 text-brand" aria-hidden="true" />
          <h2 class="text-title text-text">Cómo usar la app</h2>
        </header>

        <div class="flex items-start gap-3">
          <Clock :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="text-headline text-text">¿Cuándo llega mi transporte?</h3>
            <p class="text-sm text-hint text-pretty">
              Busca la parada en Buscar o mira Cerca. «5 min» es lo que falta; «Llegando», menos de 1 minuto. Si falta más de 2 h verás la hora, «a las 00:18». El andén (Metro) o la vía (Cercanías) indica desde dónde sale el tren.
            </p>
          </div>
        </div>

        <div class="flex items-start gap-3">
          <MapPin :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="text-headline text-text">¿Qué paradas tengo cerca?</h3>
            <p class="text-sm text-hint text-pretty">
              Cerca te localiza y lista las paradas a tu alrededor. «62 m» es la distancia en línea recta hasta la parada.
            </p>
          </div>
        </div>

        <div class="flex items-start gap-3">
          <Star :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="text-headline text-text">¿Cómo guardo una parada?</h3>
            <p class="text-sm text-hint text-pretty">
              Toca la estrella de una parada y la verás en Inicio con sus próximas llegadas.
            </p>
          </div>
        </div>

        <div class="flex items-start gap-3">
          <CircleHelp :size="18" class="mt-0.5 shrink-0 text-brand" aria-hidden="true" />
          <div class="flex flex-col gap-1">
            <h3 class="text-headline text-text">¿Qué significa «Sin tiempos ahora»?</h3>
            <p class="text-sm text-hint text-pretty">
              El servicio no ha dado tiempos para esa parada. Abre la parada y pulsa Reintentar.
            </p>
          </div>
        </div>
      </UiCard>

      <UiCard as="section" class="flex flex-col gap-3 md:col-span-2">
        <header class="flex items-center gap-2">
          <ShieldCheck :size="20" class="shrink-0 text-brand" aria-hidden="true" />
          <h2 class="text-title text-text">Privacidad</h2>
        </header>
        <p class="text-sm text-text">
          La ubicación solo se usa para buscar paradas cercanas. No se guarda ni se
          registra.
        </p>
      </UiCard>

      <details class="md:col-span-2">
        <summary
          class="flex min-h-11 cursor-pointer items-center px-4 text-footnote font-medium text-hint"
        >
          Usar el bot en el chat
        </summary>
        <div class="flex flex-col gap-3 pt-2">
          <p class="px-4 text-sm text-hint">
            También puedes usarme en modo inline: escribe
            <code class="font-mono text-brand">@crtmadrid_bot</code> seguido de
            bici, metro, cercanias, emt o interurbano, y un texto (nombre o número
            de parada en bici, emt e interurbano).
          </p>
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
        </div>
      </details>

      <UiCard as="section" class="flex flex-col gap-2 md:col-span-2">
        <h2 class="text-title text-text">Créditos</h2>
        <p class="text-footnote text-hint text-pretty">
          Los logotipos de Metro de Madrid, EMT Madrid, BiciMAD, Cercanías (Renfe) y
          Autobuses Interurbanos son marcas de sus titulares y se usan solo para
          identificar cada servicio.
        </p>
        <p class="text-footnote text-hint text-pretty">
          Proceden de Wikimedia Commons: EMTlogo.svg (CC BY-SA 4.0),
          MadridMetro-BusInterurbano.svg (CC BY-SA 3.0) y Logo bicimad.svg (dominio
          público, letras reorganizadas).
        </p>
      </UiCard>
    </div>
  </article>
</template>
