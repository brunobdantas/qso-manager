import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { QslProposals } from '../QslProposals.jsx'

describe('QslProposals', () => {
  it('loads one page at a time and filters by service', async () => {
    const fetch = vi.fn((url) => {
      const q = new URL(url, 'http://x').searchParams
      const offset = Number(q.get('offset'))
      const total = q.get('service') ? 1 : 70
      const size = Math.min(50, total - offset)
      const body = {
        offset,
        proposals_total: total,
        proposals: Array.from({ length: size }, (_, i) => ({
          qso: { call: 'PY' + (offset + i) },
          service: 'LOTW',
        })),
      }
      return Promise.resolve({
        ok: true,
        status: 200,
        text: () => Promise.resolve(JSON.stringify(body)),
      })
    })
    vi.stubGlobal('fetch', fetch)
    render(
      <QueryClientProvider client={new QueryClient()}>
        <QslProposals />
      </QueryClientProvider>,
    )
    expect(await screen.findByText('50 de 70')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'Mostrar mais' }))
    expect(await screen.findByText('70 de 70')).toBeInTheDocument()
    await userEvent.click(screen.getByRole('button', { name: 'LoTW' }))
    expect(await screen.findByText('1 de 1')).toBeInTheDocument()
  })
})
