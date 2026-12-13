import React, { useState } from 'react'
import { Contrast, Monitor, Moon, Sun } from 'lucide-react'
import { THEMES, getTheme, nextTheme, setTheme } from '../lib/theme.js'

const ICONS = { system: Monitor, dark: Moon, light: Sun, contrast: Contrast }

export function ThemeToggle() {
  const [theme, setState] = useState(getTheme)
  const label = THEMES.find(([id]) => id === theme)[1]
  const Icon = ICONS[theme]
  function cycle() {
    const next = nextTheme(theme)
    setTheme(next)
    setState(next)
  }
  return (
    <button
      type="button"
      className="u-theme-toggle"
      onClick={cycle}
      aria-label={`Tema: ${label}. Clique para trocar.`}
      title="Trocar tema"
    >
      <Icon size={16} strokeWidth={2} aria-hidden="true" />
      <span>Tema: {label}</span>
    </button>
  )
}
