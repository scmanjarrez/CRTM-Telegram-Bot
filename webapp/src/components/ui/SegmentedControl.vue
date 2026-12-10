<script setup lang="ts" generic="T extends string">
import { computed, nextTick, ref } from "vue";

const props = defineProps<{
  modelValue: T;
  options: readonly { value: T; label: string }[];
  ariaLabel?: string;
}>();

const emit = defineEmits<{
  "update:modelValue": [value: T];
}>();

const buttons = ref<HTMLElement[]>([]);

const activeIndex = computed(() =>
  props.options.findIndex((o) => o.value === props.modelValue),
);

function select(index: number): void {
  const option = props.options[index];
  if (!option || option.value === props.modelValue) return;
  emit("update:modelValue", option.value);
}

function onKeydown(event: KeyboardEvent): void {
  const count = props.options.length;
  if (count === 0) return;
  let next: number | null = null;
  if (event.key === "ArrowRight" || event.key === "ArrowDown") {
    next = (activeIndex.value + 1 + count) % count;
  } else if (event.key === "ArrowLeft" || event.key === "ArrowUp") {
    next = (activeIndex.value - 1 + count) % count;
  }
  if (next === null) return;
  event.preventDefault();
  select(next);
  void nextTick(() => buttons.value[next]?.focus());
}
</script>

<template>
  <div
    role="radiogroup"
    :aria-label="props.ariaLabel"
    class="inline-flex h-10 items-center gap-0 rounded-[10px] bg-surface-3 p-0.5"
    @keydown="onKeydown"
  >
    <button
      v-for="(option, index) in props.options"
      :key="option.value"
      :ref="(el) => { if (el) buttons[index] = el as HTMLElement; }"
      type="button"
      role="radio"
      :aria-checked="option.value === props.modelValue ? 'true' : 'false'"
      :tabindex="option.value === props.modelValue ? 0 : -1"
      :class="[
        'relative inline-flex h-9 min-w-0 flex-1 items-center justify-center rounded-[8px] px-3 text-[14px] font-semibold before:absolute before:inset-x-0 before:-inset-y-1 before:content-[\'\'] transition duration-150 ease-out focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-brand-pastel motion-reduce:transition-none',
        option.value === props.modelValue
          ? 'bg-surface text-text shadow-card'
          : 'bg-transparent text-hint',
      ]"
      @click="select(index)"
    >
      {{ option.label }}
    </button>
  </div>
</template>
