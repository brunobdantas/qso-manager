import React from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor, within } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { api } from '../../lib/api.ts'
import { ReviewGroups } from '../ReviewGroups.jsx'
import { QsoDrawer, fixesOf } from '../QsoDrawer.jsx'

vi.mock('../../lib/api.ts', async (original) => ({
  ...(await original()),
  api: vi.fn(),
}))

const item = (id, call) => ({
  logical_id: id,
  call,
  date: '2026-12-27',
  time: '20:32:00',
  band: '15M',
  mode: 'FT8',
  message: 'Campos divergentes: STATE',
  sources: ['QRZ', 'WRL'],
  missing_in: [],
  difference_fields: ['STATE'],
  types: ['DIFFERENCE'],
  cause: 'location:WRL',
  changes: [{ field: 'STATE', qrz: 'WI', others: { WRL: 'CT' } }],
})
const ITEMS = [item('a', 'W1AW/9WI'), item('b', 'N3VA')]
const ISSUES = {
  total: 1291,
  counts: {},
  groups: [
    { cause: 'presence', total: 7, providers: ['WRL'], calls: ['CE3DK'] },
    {
      cause: 'location:WRL',
      total: 1284,
      providers: ['WRL'],
      calls: ['W1AW/9WI'],
    },
  ],
}
const record = (state) => ({
  record: { CALL: 'W1AW/9WI', STATE: state, BAND: '15M' },
})
const qso = (id) => ({
  ...ITEMS.find((x) => x.logical_id === id),
  source_records: { QRZ: record('WI'), WRL: record('CT') },
  confirmations: [
    { service: 'LoTW', confirmed: true, date: '20261228' },
    { service: 'eQSL', confirmed: false },
  ],
  review: { ...ITEMS.find((x) => x.logical_id === id), kept: false },
  master: {
    included: true,
    adjustments: [
      { field: 'STATE', resolution: 'WI', reason: 'O LoTW confirma.' },
    ],
  },
})
const CAPS = {
  WRL: { update: true, update_fields: ['STATE'] },
  EQSL: { update: false, update_fields: [] },
}

const FORM = {
  ...ITEMS[0],
  fields: [
    {
      field: 'STATE',
      value: 'WI',
      values: { QRZ: 'WI', WRL: 'CT' },
      lotw: 'WI',
      differs: true,
    },
  ],
}
const PLAN = {
  changes: { STATE: 'WI' },
  notes: [],
  token: 't',
  targets: [
    {
      provider: 'WRL',
      status: 'ready',
      reason: '',
      changes: [{ field: 'STATE', from: 'CT', to: 'WI' }],
      left_out: [],
      risk: null,
      warnings: [],
      selected: true,
    },
  ],
}

let batches
beforeEach(() => {
  batches = []
  api.mockReset()
  api.mockImplementation(async (path) => {
    if (path === '/api/product/issues/kept') return { batches }
    if (path === '/api/product/issues/keep') return { kept: 1284 }
    if (path.endsWith('/undo')) return { restored: 1284 }
    if (path.startsWith('/api/product/issues?'))
      return { items: ITEMS, offset: 0, filtered_total: 2 }
    if (path === '/api/product/edit/history') return { batches: [] }
    if (path === '/api/product/edit/job') return { job: null }
    if (path.startsWith('/api/product/edit/form/')) return FORM
    if (path === '/api/product/edit/preview') return PLAN
    if (path.startsWith('/api/product/log/')) return qso(path.split('/').at(-1))
    if (path === '/api/qso-manager/options')
      return { capability_matrix: CAPS, write_targets: ['WRL'] }
    throw new Error('unexpected ' + path)
  })
})
const wrap = (ui) =>
  render(
    <QueryClientProvider client={new QueryClient()}>{ui}</QueryClientProvider>,
  )
const sent = (path) =>
  api.mock.calls
    .filter(([p]) => p === path)
    .map(([, options]) => JSON.parse(options.body))

