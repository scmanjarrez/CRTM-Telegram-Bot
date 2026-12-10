import { computed, shallowRef, type ComputedRef, type Ref } from 'vue'
import { ApiError } from '@/api/client'
import { t } from '@/i18n'

export interface UseAsyncOptions {
  immediate?: boolean
}

export interface UseAsyncReturn<T> {
  data: Ref<T | null>
  loading: Ref<boolean>
  error: Ref<ApiError | null>
  notStarted: ComputedRef<boolean>
  run: () => Promise<void>
}

function toApiError(err: unknown): ApiError {
  if (err instanceof ApiError) return err
  const detail = err instanceof Error ? err.message : t('errors.network')
  return new ApiError(0, 'network', detail)
}

export function useAsync<T>(
  fn: () => Promise<T>,
  opts: UseAsyncOptions = {},
): UseAsyncReturn<T> {
  const data = shallowRef<T | null>(null)
  const loading = shallowRef(false)
  const error = shallowRef<ApiError | null>(null)
  const notStarted = computed(() => error.value?.code === 'not_started')

  // Contador de peticiones: solo la más reciente puede actualizar el estado.
  let requestId = 0

  async function run(): Promise<void> {
    const current = ++requestId
    loading.value = true
    try {
      const result = await fn()
      if (current !== requestId) return
      data.value = result
      error.value = null
    } catch (err) {
      if (current !== requestId) return
      error.value = toApiError(err)
    } finally {
      if (current === requestId) loading.value = false
    }
  }

  if (opts.immediate ?? true) {
    void run()
  }

  return { data, loading, error, notStarted, run }
}
