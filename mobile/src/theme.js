// Same theme key and values as the desktop app (frontend/src/lib/theme.ts):
// 'system' follows the phone; 'dark', 'light' and 'contrast' are explicit.
export const THEMES = [
  ['system', 'Sistema'],
  ['dark', 'Escuro'],
  ['light', 'Claro'],
  ['contrast', 'Alto contraste'],
]

const KEY = 'qso-manager.theme'

export function getTheme() {
  try {
    const value = window.localStorage.getItem(KEY)
    return THEMES.some(([id]) => id === value) ? value : 'system'
  } catch {
    return 'system'
  }
}

export function applyTheme(theme, root = document.documentElement) {
  if (theme === 'system') root.removeAttribute('data-theme')
  else root.setAttribute('data-theme', theme)
}

export function setTheme(theme) {
  try {
    window.localStorage.setItem(KEY, theme)
  } catch {
    // Storage can be unavailable in private WebViews; the choice still applies.
  }
  applyTheme(theme)
}

export function nextTheme(theme) {
  const index = THEMES.findIndex(([id]) => id === theme)
  return THEMES[(index + 1) % THEMES.length][0]
}
