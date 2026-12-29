import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { render as mount, screen, within } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import userEvent from '@testing-library/user-event'
import {
  Overview,
  headline,
  issueBreakdown,
  sourceState,
} from '../Overview.jsx'

vi.mock('../../lib/api.ts', async (original) => ({
  ...(await original()),
  api: vi.fn(async () => ({
    eqsl_qrz: { ready: true, safe_updates: 0 },
    master: { ready: true, up_to_date: true, last_export: null },
  })),
}))

const render = (ui) =>
  mount(
    <QueryClientProvider client={new QueryClient()}>{ui}</QueryClientProvider>,
  )

const boot = {
  dashboard: { summary: { reference_qsos: 12480, multi_source: 11002 } },
  issues: {
    total: 3,
    groups: [
      {
        cause: 'presence',
        total: 2,
        providers: ['CLUBLOG'],
        calls: ['ZL2ABC'],
      },
      {
        cause: 'location:WRL',
        total: 1,
        providers: ['WRL'],
        calls: ['EA8XYZ'],
      },
    ],
    counts: { missing: 2, differences: 1, duplicates: 0, qsl: 8912 },
    items: [
      {
        type: 'MISSING',
        logical_id: 'a',
        call: 'ZL2ABC',
        band: '20M',
        mode: 'FT8',
        message: 'Ausente em CLUBLOG',
      },
      {
        type: 'DIFFERENCE',
        logical_id: 'b',
        call: 'EA8XYZ',
        band: '17M',
        mode: 'FT8',
        message: 'Campos divergentes: GRIDSQUARE',
      },
    ],
  },
  status: {
    providers: [
      {
        provider: 'QRZ',
        label: 'QRZ Logbook',
        configured: true,
        read_state: 'READY',
        snapshot: { records: 12480 },
      },
      {
        provider: 'CLUBLOG',
        label: 'Club Log',
        configured: true,
        read_state: 'NOT_LOADED',
      },
      { provider: 'HRD', label: 'Ham Radio Deluxe', participates: false },
    ],
  },
  workspace: {
    source_counts: { QRZ: { comparable_records: 12480 } },
  },
}

describe('Painel helpers', () => {
  it('writes a plain headline for each case count', () => {
    expect(headline(0)).toBe('Seu log está em dia')
    expect(headline(1)).toBe('Seu log tem 1 caso para revisar')
    expect(headline(1234)).toBe('Seu log tem 1.234 casos para revisar')
  })

  it('lists only the issue kinds that are present', () => {
    expect(issueBreakdown({ missing: 2, differences: 1, duplicates: 0 })).toBe(
      '2 faltantes · 1 divergência',
    )
    expect(issueBreakdown({})).toBe('')
  })

  it('classifies source readiness', () => {
    expect(sourceState({ participates: false })[1]).toBe('Fora do escopo')
    expect(sourceState({ configured: false })[1]).toBe('Não configurada')
    expect(sourceState({ configured: true, read_state: 'NOT_LOADED' })[0]).toBe(
      'warn',
    )
    expect(sourceState({ configured: true, read_state: 'READY' })[0]).toBe('ok')
  })
})

describe('Painel', () => {
  it('summarizes the log and opens the review queue from a case', async () => {
    const navigate = vi.fn()
    render(<Overview boot={boot} navigate={navigate} syncAll={vi.fn()} />)
    expect(
      screen.getByRole('heading', { name: 'Seu log tem 3 casos para revisar' }),
    ).toBeVisible()
    expect(
      screen.getByRole('heading', { name: 'Rotina de hoje' }),
    ).toBeVisible()
    expect(screen.getByText(/1 de 2 fontes prontas/)).toBeVisible()
    const kpis = screen.getByRole('region', { name: 'Resumo' })
    expect(within(kpis).getByText('12.480')).toBeVisible()
    expect(within(kpis).getByText('8.912')).toBeVisible()
    await userEvent.click(screen.getByRole('button', { name: /ZL2ABC/ }))
    expect(window.location.hash).toBe('#/inbox/presence')
    expect(screen.getByText('Grid ou estado diferente só no WRL')).toBeVisible()
  })

  it('shows source states and an empty queue when everything is in order', () => {
    render(
      <Overview
        boot={{
          ...boot,
          issues: { total: 0, counts: {}, items: [], groups: [] },
        }}
        navigate={vi.fn()}
        syncAll={vi.fn()}
      />,
    )
    expect(screen.getByText('Nenhum caso pendente')).toBeVisible()
    expect(screen.getByText('Aguardando leitura')).toBeVisible()
    expect(screen.getByText('Fora do escopo')).toBeVisible()
    expect(screen.getByText('12.480 QSOs comparáveis')).toBeVisible()
  })

  it('does not say the log is fine before the first analysis ends', () => {
    render(
      <Overview
        indexing
        boot={{ ...boot, issues: { total: 0, counts: {}, items: [] } }}
        navigate={vi.fn()}
        syncAll={vi.fn()}
      />,
    )
    expect(screen.getByText('Conferindo o seu log…')).toBeVisible()
    expect(screen.queryByText('Nenhum caso pendente')).toBeNull()
    expect(screen.queryByText('nada pendente')).toBeNull()
  })

  it('guides a fresh install to configure sources', async () => {
    const navigate = vi.fn()
    render(
      <Overview
        boot={{ ...boot, status: { providers: [] } }}
        navigate={navigate}
        syncAll={vi.fn()}
      />,
    )
    expect(
      screen.getByRole('heading', { name: 'Conecte suas fontes para começar' }),
    ).toBeVisible()
    await userEvent.click(
      screen.getByRole('button', { name: /Configurar fontes/ }),
    )
    expect(navigate).toHaveBeenCalledWith('sources')
  })

  it('starts a sync from the routine', async () => {
    const syncAll = vi.fn()
    render(<Overview boot={boot} navigate={vi.fn()} syncAll={syncAll} />)
    await userEvent.click(screen.getByRole('button', { name: 'Atualizar' }))
    expect(syncAll).toHaveBeenCalledOnce()
  })
})
