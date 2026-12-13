import React from 'react'
import { afterEach, describe, expect, it, vi } from 'vitest'
import { act, fireEvent, render, screen } from '@testing-library/react'
import { ToastHost } from '../ToastHost.tsx'
import { relativeTime, toast, toneOf } from '../../lib/toast.ts'

afterEach(() => vi.useRealTimers())

describe('toast helpers', () => {
  it('treats messages starting with Erro as errors', () => {
    expect(toneOf('Erro: falhou')).toBe('error')
    expect(toneOf('Iniciando downloads paralelos…')).toBe('info')
  })

  it('formats relative times in Portuguese', () => {
    const now = Date.parse('2026-12-13T12:00:00Z')
    expect(relativeTime(null, now)).toBe('nunca')
    expect(relativeTime('2026-12-13T11:59:40Z', now)).toBe('agora')
    expect(relativeTime('2026-12-13T11:48:00Z', now)).toBe('há 12 min')
    expect(relativeTime('2026-12-13T09:00:00Z', now)).toBe('há 3 h')
    expect(relativeTime('2026-12-12T12:00:00Z', now)).toBe('há 1 dia')
    expect(relativeTime('2026-12-10T12:00:00Z', now)).toBe('há 3 dias')
  })
})

describe('ToastHost', () => {
  it('shows toasts, announces errors as alerts and dismisses them', () => {
    vi.useFakeTimers()
    render(<ToastHost />)
    act(() => {
      toast('Iniciando downloads paralelos…')
      toast('Erro: sem conexão')
    })
    expect(screen.getByRole('status')).toHaveTextContent('Iniciando downloads')
    expect(screen.getByRole('alert')).toHaveTextContent('sem conexão')

    act(() => vi.advanceTimersByTime(5100))
    expect(screen.queryByText(/Iniciando downloads/)).toBeNull()
    expect(screen.getByRole('alert')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: 'Fechar notificação' }))
    expect(screen.queryByRole('alert')).toBeNull()
  })

  it('does not stack the same message twice', () => {
    render(<ToastHost />)
    act(() => {
      toast('Atualizado')
      toast('Atualizado')
    })
    expect(screen.getAllByText('Atualizado')).toHaveLength(1)
  })
})
