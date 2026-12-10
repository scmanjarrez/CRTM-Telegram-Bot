<script setup lang="ts">
import { computed } from 'vue'
import type { Transport } from '@/api/types'
import { TRANSPORT_LABEL, TRANSPORT_ICON, TRANSPORT_ORDER } from '@/lib/transports'
import UiChip from '@/components/ui/UiChip.vue'

const props = withDefaults(
  defineProps<{
    modelValue: Transport[]
    multiple?: boolean
    options?: Transport[]
  }>(),
  {
    multiple: false,
    options: () => [...TRANSPORT_ORDER],
  },
)

const emit = defineEmits<{
  'update:modelValue': [value: Transport[]]
}>()

const items = computed(() => props.options)

function toggle(t: Transport): void {
  const active = props.modelValue.includes(t)
  if (!props.multiple) {
    if (!active) emit('update:modelValue', [t])
    return
  }
  emit(
    'update:modelValue',
    active ? props.modelValue.filter((v) => v !== t) : [...props.modelValue, t],
  )
}
</script>

<template>
  <div
    class="-mr-4 flex min-w-0 flex-1 snap-x snap-mandatory gap-2 overflow-x-auto pr-4 pb-1 [-ms-overflow-style:none] [scrollbar-width:none] [&::-webkit-scrollbar]:hidden"
    style="
      mask-image: linear-gradient(to right, transparent 0, #000 16px, #000 calc(100% - 16px), transparent 100%);
      -webkit-mask-image: linear-gradient(to right, transparent 0, #000 16px, #000 calc(100% - 16px), transparent 100%);
    "
    role="group"
  >
    <UiChip
      v-for="t in items"
      :key="t"
      class="shrink-0 snap-start"
      :selected="modelValue.includes(t)"
      @click="toggle(t)"
    >
      <template #icon>
        <component :is="TRANSPORT_ICON[t]" class="size-4" aria-hidden="true" />
      </template>
      <span>{{ TRANSPORT_LABEL[t] }}</span>
    </UiChip>
  </div>
</template>
