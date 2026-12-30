import React from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { AlignWrl } from '../AlignWrl.jsx'
import { api } from '../../lib/api.ts'
import { confirmAction } from '../../lib/confirm.ts'

vi.mock('../../lib/api.ts', () => ({ api: vi.fn() }))
vi.mock('../../lib/confirm.ts', () => ({ confirmAction: vi.fn() }))

const item = (call, group, reason) => ({
  item_id: 'id-' + call,
  call,
  date: '2026-11-10',
  time: '12:00:00',
  band: '15M',
  group,
  reason,
  changes: [{ field: 'GRIDSQUARE', from: 'EN84', to: 'EN94', lotw: 'EN94WJ' }],
})
const plan = {
  configured: true,
  seconds_per_qso: 1.1,
  groups: {
    confirmed: [item('K1OK', 'confirmed'), item('K2OK', 'confirmed')],
    fill: Array.from({ length: 301 }, (_, i) => item('F' + i, 'fill')),
    unproven: [item('K3OPEN', 'unproven')],
    review: [item('K4BAD', 'review', 'lotw_disagrees')],
  },
}
const done = {
  kind: 'align',
  status: 'succeeded',
  total: 1,
  processed: 1,
  updated: 1,
  skipped: [],
  errors: [],
  stopped: null,
  completed_at: '2026-12-29T01:00:00Z',
}
let job, sent

beforeEach(() => {
  job = null
  sent = []
  confirmAction.mockResolvedValue(true)
  api.mockImplementation(async (path, options) => {
    if (options) {
      sent.push([path, JSON.parse(options.body)])
      job = done
      return done
    }
    if (path.endsWith('/plan')) return plan
    if (path.endsWith('/job')) return { job }
    return {
      batches: [
        {
          batch: 'b1',
          created_at: '2026-12-29T00:00:00Z',
          total: 3,
          undone: 0,
          calls: ['K9OLD'],
        },
      ],
    }
  })
})

const show = () =>
  render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <AlignWrl onClose={() => {}} />
    </QueryClientProvider>,
  )

describe('AlignWrl', () => {
  it('sends only the chosen QSOs, after a confirmation', async () => {
    show()
    const write = await screen.findByRole('button', { name: /Gravar 0/ })
    expect(write).toBeDisabled()
    fireEvent.click(await screen.findByLabelText(/Gravar K2OK/))
    fireEvent.click(screen.getByRole('button', { name: /Gravar 1 no WRL/ }))
    await waitFor(() =>
      expect(sent).toEqual([
        ['/api/product/align/apply', { confirm: true, item_ids: ['id-K2OK'] }],
      ]),
    )
    expect(
      await screen.findByText(/1 QSO\(s\) gravados e conferidos/),
    ).toBeInTheDocument()
  })

  it('sends nothing when the confirmation is refused', async () => {
    confirmAction.mockResolvedValue(false)
    show()
    fireEvent.click(await screen.findByText('Marcar todos'))
    fireEvent.click(screen.getByRole('button', { name: /Gravar 2 no WRL/ }))
    await waitFor(() => expect(confirmAction).toHaveBeenCalled())
    expect(sent).toEqual([])
  })

  it('shows the doubtful QRZ values without offering to write them', async () => {
    show()
    fireEvent.click(await screen.findByRole('button', { name: /QRZ pode/ }))
    expect(screen.getByText('K4BAD')).toBeInTheDocument()
    expect(screen.getByText(/o LoTW discorda do QRZ/)).toBeInTheDocument()
    expect(screen.queryByRole('checkbox')).toBeNull()
  })

  it('marks the whole group, also the rows that are not drawn', async () => {
    show()
    fireEvent.click(
      await screen.findByRole('button', { name: 'Falta no WRL (301)' }),
    )
    expect(screen.queryByText('F300')).toBeNull()
    fireEvent.click(screen.getByText('Marcar todos'))
    fireEvent.click(screen.getByRole('button', { name: /Gravar 301 no WRL/ }))
    await waitFor(() => expect(sent[0]?.[1].item_ids).toHaveLength(301))
  })

  it('undoes an earlier batch', async () => {
    show()
    fireEvent.click(await screen.findByRole('button', { name: 'Desfazer' }))
    await waitFor(() =>
      expect(sent).toEqual([
        ['/api/product/align/history/b1/undo', { confirm: true }],
      ]),
    )
  })
})
