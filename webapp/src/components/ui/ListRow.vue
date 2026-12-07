<script setup lang="ts">
import { useAttrs } from "vue";
import { RouterLink, type RouteLocationRaw } from "vue-router";
import { ChevronRight } from "@lucide/vue";
import UiMarquee from "@/components/ui/UiMarquee.vue";

defineOptions({ inheritAttrs: false });

const attrs = useAttrs();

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

// Attrs no reactivos en computed: se evalúan en cada render.
const isLink = (): boolean => Boolean(props.to);
const isButton = (): boolean => !props.to && attrs.onClick !== undefined;

const rowTag = () => (isLink() ? RouterLink : isButton() ? "button" : "div");

const rowAttrs = (): Record<string, unknown> => {
  if (isLink()) return { ...attrs, to: props.to };
  if (isButton()) return { type: "button", ...attrs };
  return { ...attrs };
};

const contentClass = (): string[] => {
  const base = [
    "flex w-full min-h-14 items-center gap-3 px-4 py-2 text-left",
    props.selected ? "bg-surface-2" : "bg-surface",
  ];
  if (!isLink() && !isButton()) return base;
  return [
    ...base,
    "focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand",
    "active:bg-surface-3 transition-colors duration-150",
  ];
};
</script>

<template>
  <component
    :is="props.as"
    :class="['list-row relative', props.indent ? 'list-row--indent' : '']"
  >
    <component :is="rowTag()" v-bind="rowAttrs()" :class="contentClass()">
      <slot name="leading" />
      <span class="flex min-w-0 flex-1 flex-col">
        <slot name="title">
          <UiMarquee as="span" class="text-[16px] text-text">{{ props.title }}</UiMarquee>
        </slot>
        <UiMarquee
          v-if="props.subtitle"
          as="span"
          class="text-footnote text-hint"
        >
          {{ props.subtitle }}
        </UiMarquee>
      </span>
      <slot name="trailing" />
      <ChevronRight
        v-if="props.chevron"
        :size="18"
        class="shrink-0 text-hint"
        aria-hidden="true"
      />
    </component>
  </component>
</template>
