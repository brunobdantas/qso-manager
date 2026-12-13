import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { fireEvent, render, screen, within } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import {
  ReconcilePage,
  comparisonRows,
  displayValue,
  filterQueue,
} from '../ReconcilePage.jsx'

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

function stubFetch(body = DETAIL) {
  vi.stubGlobal(
    'fetch',
    vi.fn(() =>
      Promise.resolve({
        ok: true,
        status: 200,
        statusText: 'OK',
        text: () => Promise.resolve(JSON.stringify(body)),
      }),
    ),
  )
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

describe('filterQueue', () => {
  it('filters by kind and callsign', () => {
    expect(filterQueue(ISSUES.items, 'ALL', '')).toHaveLength(3)
    expect(filterQueue(ISSUES.items, 'MISSING', '')).toHaveLength(1)
    expect(filterQueue(ISSUES.items, 'ALL', 'ea8')[0].call).toBe('EA8XYZ')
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
})

describe('ReconcilePage', () => {
  it('lists the queue and compares the selected QSO side by side', async () => {
    stubFetch()
    renderPage()
    const list = screen.getByRole('list', { name: 'Fila de conciliação' })
    expect(within(list).getAllByRole('button')).toHaveLength(3)
    const region = await screen.findByRole('region', { name: 'Comparação' })
    expect(within(region).getByText('Club Log')).toBeInTheDocument()
    expect(within(region).getAllByText('ausente').length).toBeGreaterThan(0)
  })

  it('filters by kind and moves the selection with the keyboard', async () => {
    stubFetch()
    renderPage()
    fireEvent.click(screen.getByRole('tab', { name: /Duplicados/ }))
    const list = screen.getByRole('list', { name: 'Fila de conciliação' })
    expect(within(list).getAllByRole('button')).toHaveLength(1)
    fireEvent.click(screen.getByRole('tab', { name: /Todos/ }))
    fireEvent.keyDown(window, { key: 'j' })
    expect(
      screen.getByRole('region', { name: 'Detalhe de EA8XYZ' }),
    ).toBeInTheDocument()
  })

  it('sends the user to the Integridade tab to resolve with a preview', () => {
    stubFetch()
    const navigate = vi.fn()
    renderPage({ navigate })
    fireEvent.click(screen.getByRole('button', { name: 'Resolver com prévia' }))
    expect(navigate).toHaveBeenCalledWith('integrity')
  })

  it('shows an empty state when there is nothing to reconcile', () => {
    stubFetch()
    renderPage({ issues: { total: 0, counts: {}, items: [] } })
    expect(screen.getByText('Fila limpa')).toBeInTheDocument()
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
