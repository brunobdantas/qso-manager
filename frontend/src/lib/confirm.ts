// Promise-based confirmation for actions that change data.
//
// `confirmAction` replaces window.confirm: it resolves to true or false once
// the person answers the in-app dialog rendered by <ConfirmHost/>. Without a
// mounted host (for instance in isolated tests) it falls back to the native
// dialog so that a destructive action is never confirmed silently.

export interface ConfirmOptions {
  title?: string
  message: string
  confirmLabel?: string
  cancelLabel?: string
  tone?: 'danger' | 'default'
}

export interface ConfirmRequest extends ConfirmOptions {
  resolve: (answer: boolean) => void
}

type Listener = (request: ConfirmRequest) => void

let listener: Listener | null = null

export function setConfirmListener(fn: Listener): () => void {
  listener = fn
  return () => {
    if (listener === fn) listener = null
  }
}

export function confirmAction(
  request: string | ConfirmOptions,
): Promise<boolean> {
  const options: ConfirmOptions =
    typeof request === 'string' ? { message: request } : { ...request }
  if (!listener) return Promise.resolve(window.confirm(options.message))
  const current = listener
  return new Promise((resolve) => current({ ...options, resolve }))
}
