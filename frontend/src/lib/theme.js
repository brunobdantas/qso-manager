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
  } catch {}
  applyTheme(theme)
}

export function nextTheme(theme) {
  const index = THEMES.findIndex(([id]) => id === theme)
  return THEMES[(index + 1) % THEMES.length][0]
}