describe('ReviewGroups', () => {
  it('keeps a whole group with the count the user saw', async () => {
    const onRefresh = vi.fn()
    wrap(
      <ReviewGroups
        issues={ISSUES}
        initial="location:WRL"
        onRefresh={onRefresh}
      />,
    )
    const detail = screen.getByRole('region', { name: /só no WRL/ })
    expect(await within(detail).findAllByText('CT')).toHaveLength(2)
    await userEvent.click(
      screen.getByRole('button', { name: 'Manter o QRZ e tirar da fila' }),
    )
    await waitFor(() => expect(onRefresh).toHaveBeenCalled())
    expect(sent('/api/product/issues/keep')).toEqual([
      { cause: 'location:WRL', expected: 1284 },
    ])
  })

  it('undoes a decision', async () => {
    batches = [
      {
        batch: 'b1',
        cause: 'rst',
        total: 302,
        calls: ['K1ABC'],
        created_at: new Date().toISOString(),
      },
    ]
    wrap(<ReviewGroups issues={ISSUES} onRefresh={vi.fn()} />)
    await userEvent.click(await screen.findByText(/Fora da fila por decisão/))
    await userEvent.click(screen.getByRole('button', { name: 'Desfazer' }))
    await waitFor(() =>
      expect(sent('/api/product/issues/kept/b1/undo')).toHaveLength(1),
    )
  })

  it('opens a QSO and moves to the next one', async () => {
    wrap(<ReviewGroups issues={ISSUES} initial="location:WRL" />)
    await userEvent.click(
      await screen.findByRole('button', { name: 'W1AW/9WI' }),
    )
    const drawer = screen.getByRole('dialog', { name: 'Detalhe do QSO' })
    expect(
      await within(drawer).findByRole('heading', { name: 'W1AW/9WI' }),
    ).toBeVisible()
    expect(
      within(drawer).getByRole('button', { name: 'QSO anterior' }),
    ).toBeDisabled()
    await userEvent.click(
      within(drawer).getByRole('button', { name: 'Próximo QSO' }),
    )
    expect(
      await within(drawer).findByRole('heading', { name: 'N3VA' }),
    ).toBeVisible()
  })
})

describe('QsoDrawer', () => {
  it('shows confirmations, only the differing fields and the Master', async () => {
    wrap(<QsoDrawer logicalId="a" onClose={vi.fn()} />)
    expect(
      await screen.findByText('LoTW: confirmado em 28/12/2026'),
    ).toBeVisible()
    expect(screen.getByText('eQSL: ainda não')).toBeVisible()
    const table = screen.getByRole('region', { name: 'Comparação' })
    expect(within(table).getByText('Estado')).toBeVisible()
    expect(within(table).queryByText('Banda')).toBeNull()
    await userEvent.click(screen.getByRole('button', { name: 'Mostrar todos' }))
    expect(within(table).getByText('Banda')).toBeVisible()
    expect(screen.getByText('O LoTW confirma.')).toBeVisible()
  })

  it('opens the fix filled in, without sending anything', async () => {
    const onClose = vi.fn()
    wrap(<QsoDrawer logicalId="a" onClose={onClose} />)
    await userEvent.click(
      await screen.findByRole('button', {
        name: 'Corrigir no WRL: Estado WI…',
      }),
    )
    const dialog = screen.getByRole('dialog', { name: 'Corrigir o QSO' })
    expect(
      await within(dialog).findByRole('checkbox', { name: 'Gravar no WRL' }),
    ).toBeChecked()
    expect(sent('/api/product/edit/preview')).toEqual([
      { logical_id: 'a', changes: { STATE: 'WI' } },
    ])
    expect(sent('/api/product/edit/apply')).toEqual([])
    // Esc closes only the dialog on top.
    await userEvent.keyboard('{Escape}')
    expect(screen.queryByRole('dialog', { name: 'Corrigir o QSO' })).toBeNull()
    expect(onClose).not.toHaveBeenCalled()
    await userEvent.keyboard('{Escape}')
    expect(onClose).toHaveBeenCalledOnce()
  })

  it('still opens the add and delete actions', async () => {
    wrap(<QsoDrawer logicalId="a" onClose={vi.fn()} />)
    await screen.findByText('eQSL: ainda não')
    await userEvent.click(
      screen.getByRole('button', { name: 'Adicionar ou excluir' }),
    )
    expect(screen.getByRole('dialog', { name: 'Gerenciar QSOs' })).toBeVisible()
  })

  it('offers a fix only where the logbook accepts it', () => {
    const review = {
      changes: [
        { field: 'STATE', qrz: 'WI', others: { WRL: 'CT', EQSL: 'CT' } },
        { field: 'GRIDSQUARE', qrz: 'EN53', others: { WRL: 'FN31' } },
        { field: 'STATE', qrz: '', others: { WRL: 'CT' } },
      ],
    }
    expect(fixesOf(review, CAPS)).toEqual([
      { target: 'WRL', field: 'STATE', value: 'WI' },
    ])
    expect(fixesOf(null, CAPS)).toEqual([])
  })
})
