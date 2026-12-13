// Transient notifications. Any module can call toast(); the ToastHost mounted
// once in the app shell renders them in an aria-live region.

let listener = null
let nextId = 1

export function setToastListener(fn) {
  listener = fn
  return () => {
    if (listener === fn) listener = null
  }
}

export function toneOf(message) {
  return /^erro\b/i.test(String(message).trim()) ? 'error' : 'info'
}

export function toast(message, options = {}) {
  if (!message) return null
  const tone = options.tone || toneOf(message)
  const item = {
    id: nextId++,
    message: String(message),
    tone,
    // Errors stay longer so they can be read; info goes away quickly.
    duration: options.duration ?? (tone === 'error' ? 10000 : 5000),
  }
  if (listener) listener(item)
  else if (tone === 'error') console.error(item.message)
  return item.id
}

// Relative time in Portuguese for "last updated" labels.
export function relativeTime(value, now = Date.now()) {
  if (!value) return 'nunca'
  const then = new Date(value).getTime()
  if (Number.isNaN(then)) return 'nunca'
  const minutes = Math.round((now - then) / 60000)
  if (minutes < 1) return 'agora'
  if (minutes < 60) return `há ${minutes} min`
  const hours = Math.round(minutes / 60)
  if (hours < 24) return `há ${hours} h`
  const days = Math.round(hours / 24)
  return days === 1 ? 'há 1 dia' : `há ${days} dias`
}
