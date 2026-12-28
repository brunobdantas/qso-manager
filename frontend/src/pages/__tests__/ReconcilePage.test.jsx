import React from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { comparisonRows, displayValue } from '../../lib/compare.js'
import { ReconcilePage, queueQuery } from '../ReconcilePage.jsx'

const ISSUES = {
  total: 3,
  counts: { missing: 1, differences: 1, duplicates: 1, informational: 0 },
  items: [
    {
      logical_id: 'a',
      type: 'MISSING',
      types: ['MISSING'],
      call: 'ZL2ABC',
      band: '20M',
      mode: 'FT8',
      date: '2026-12-12',
      time: '21:04:15',
      message: 'Ausente em CLUBLOG',
      sources: ['QRZ', 'LOTW'],
      missing_in: ['CLUBLOG'],
      difference_fields: [],
    },
    {
      logical_id: 'b',
      type: 'DIFFERENCE',
      types: ['DIFFERENCE'],
      call: 'EA8XYZ',
      band: '17M',
      mode: 'FT8',
      date: '2026-12-12',
      time: '20:51:30',
      message: 'Campos divergentes: GRIDSQUARE',
      sources: ['QRZ', 'LOTW'],
      missing_in: [],
      difference_fields: ['GRIDSQUARE'],
    },
    {
      logical_id: 'c',
      type: 'DUPLICATE',
      types: ['DUPLICATE'],
      call: 'K1ABC',
      band: '40M',
      mode: 'CW',
      date: '2026-12-11',
      time: '23:40:02',
      message: 'Duplicidade provável',
      sources: ['WRL'],
      missing_in: [],
      difference_fields: [],
    },
  ],
}

const DETAIL = {
  call: 'ZL2ABC',
  difference_fields: [],
  source_records: {
    LOTW: { record: { CALL: 'ZL2ABC', BAND: '20M', GRIDSQUARE: 'RE78' } },
    QRZ: { record: { CALL: 'ZL2ABC', BAND: '20M', GRIDSQUARE: 'RE78' } },
  },
}

