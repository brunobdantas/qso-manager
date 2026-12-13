export type Theme = 'system' | 'dark' | 'light' | 'contrast'

export const THEMES: [Theme, string][] = [
  ['system', 'Sistema'],
  ['dark', 'Escuro'],
  ['light', 'Claro'],
  ['contrast', 'Alto contraste'],
]

const KEY = 'qso-manager.theme'

export function getTheme(): Theme {
  try {
    const value = window.localStorage.getItem(KEY)
    return THEMES.some(([id]) => id === value) ? (value as Theme) : 'system'
  } catch {
    return 'system'
  }
}

export function applyTheme(
  theme: Theme,
  root: HTMLElement = document.documentElement,
): void {
  if (theme === 'system') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', theme)
}

export function setTheme(theme: Theme): void {
  try {
    window.localStorage.setItem(KEY, theme)
  } catch {}
  applyTheme(theme)
}

export function nextTheme(theme: Theme): Theme {
  const index = THEMES.findIndex(([id]) => id === theme)
  return THEMES[(index + 1) % THEMES.length][0]
}
