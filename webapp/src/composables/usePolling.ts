import { onScopeDispose } from 'vue'

/**
 * Repite `run` cada `intervalMs` mientras la pestaña esté visible.
 * Se pausa al ocultarse y refresca al volver a ser visible.
 * No lanza una petición si la anterior sigue en curso.
 */
export function usePolling(run: () => Promise<void>, intervalMs: number): void {
  let timer: number | undefined
  let inFlight: Promise<void> | null = null

  function tick(): void {
    if (inFlight !== null) return
    inFlight = run()
      .catch(() => undefined)
      .finally(() => {
        inFlight = null
      })
  }

  function start(): void {
    if (timer !== undefined) return
    timer = window.setInterval(tick, intervalMs)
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

  document.addEventListener('visibilitychange', onVisibilityChange)
  if (document.visibilityState === 'visible') {
    start()
  }

  onScopeDispose(() => {
    stop()
    document.removeEventListener('visibilitychange', onVisibilityChange)
  })
}