// Answers like the server: the queue is filtered there, not in the page.
function stubFetch(items = ISSUES.items) {
  const fetch = vi.fn((url) => {
    const { pathname, searchParams } = new URL(url, 'http://x')
    let body = DETAIL
    if (pathname === '/api/product/issues') {
      const kind = searchParams.get('kind')
      const offset = Number(searchParams.get('offset'))
      const found = items.filter((x) => !kind || x.types.includes(kind))
      body = {
        ...ISSUES,
        items: found.slice(offset, offset + 100),
        offset,
        filtered_total: found.length,
      }
    }
    return Promise.resolve({
      ok: true,
      status: 200,
      statusText: 'OK',
      text: () => Promise.resolve(JSON.stringify(body)),
    })
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

function renderPage(props = {}) {
  return render(
    <QueryClientProvider
      client={
        new QueryClient({ defaultOptions: { queries: { retry: false } } })
      }
    >
      <ReconcilePage
        tab="queue"
        issues={ISSUES}
        onRefresh={() => {}}
        navigate={() => {}}
        {...props}
      />
    </QueryClientProvider>,
  )
}

describe('queueQuery', () => {
  it('asks the server to filter by kind and callsign', () => {
    const q = new URLSearchParams(queueQuery('MISSING', 'ea8', 100))
    expect(q.get('kind')).toBe('MISSING')
    expect(q.get('q')).toBe('ea8')
    expect(q.get('offset')).toBe('100')
    expect(new URLSearchParams(queueQuery('ALL', '', 0)).has('kind')).toBe(
      false,
    )
  })
})

describe('comparisonRows', () => {
  it('puts QRZ first, adds missing providers and flags differences', () => {
    const detail = {
      difference_fields: ['GRIDSQUARE'],
      source_records: {
        LOTW: { record: { CALL: 'EA8XYZ', GRIDSQUARE: 'IL28' } },
        QRZ: { record: { CALL: 'EA8XYZ', GRIDSQUARE: 'IL18' } },
      },
    }
    const { providers, rows } = comparisonRows(detail, {
      missing_in: ['CLUBLOG'],
    })
    expect(providers).toEqual(['QRZ', 'LOTW', 'CLUBLOG'])
    const grid = rows.find((r) => r.key === 'GRIDSQUARE')
    expect(grid.values).toEqual(['IL18', 'IL28', null])
    expect(grid.differs).toBe(true)
    expect(rows.find((r) => r.key === 'CALL').differs).toBe(false)
    expect(rows.some((r) => r.key === 'FREQ')).toBe(false)
  })

  it('does not highlight values the reconciler accepts as equal', () => {
    const { rows } = comparisonRows(
      {
        difference_fields: [],
        source_records: {
          QRZ: { record: { TIME_ON: '185500', BAND: '15m' } },
          WRL: { record: { TIME_ON: '185513', BAND: '15M' } },
        },
      },
      {},
    )
    expect(rows.map((r) => r.differs)).toEqual([false, false])
  })
})

describe('ReconcilePage', () => {
  beforeEach(() => {
    window.location.hash = '#/inbox/qsos'
  })

  it('lists the queue and compares the selected QSO side by side', async () => {
    stubFetch()
    renderPage()
    const list = await screen.findByRole('list', {
      name: 'Fila de conciliação',
    })
    expect(within(list).getAllByRole('button')).toHaveLength(3)
    const region = await screen.findByRole('region', { name: 'Comparação' })
    expect(within(region).getByText('Club Log')).toBeInTheDocument()
    expect(within(region).getAllByText('ausente').length).toBeGreaterThan(0)
  })

  it('filters by kind and moves the selection with the keyboard', async () => {
    stubFetch()
    renderPage()
    await screen.findByText('ZL2ABC', { selector: 'li b' })
    fireEvent.click(screen.getByRole('tab', { name: /Duplicados/ }))
    await screen.findByRole('region', { name: 'Detalhe de K1ABC' })
    const list = screen.getByRole('list', { name: 'Fila de conciliação' })
    expect(within(list).getAllByRole('button')).toHaveLength(1)
    fireEvent.click(screen.getByRole('tab', { name: /Todos/ }))
    await screen.findByRole('region', { name: 'Detalhe de ZL2ABC' })
    fireEvent.keyDown(window, { key: 'j' })
    expect(
      screen.getByRole('region', { name: 'Detalhe de EA8XYZ' }),
    ).toBeInTheDocument()
  })

  it('loads the queue one page at a time', async () => {
    const many = Array.from({ length: 130 }, (_, i) => ({
      ...ISSUES.items[0],
      logical_id: 'm' + i,
    }))
    stubFetch(many)
    renderPage()
    expect(await screen.findByText('100 de 130')).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Mostrar mais' }))
    expect(await screen.findByText('130 de 130')).toBeInTheDocument()
  })

  it('sends the user to the Integridade tab to resolve with a preview', async () => {
    stubFetch()
    const navigate = vi.fn()
    renderPage({ navigate })
    fireEvent.click(
      await screen.findByRole('button', { name: 'Resolver com prévia' }),
    )
    expect(navigate).toHaveBeenCalledWith('integrity')
  })

  it('shows an empty state when there is nothing to reconcile', async () => {
    stubFetch([])
    renderPage({ issues: { total: 0, counts: {}, items: [] } })
    expect(await screen.findByText('Fila limpa')).toBeInTheDocument()
  })
})

describe('displayValue', () => {
  it('formats compact ADIF dates and times', () => {
    expect(displayValue('QSO_DATE', '20261212')).toBe('2026-12-12')
    expect(displayValue('TIME_ON', '205130')).toBe('20:51:30')
    expect(displayValue('TIME_ON', '2051')).toBe('20:51')
    expect(displayValue('GRIDSQUARE', '')).toBe('—')
  })
})
