<script setup lang="ts">
import { computed } from 'vue'
import { RouterLink, useRouter } from 'vue-router'
import type { NearbyStopDto } from '@/api/types'
import LineBadge from '@/components/LineBadge.vue'
import { t, tn } from '@/i18n'
import UiButton from '@/components/ui/UiButton.vue'
import UiMarquee from '@/components/ui/UiMarquee.vue'
import { TRANSPORT_ICON, TRANSPORT_LABEL, hasLines, stopPath } from '@/lib/transports'

const props = defineProps<{
  stop: NearbyStopDto
}>()

const router = useRouter()

const MAX_BADGES = 12

const ref = computed(() => props.stop.ref)
const transport = computed(() => ref.value.transport)
const linkable = computed(() => hasLines(transport.value))
const visibleLines = computed(() => props.stop.lines.slice(0, MAX_BADGES))
const hiddenCount = computed(() => Math.max(0, props.stop.lines.length - MAX_BADGES))
const linesLabel = computed(() => {
  const n = props.stop.lines.length
  if (n === 0) return t('peek.noLines')
  return tn('peek.lines', n)
})

const circleStyle = computed(() => ({
  color: `var(--t-${transport.value})`,
}))

function linePath(line: string): string {
  return `/linea/${transport.value}/${encodeURIComponent(line)}`
}

function openArrivals(): void {
  void router.push(stopPath(transport.value, ref.value.stationId))
}
</script>

<template>
  <div class="flex flex-col gap-4 p-4">
    <header class="flex items-center gap-3">
      <span
        class="flex size-10 shrink-0 items-center justify-center rounded-full bg-surface-2"
        :style="circleStyle"
      >
        <component :is="TRANSPORT_ICON[transport]" class="size-5" aria-hidden="true" />
      </span>
      <div class="flex min-w-0 flex-1 flex-col">
        <UiMarquee as="h2" class="text-headline text-text">{{ ref.name }}</UiMarquee>
        <p class="text-footnote text-hint">
          {{ TRANSPORT_LABEL[transport] }}<template v-if="transport !== 'bicimad'"> · {{ linesLabel }}</template>
        </p>
      </div>
    </header>

    <div v-if="visibleLines.length > 0" class="flex flex-wrap items-center gap-1.5">
      <template v-for="line in visibleLines" :key="line">
        <RouterLink
          v-if="linkable"
          :to="linePath(line)"
          class="no-underline focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand rounded-[8px]"
        >
          <LineBadge size="sm" :transport="transport" :line="line" />
        </RouterLink>
        <LineBadge v-else size="sm" :transport="transport" :line="line" />
      </template>
      <span
        v-if="hiddenCount > 0"
        class="inline-flex h-6 items-center rounded-md bg-surface-2 px-2 text-sm font-semibold text-hint"
      >
        +{{ hiddenCount }}
      </span>
    </div>

    <UiButton variant="primary" block @click="openArrivals">{{ transport === 'bicimad' ? t('peek.viewStation') : t('peek.viewArrivals') }}</UiButton>
  </div>
</template>
