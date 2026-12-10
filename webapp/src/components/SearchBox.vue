<script setup lang="ts">
import { onBeforeUnmount, ref, watch } from 'vue'
import { Search, X } from '@lucide/vue'
import { t } from '@/i18n'

const DEBOUNCE_MS = 250

const props = withDefaults(
  defineProps<{
    modelValue: string
    placeholder?: string
    autofocus?: boolean
  }>(),
  { autofocus: false },
)

const emit = defineEmits<{
  'update:modelValue': [value: string]
}>()

const local = ref(props.modelValue)
let timer: ReturnType<typeof setTimeout> | undefined

function clearTimer(): void {
  if (timer !== undefined) {
    clearTimeout(timer)
    timer = undefined
  }
}

function onInput(event: Event): void {
  const value = (event.target as HTMLInputElement).value
  local.value = value
  clearTimer()
  timer = setTimeout(() => {
    timer = undefined
    emit('update:modelValue', value)
  }, DEBOUNCE_MS)
}

function clear(): void {
  local.value = ''
  clearTimer()
  emit('update:modelValue', '')
}

// Sincroniza cambios externos (p. ej. reset desde el padre) sin pisar la escritura en curso.
watch(
  () => props.modelValue,
  (value) => {
    if (timer === undefined && value !== local.value) local.value = value
  },
)

onBeforeUnmount(clearTimer)
</script>

<template>
  <div class="relative flex items-center">
    <Search class="pointer-events-none absolute left-3 size-4 text-hint" aria-hidden="true" />
    <input
      :value="local"
      type="search"
      enterkeyhint="search"
      maxlength="64"
      :placeholder="placeholder ?? t('common.search')"
      :autofocus="autofocus"
      class="h-11 w-full rounded-[14px] border-0 bg-surface-2 pl-9 pr-11 text-base text-text placeholder:text-hint focus:outline-none focus:ring-2 focus:ring-brand-pastel"
      @input="onInput"
    />
    <button
      v-if="local.length > 0"
      type="button"
      :aria-label="t('searchBox.clearAria')"
      class="absolute right-1 flex size-11 items-center justify-center text-hint"
      @click="clear"
    >
      <X class="size-4" aria-hidden="true" />
    </button>
  </div>
</template>

<style scoped>
input[type="search"]::-webkit-search-cancel-button,
input[type="search"]::-webkit-search-decoration {
  -webkit-appearance: none;
  appearance: none;
  display: none;
}
</style>
