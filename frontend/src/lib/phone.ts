import { toast } from './toast.ts'

// The Android app shows this same interface in a WebView, which cannot save a
// download or colour the system bars. It asks the server inside the app
// (mobile/python/server.py), which hands both to Android.
export const onPhone = (): boolean =>
  navigator.userAgent.includes('QSOManagerAndroid')

export async function saveOnPhone(name: string, content: Blob): Promise<void> {
  try {
    const response = await fetch(
      '/android/save?name=' + encodeURIComponent(name),
      { method: 'POST', body: content },
    )
    const answer = await response.json()
    if (!response.ok) throw new Error(answer.detail)
    toast(`${answer.name} salvo em Downloads, na pasta QSO Manager.`)
  } catch (e) {
    toast('Erro: ' + (e as Error).message)
  }
}

function hex(color: string): string | null {
  const parts = color.match(/\d+/g)?.slice(0, 3)
  if (parts?.length !== 3) return null
  return (
    '#' + parts.map((n) => Number(n).toString(16).padStart(2, '0')).join('')
  )
}

export function paintSystemBars(): void {
  const color = hex(getComputedStyle(document.body).backgroundColor)
  if (!color) return
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(color.slice(i, i + 2), 16))
  const light = r * 299 + g * 587 + b * 114 > 128000
  const query = new URLSearchParams({ color, light: light ? '1' : '0' })
  fetch('/android/bars?' + query, { method: 'POST' }).catch(() => {})
}

export function followSystemBars(): void {
  paintSystemBars()
  new MutationObserver(paintSystemBars).observe(document.documentElement, {
    attributeFilter: ['data-theme'],
  })
  window
    .matchMedia('(prefers-color-scheme: light)')
    .addEventListener('change', paintSystemBars)
}
