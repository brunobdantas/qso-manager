import React from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { EditQso } from '../EditQso.jsx'
import { EditHistory } from '../EditHistory.jsx'
import { api } from '../../lib/api.ts'
import { confirmAction } from '../../lib/confirm.ts'

vi.mock('../../lib/api.ts', () => ({ api: vi.fn() }))
vi.mock('../../lib/confirm.ts', () => ({ confirmAction: vi.fn() }))

const field = (name, value, wrl = value) => ({
  field: name,
  value,
  values: { QRZ: value, WRL: wrl },
  lotw: name === 'GRIDSQUARE' ? 'EN63' : '',
  differs: value !== wrl,
})
const FORM = {
  logical_id: 'a',
  call: 'K1OK',
  date: '2026-11-10',
  time: '12:00:00',
  band: '15M',
  mode: 'FT8',
  country: 'United States',
  reference: 'QRZ',
  fields: [
    field('GRIDSQUARE', 'EN94'),
    field('STATE', 'WI', 'CT'),
    field('NAME', 'Ana'),
  ],
}
const target = (provider, extra) => ({
  provider,
  status: 'ready',
  reason: '',
  external_id: '1',
  changes: [{ field: 'GRIDSQUARE', from: 'EN94', to: 'EN63' }],
  left_out: [],
  risk: null,
  warnings: [],
  selected: true,
  ...extra,
})
const PLAN = {
  changes: { GRIDSQUARE: 'EN63' },
  notes: ['O condado é de outro estado.'],
  token: 'tok',
  targets: [
    target('QRZ', { risk: 'A estrela pode cair.', selected: false }),
    target('WRL', { left_out: [{ field: 'CNTY', reason: 'não guarda' }] }),
    target('LOTW', {
      status: 'unsupported',
      reason: 'Não corrige.',
      changes: [],
      selected: false,
    }),
  ],
}
const BATCH = {
  batch: 'b1',
  created_at: '2026-12-31T00:00:00Z',
  call: 'K1OK',
  date: '2026-11-10',
  time: '12:00:00',
  band: '15M',
  undone: false,
  touches_qrz: true,
  targets: [
    {
      provider: 'QRZ',
      before: { GRIDSQUARE: 'EN94' },
      after: { GRIDSQUARE: 'EN63' },
      undone: false,
    },
  ],
}
const jobOf = (kind, status, state) => ({
  kind,
  batch: 'b1',
  status,
  call: 'K1OK',
  started_at: kind,
  targets: [{ provider: 'WRL', state, message: 'Conferido.', warnings: [] }],
})
let job, sent

beforeEach(() => {
  job = null
  sent = []
  confirmAction.mockReset().mockResolvedValue(true)
  api.mockReset().mockImplementation(async (path, options) => {
    if (options) sent.push([path, JSON.parse(options.body)])
    if (path.includes('/form/')) return FORM
    if (path.endsWith('/preview')) return PLAN
    if (path.endsWith('/history')) return { batches: [BATCH] }
    if (path.endsWith('/job')) return { job }
    const kind = path.endsWith('/undo') ? 'undo' : 'edit'
    job = jobOf(kind, 'succeeded', 'written')
    return jobOf(kind, 'running', 'writing')
  })
})
const wrap = (ui) =>
  render(
    <QueryClientProvider client={new QueryClient()}>{ui}</QueryClientProvider>,
  )

describe('EditQso', () => {
  it('shows the effect on each logbook before writing, and undoes', async () => {
    const onDone = vi.fn()
    wrap(<EditQso logicalId="a" onClose={vi.fn()} onDone={onDone} />)
    const grid = await screen.findByRole('textbox', { name: 'Grid' })
    const next = screen.getByRole('button', { name: 'Ver o que muda' })
    expect(next).toBeDisabled()
    await userEvent.clear(grid)
    await userEvent.type(grid, 'EN63')
    await userEvent.click(next)

    // The star is at risk, so QRZ is there but not ticked.
    const qrz = await screen.findByRole('checkbox', { name: 'Gravar no QRZ' })
    expect(qrz).not.toBeChecked()
    expect(screen.getByText('A estrela pode cair.')).toBeVisible()
    expect(screen.getByText('LoTW: não muda')).toBeVisible()
    expect(sent).toEqual([
      [
        '/api/product/edit/preview',
        { logical_id: 'a', changes: { GRIDSQUARE: 'EN63' } },
      ],
    ])

    await userEvent.click(screen.getByRole('button', { name: 'Gravar no WRL' }))
    expect(sent[1]).toEqual([
      '/api/product/edit/apply',
      {
        logical_id: 'a',
        changes: { GRIDSQUARE: 'EN63' },
        targets: ['WRL'],
        token: 'tok',
        confirm: true,
      },
    ])
    await waitFor(() => expect(onDone).toHaveBeenCalled(), { timeout: 3000 })
    expect(screen.getByText('Conferido.')).toBeVisible()
    await userEvent.click(screen.getByRole('button', { name: 'Desfazer' }))
    await waitFor(() =>
      expect(sent.at(-1)).toEqual([
        '/api/product/edit/history/b1/undo',
        { confirm: true },
      ]),
    )
  })

  it('can take a right value to the logbooks that differ', async () => {
    wrap(<EditQso logicalId="a" onClose={vi.fn()} />)
    await userEvent.click(
      await screen.findByRole('checkbox', {
        name: 'Levar este valor aos outros',
      }),
    )
    await userEvent.click(
      screen.getByRole('button', { name: 'Ver o que muda' }),
    )
    expect(sent[0][1].changes).toEqual({ STATE: 'WI' })
  })

  it('fills in suggestions but writes nothing by itself', async () => {
    wrap(<EditQso logicalId="a" initial={{ STATE: 'MN' }} onClose={vi.fn()} />)
    expect(await screen.findByRole('textbox', { name: 'Estado' })).toHaveValue(
      'MN',
    )
    expect(sent).toEqual([])
  })
})

describe('EditHistory', () => {
  it('warns about the star before undoing on QRZ', async () => {
    confirmAction.mockResolvedValue(false)
    wrap(<EditHistory />)
    await userEvent.click(await screen.findByText(/Correções feitas pelo app/))
    expect(screen.getByText('QRZ: Grid EN94 → EN63')).toBeVisible()
    await userEvent.click(screen.getByRole('button', { name: 'Desfazer' }))
    expect(confirmAction.mock.calls[0][0].message).toContain('estrela')
    expect(sent).toEqual([])
  })

  it('shows only the corrections of the open QSO', async () => {
    wrap(<EditHistory qso={{ ...FORM, call: 'K2NO' }} />)
    await waitFor(() => expect(api).toHaveBeenCalled())
    expect(screen.queryByText(/Correções/)).toBeNull()
  })
})
