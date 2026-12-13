// Promise-based confirmation for actions that change data.
//
// `confirmAction` replaces window.confirm: it resolves to true or false once
// the person answers the in-app dialog rendered by <ConfirmHost/>. Without a
// mounted host (for instance in isolated tests) it falls back to the native
// dialog so that a destructive action is never confirmed silently.

let listener = null

export function setConfirmListener(fn) {
  listener = fn
  return () => {
    if (listener === fn) listener = null
  }
}

export function confirmAction(request) {
  const options =
    typeof request === 'string' ? { message: request } : { ...request }
  if (!listener) return Promise.resolve(window.confirm(options.message))
  return new Promise((resolve) => listener({ ...options, resolve }))
}
