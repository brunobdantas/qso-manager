import React from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { NewQsoChecks } from '../NewQsoChecks.jsx'
import { suggestedEdit } from '../QsoDrawer.jsx'
import { checksText } from '../../pages/Overview.jsx'

const item = (call, kind, findings) => ({
  logical_id: call,
  call,
  kind,
  findings,
  date: '2026-12-30',
  time: '12:00:00',
  band: '15M',
  mode: 'FT8',
  provider: 'QRZ',
})
const REPORT = {
  days: 30,
  checked: 1533,
  wrong: 1,
  empty: 1,
  lotw: true,
  accepted: [
    {
      batch: 'b1',
      created_at: '2026-12-30T10:00:00Z',
      calls: ['K0PLT'],
      fields: ['STATE'],
    },
  ],
  items: [
    item('W1AW/9WI', 'wrong', [
      {
        field: 'COUNTRY',
        kind: 'wrong',
        value: 'West Malaysia',
        suggestion: 'United States',
        reason: 'O indicativo W1AW/9WI é de United States.',
      },
      {
        field: 'STATE',
        kind: 'empty',
        value: '',
        suggestion: 'WI',
        reason: 'O estado está vazio.',
      },
    ]),
    item('VE2KTF', 'empty', [
      {
        field: 'STATE',
        kind: 'empty',
        value: '',
        suggestion: 'QC',
        reason: 'O estado está vazio.',
      },
    ]),
  ],
}

let fetch
beforeEach(() => {
  fetch = vi.fn((url, options) =>
    Promise.resolve({
      ok: true,
      status: 200,
      statusText: 'OK',
      text: () =>
        Promise.resolve(
          JSON.stringify(
            options?.method === 'POST' ? { restored: 1, accepted: 1 } : REPORT,
          ),
        ),
    }),
  )
  vi.stubGlobal('fetch', fetch)
})

function open(onRefresh = vi.fn()) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <NewQsoChecks onRefresh={onRefresh} />
    </QueryClientProvider>,
  )
  return onRefresh
}
const posts = () => fetch.mock.calls.filter(([, o]) => o?.method === 'POST')

describe('new QSO checks', () => {
  it('shows what does not fit, with the suggestion, and the empty ones apart', async () => {
    open()
    expect(await screen.findByText('West Malaysia')).toBeInTheDocument()
    expect(screen.getByText('United States')).toBeInTheDocument()
    expect(screen.queryByText('VE2KTF')).toBeNull()
    fireEvent.click(screen.getByRole('button', { name: /Falta o estado/ }))
    expect(screen.getByText('VE2KTF')).toBeInTheDocument()
    expect(screen.queryByText('W1AW/9WI')).toBeNull()
    expect(posts()).toEqual([])
  })

  it('accepts one QSO and refreshes the counters', async () => {
    const onRefresh = open()
    fireEvent.click(
      await screen.findByRole('button', { name: 'Está certo: W1AW/9WI' }),
    )
    await waitFor(() => expect(onRefresh).toHaveBeenCalled())
    expect(posts()[0][0]).toContain('/api/product/checks/accept')
    expect(JSON.parse(posts()[0][1].body)).toEqual({
      logical_ids: ['W1AW/9WI'],
    })
  })

  it('passes on only what the edit screen can write', () => {
    const country = REPORT.items[0].findings[0]
    const state = REPORT.items[0].findings[1]
    const grid = { field: 'GRIDSQUARE', value: 'FN31PR', suggestion: '' }
    expect(suggestedEdit([country, state, grid])).toEqual({ STATE: 'WI' })
    expect(suggestedEdit([{ ...state, accepted: true }])).toEqual({})
    expect(suggestedEdit(undefined)).toEqual({})
  })

  it('undoes a decision', async () => {
    open()
    fireEvent.click(await screen.findByText(/Conferidos e certos/))
    fireEvent.click(screen.getByRole('button', { name: 'Desfazer' }))
    await waitFor(() =>
      expect(posts()[0][0]).toContain('/api/product/checks/accepted/b1/undo'),
    )
  })

  it('asks the server for the chosen period', async () => {
    open()
    await screen.findByText('West Malaysia')
    fireEvent.click(screen.getByRole('button', { name: 'Log inteiro' }))
    await waitFor(() =>
      expect(fetch.mock.calls.some(([u]) => u.endsWith('days=0'))).toBe(true),
    )
  })

  it('words the panel notice, and stays silent when nothing is pending', () => {
    expect(checksText(undefined)).toBe('')
    expect(checksText({ days: 30, wrong: 0, empty: 0 })).toBe('')
    expect(checksText({ days: 30, wrong: 1, empty: 2 })).toBe(
      'Últimos 30 dias: 1 QSO tem país, estado, grid, zona ou IOTA que não combina com o indicativo. 2 estão sem o estado.',
    )
  })
})
