<script setup lang="ts">
import { computed } from "vue";
import { RouterLink, type RouteLocationRaw } from "vue-router";
import { ChevronRight } from "@lucide/vue";

defineOptions({ inheritAttrs: false });

const props = withDefaults(
  defineProps<{
    title: string;
    subtitle?: string;
    chevron?: boolean;
    selected?: boolean;
    to?: RouteLocationRaw;
    as?: string;
    indent?: boolean;
  }>(),
  {
    subtitle: undefined,
    chevron: false,
    selected: false,
    to: undefined,
    as: "li",
    indent: false,
  },
);

const contentClass = computed(() => [
  "flex w-full min-h-14 items-center gap-3 px-4 py-2 text-left",
  "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
  props.selected ? "bg-surface-2" : "bg-surface",
  "active:bg-surface-3 transition-colors duration-150",
]);
</script>

<template>
  <component
    :is="props.as"
    :class="['list-row relative', props.indent ? 'list-row--indent' : '']"
  >
    <RouterLink
      v-if="props.to"
      v-bind="$attrs"
      :to="props.to"
      :class="contentClass"
    >
      <slot name="leading" />
      <span class="flex min-w-0 flex-1 flex-col">
        <slot name="title">
          <span class="truncate text-[16px] text-text">{{ props.title }}</span>
        </slot>
        <span v-if="props.subtitle" class="truncate text-footnote text-hint">
          {{ props.subtitle }}
        </span>
      </span>
      <slot name="trailing" />
      <ChevronRight
        v-if="props.chevron"
        :size="18"
        class="shrink-0 text-hint"
        aria-hidden="true"
      />
    </RouterLink>
    <button v-else type="button" v-bind="$attrs" :class="contentClass">
      <slot name="leading" />
      <span class="flex min-w-0 flex-1 flex-col">
        <slot name="title">
          <span class="truncate text-[16px] text-text">{{ props.title }}</span>
        </slot>
        <span v-if="props.subtitle" class="truncate text-footnote text-hint">
          {{ props.subtitle }}
        </span>
      </span>
      <slot name="trailing" />
      <ChevronRight
        v-if="props.chevron"
        :size="18"
        class="shrink-0 text-hint"
        aria-hidden="true"
      />
    </button>
  </component>
</template>
