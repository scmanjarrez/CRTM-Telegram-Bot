import { ref } from "vue";

export interface ToastOptions {
  message: string;
  actionLabel?: string;
  onAction?: () => void;
  durationMs?: number;
}

export interface ToastState {
  id: number;
  message: string;
  actionLabel?: string;
  onAction?: () => void;
}

const DEFAULT_DURATION_MS = 5000;

const toast = ref<ToastState | null>(null);
let nextId = 0;
let timer: ReturnType<typeof setTimeout> | undefined;

function clearTimer(): void {
  if (timer !== undefined) {
    clearTimeout(timer);
    timer = undefined;
  }
}

function dismiss(): void {
  clearTimer();
  toast.value = null;
}

function show(opts: ToastOptions): void {
  clearTimer();
  nextId += 1;
  toast.value = {
    id: nextId,
    message: opts.message,
    actionLabel: opts.actionLabel,
    onAction: opts.onAction,
  };
  timer = setTimeout(dismiss, opts.durationMs ?? DEFAULT_DURATION_MS);
}

export function useToast() {
  return { toast, show, dismiss };
}
