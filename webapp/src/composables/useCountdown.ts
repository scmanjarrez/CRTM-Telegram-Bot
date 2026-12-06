import { computed, onScopeDispose, readonly, ref, type Ref } from 'vue'

/** Reloj global compartido por todas las suscripciones (un único setInterval). */
const now = ref(Date.now())
let timer: number | undefined
let subscribers = 0

function tick(): void {
  now.value = Date.now()
}

function start(): void {
  if (timer !== undefined) return
  timer = window.setInterval(tick, 1000)
}

function stop(): void {
  if (timer === undefined) return
  window.clearInterval(timer)
  timer = undefined
}

function onVisibilityChange(): void {
  if (document.visibilityState === 'visible') {
    tick()
    start()
  } else {
    stop()
  }
}

function subscribe(): void {
  subscribers += 1
  if (subscribers !== 1) return
  document.addEventListener('visibilitychange', onVisibilityChange)
  if (document.visibilityState === 'visible') {
    tick()
    start()
  }
}

function unsubscribe(): void {
  subscribers -= 1
  if (subscribers > 0) return
  stop()
  document.removeEventListener('visibilitychange', onVisibilityChange)
}

/**
 * Segundos restantes descontando lo transcurrido desde `fetchedAt` (ISO).
 * Devuelve null si no hay estimación; nunca negativo.
 */
export function useCountdown(
  seconds: () => number | null,
  fetchedAt: () => string,
): Readonly<Ref<number | null>> {
  subscribe()
  onScopeDispose(unsubscribe)

  const remaining = computed<number | null>(() => {
    const base = seconds()
    if (base === null) return null
    const fetched = Date.parse(fetchedAt())
    const elapsed = Number.isNaN(fetched) ? 0 : (now.value - fetched) / 1000
    return Math.max(0, Math.floor(base - elapsed))
  })

  return readonly(remaining)
}
