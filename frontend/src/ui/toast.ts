import { reactive } from 'vue'

export type ToastKind = 'info' | 'success' | 'error'

export interface ToastItem {
  id: number
  text: string
  kind: ToastKind
}

export const toasts = reactive<ToastItem[]>([])

let counter = 0

export function notify(text: string, kind: ToastKind = 'info'): void {
  const id = ++counter
  toasts.push({ id, text, kind })
  window.setTimeout(() => {
    const index = toasts.findIndex((toast) => toast.id === id)
    if (index >= 0) toasts.splice(index, 1)
  }, 4200)
}

export function errorMessage(error: unknown): string {
  return error instanceof Error ? error.message : String(error)
}
