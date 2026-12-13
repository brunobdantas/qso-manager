import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen } from '@testing-library/react'
import { StatusBar, sourceDot } from '../StatusBar.tsx'

const STATUS = {
  providers: [
    {
      provider: 'QRZ',
      configured: true,
      read_state: 'READY',
      snapshot: { downloaded_at: new Date().toISOString() },
    },
    {
      provider: 'CLUBLOG',
      configured: true,
      read_state: 'NOT_LOADED',
      snapshot: {},
    },
    { provider: 'WRL', configured: false, snapshot: {} },
    { provider: 'LOTW', configured: true, participates: false, snapshot: {} },
  ],
}

describe('StatusBar', () => {
  it('lists configured sources in scope with their freshness', () => {
    render(
      <StatusBar
        status={STATUS}
        issues={{ total: 0 }}
        navigate={() => {}}
        onSyncAll={() => {}}
      />,
    )
    expect(screen.getByText('QRZ')).toBeInTheDocument()
    expect(screen.getByText('Club Log')).toBeInTheDocument()
    expect(screen.queryByText('WRL')).toBeNull()
    expect(screen.queryByText('LoTW')).toBeNull()
    expect(screen.getByText('agora')).toBeInTheDocument()
    expect(screen.getByText('nunca')).toBeInTheDocument()
  })

  it('shows the running sync, pending work and syncs on demand', () => {
    const navigate = vi.fn()
    const onSyncAll = vi.fn()
    render(
      <StatusBar
        status={STATUS}
        issues={{ total: 7 }}
        syncJob={{ status: 'running', completed: 2, total: 5 }}
        navigate={navigate}
        onSyncAll={onSyncAll}
      />,
    )
    expect(screen.getByRole('status')).toHaveTextContent(
      'Atualizando 2 de 5 fontes',
    )
    fireEvent.click(screen.getByRole('button', { name: '7 na Conciliação' }))
    expect(navigate).toHaveBeenCalledWith('inbox')
    fireEvent.click(
      screen.getByRole('button', { name: 'Atualizar todas as fontes' }),
    )
    expect(onSyncAll).toHaveBeenCalled()
  })

  it('colours each source by its state', () => {
    expect(sourceDot({ configured: false })).toBe('muted')
    expect(sourceDot({ configured: true, read_state: 'NOT_LOADED' })).toBe(
      'warn',
    )
    expect(sourceDot({ configured: true, read_state: 'READY' })).toBe('ok')
  })
})
