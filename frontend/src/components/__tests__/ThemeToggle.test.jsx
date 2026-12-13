import React from 'react'
import { beforeEach, describe, expect, it } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ThemeToggle } from '../ThemeToggle.jsx'
import { applyTheme, getTheme, nextTheme } from '../../lib/theme.js'

describe('themes', () => {
  beforeEach(() => {
    localStorage.clear()
    document.documentElement.removeAttribute('data-theme')
  })

  it('follows the operating system until a theme is chosen', () => {
    expect(getTheme()).toBe('system')
    applyTheme('system')
    expect(document.documentElement).not.toHaveAttribute('data-theme')
    applyTheme('contrast')
    expect(document.documentElement).toHaveAttribute('data-theme', 'contrast')
  })

  it('cycles system, dark, light and high contrast', () => {
    expect(nextTheme('system')).toBe('dark')
    expect(nextTheme('dark')).toBe('light')
    expect(nextTheme('light')).toBe('contrast')
    expect(nextTheme('contrast')).toBe('system')
  })

  it('ignores an unknown stored value', () => {
    localStorage.setItem('qso-manager.theme', 'neon')
    expect(getTheme()).toBe('system')
  })

  it('switches and remembers the theme from the toggle', async () => {
    render(<ThemeToggle />)
    const button = screen.getByRole('button', { name: /Tema: Sistema/ })
    await userEvent.click(button)
    expect(document.documentElement).toHaveAttribute('data-theme', 'dark')
    expect(localStorage.getItem('qso-manager.theme')).toBe('dark')
    expect(button).toHaveAccessibleName(/Tema: Escuro/)
  })
})
