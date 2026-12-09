<script setup lang="ts">
import { computed } from "vue";
import { RouterLink } from "vue-router";
import type { RouteStopDto, Transport } from "@/api/types";
import UiMarquee from "@/components/ui/UiMarquee.vue";
import { t } from "@/i18n";
import { lineColor } from "@/lib/lineColors";
import { stopPath } from "@/lib/transports";

const props = defineProps<{
  stops: RouteStopDto[];
  transport: Transport;
  activeId?: number;
  line?: string;
}>();

const railColor = computed<string | null>(() =>
  props.line ? lineColor(props.transport, props.line).bg : null,
);

function isActive(id: number): boolean {
  return props.activeId === id;
}
</script>

<template>
  <ol
    class="flex flex-col overflow-hidden"
    :aria-label="t('routeDiagram.stopsAria')"
  >
    <li v-for="(stop, index) in props.stops" :key="stop.id">
      <RouterLink
        :to="stopPath(props.transport, String(stop.id))"
        class="relative flex min-h-12 items-center gap-3 py-2 pl-10 pr-3 text-text no-underline transition-opacity duration-150 active:opacity-80 focus-visible:ring-2 focus-visible:ring-brand focus-visible:outline-none"
        :class="isActive(stop.id) ? 'bg-brand-soft' : ''"
        :aria-current="isActive(stop.id) ? 'step' : undefined"
      >
        <span
          aria-hidden="true"
          class="absolute left-[18.5px] w-[3px]"
          :class="[
            railColor ? '' : 'bg-brand',
            index === 0
              ? 'top-1/2 bottom-0'
              : index === props.stops.length - 1
                ? 'top-0 h-1/2'
                : 'top-0 bottom-0',
          ]"
          :style="railColor ? { backgroundColor: railColor } : undefined"
        />
        <span
          aria-hidden="true"
          class="absolute top-1/2 left-[14px] size-3 -translate-y-1/2 rounded-full"
          :class="
            isActive(stop.id)
              ? 'bg-brand ring-[3px] ring-brand-soft'
              : railColor
                ? ''
                : 'bg-brand'
          "
          :style="
            !isActive(stop.id) && railColor
              ? { backgroundColor: railColor }
              : undefined
          "
        />
        <UiMarquee as="span" class="min-w-0 flex-1 text-base font-medium">
          {{ stop.name }}
        </UiMarquee>
        <span class="shrink-0 text-[15px] tabular-nums text-hint">{{
          stop.id
        }}</span>
      </RouterLink>
    </li>
  </ol>
</template>
