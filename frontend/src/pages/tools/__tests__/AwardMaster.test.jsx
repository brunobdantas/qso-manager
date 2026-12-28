import React from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { downloadBlob } from '../../../lib/api.ts'
import { AwardMaster } from '../AwardMaster.jsx'

vi.mock('../../../lib/api.ts', async (original) => ({
  ...(await original()),
  downloadBlob: vi.fn(),
}))

const status = {
  providers: ['QRZ', 'LOTW'].map((provider) => ({
    provider,
    snapshot: { records: 10, metadata: {} },
  })),
}
const report = (safe) => ({
  safe_to_export: safe,
  merge: { master_records: 28433, lotw_only_unconfirmed_excluded: 2 },
  coverage: { master: {}, warnings: [], blocking_regressions: [] },
  conflicts: { total: 7, critical: 0 },
  last_export: { records: 28416 },
})
const page = (rows) => ({
  total: 2,
  filtered_total: rows.length,
  offset: 0,
  bands: ['12M', '15M'],
  modes: ['FT8'],
  items: rows,
})
const rows = [
  {
    call: '8Q0JIA',
    date: '2026-04-30',
    time: '21:36:00',
    band: '15M',
    mode: 'FT8',
    reason_code: 'lotw_only',
  },
  {
    call: 'K2K',
    date: '2026-07-05',
    time: '19:04:00',
    band: '12M',
    mode: 'FT8',
    reason_code: 'repeated',
    repeats_time: '19:10',
  },
]

let safe
beforeEach(() => {
  vi.clearAllMocks()
  window.location.hash = ''
  safe = true
  global.fetch = vi.fn(async (url) => {
    if (url.includes('/items')) {
      const q = new URL(url, 'http://x').searchParams.get('q')
      return Response.json(page(rows.filter((r) => r.call.includes(q))))
    }
    if (url.endsWith('/preview')) return Response.json(report(safe))
    return new Response('data', {
      headers: {
        'content-disposition': `attachment; filename="${url.endsWith('/audit') ? 'audit.csv' : 'master.adi'}"`,
      },
    })
  })
})
const show = () =>
  render(
    <QueryClientProvider client={new QueryClient()}>
      <AwardMaster status={status} />
    </QueryClientProvider>,
  )

describe('AwardMaster', () => {
  it('downloads the Master and the audit with one button', async () => {
    show()
    await userEvent.click(
      screen.getByRole('button', { name: 'Baixar Master e auditoria' }),
    )
    await waitFor(() => expect(downloadBlob).toHaveBeenCalledTimes(2))
    expect(downloadBlob.mock.calls.map(([name]) => name)).toEqual([
      'master.adi',
      'audit.csv',
    ])
    expect(await screen.findByText(/\+17 desde o último/)).toBeVisible()
  })

  it('downloads nothing when the Master is blocked', async () => {
    safe = false
    show()
    await userEvent.click(
      screen.getByRole('button', { name: 'Baixar Master e auditoria' }),
    )
    expect(await screen.findByText(/exige revisão/)).toBeVisible()
    expect(downloadBlob).not.toHaveBeenCalled()
  })

  it('lists what was left out, with the reason, and searches it', async () => {
    window.location.hash = '#/tools/award/excluded'
    show()
    expect(
      await screen.findByText('Só existe no LoTW e não está confirmado'),
    ).toBeVisible()
    expect(
      screen.getByText('Repete o QSO das 19:10 que já está no QRZ'),
    ).toBeVisible()
    await userEvent.type(
      screen.getByRole('searchbox', { name: 'Buscar indicativo' }),
      'K2K',
    )
    await waitFor(() => expect(screen.queryByText('8Q0JIA')).toBeNull())
    expect(screen.getByText('K2K')).toBeVisible()
  })
})
