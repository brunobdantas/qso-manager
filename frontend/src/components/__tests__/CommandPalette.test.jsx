import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { act, fireEvent, render, screen } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import {
  CommandPalette,
  isPaletteShortcut,
  matches,
  openCommandPalette,
} from '../CommandPalette.jsx'

const NAV = [
  ['overview', 'Painel'],
  ['inbox', 'Conciliação'],
]

function renderPalette(props = {}) {
  return render(
    <QueryClientProvider client={new QueryClient()}>
      <CommandPalette
        nav={NAV}
        actions={[
          { id: 'sync', label: 'Atualizar todas as fontes', run: vi.fn() },
        ]}
        navigate={vi.fn()}
        onOpenQso={vi.fn()}
        {...props}
      />
    </QueryClientProvider>,
  )
}

describe('palette helpers', () => {
  it('recognises Ctrl+K and Cmd+K', () => {
    expect(isPaletteShortcut({ ctrlKey: true, key: 'k' })).toBe(true)
    expect(isPaletteShortcut({ metaKey: true, key: 'K' })).toBe(true)
    expect(isPaletteShortcut({ key: 'k' })).toBe(false)
  })

  it('matches words in any order, ignoring accents', () => {
    expect(matches('Ir para Conciliação', 'conciliacao')).toBe(true)
    expect(matches('Atualizar todas as fontes', 'fontes atual')).toBe(true)
    expect(matches('Painel', 'log')).toBe(false)
  })
})

describe('CommandPalette', () => {
  it('opens with Ctrl+K and navigates with the keyboard', () => {
    const navigate = vi.fn()
    renderPalette({ navigate })
    expect(screen.queryByRole('dialog')).toBeNull()
    fireEvent.keyDown(window, { key: 'k', ctrlKey: true })
    const input = screen.getByRole('combobox')
    fireEvent.change(input, { target: { value: 'concil' } })
    fireEvent.keyDown(input, { key: 'Enter' })
    expect(navigate).toHaveBeenCalledWith('inbox')
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('runs actions and closes on Escape', () => {
    const run = vi.fn()
    renderPalette({ actions: [{ id: 'sync', label: 'Atualizar tudo', run }] })
    act(() => openCommandPalette())
    fireEvent.click(screen.getByText('Atualizar tudo'))
    expect(run).toHaveBeenCalled()
    act(() => openCommandPalette())
    fireEvent.keyDown(screen.getByRole('combobox'), { key: 'Escape' })
    expect(screen.queryByRole('dialog')).toBeNull()
  })
})
