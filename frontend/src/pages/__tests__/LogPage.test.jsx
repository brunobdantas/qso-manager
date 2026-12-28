import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { LogPage, logQuery } from '../LogPage.jsx'

function rows(n, offset = 0) {
  return Array.from({ length: n }, (_, i) => ({
    logical_id: 'id-' + (i + offset),
    call: 'PY' + (i + offset),
    date: '2026-12-12',
    time: '21:04:15',
    band: '20M',
    mode: 'FT8',
    country: 'Brasil',
    grid: 'GG66',
    providers: ['QRZ', 'LOTW'],
    missing_in: i === 0 ? ['CLUBLOG'] : [],
    difference_count: i === 1 ? 2 : 0,
    duplicate: false,
    confirmed: i === 2,
  }))
}

function stub(pages) {
  const fetch = vi.fn((url) => {
    const params = new URL(url, 'http://x').searchParams
    const page = Number(params.get('page') || 1)
    const body = pages[page - 1] || { items: [], total: 0, page, pages: 1 }
    return Promise.resolve({
      ok: true,
      status: 200,
      text: () => Promise.resolve(JSON.stringify(body)),
    })
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

function renderLog() {
  const client = new QueryClient({
    defaultOptions: { queries: { retry: false } },
  })
  return render(
    <QueryClientProvider client={client}>
      <LogPage workspace={{ bands: ['20M'], modes: ['FT8'] }} />
    </QueryClientProvider>,
  )
}

// jsdom has no layout engine, so the real virtualizer measures a 0px
// viewport and renders nothing. Render every row here instead; the browser
// smoke test covers real virtualization and infinite scrolling.
vi.mock('@tanstack/react-virtual', () => ({
  useVirtualizer: ({ count, estimateSize }) => {
    const size = estimateSize()
    const items = Array.from({ length: count }, (_, index) => ({
      index,
      start: index * size,
      end: (index + 1) * size,
    }))
    return { getVirtualItems: () => items, getTotalSize: () => count * size }
  },
}))

describe('logQuery', () => {
  it('combines filters, the saved view and paging', () => {
    const q = new URLSearchParams(
      logQuery({ q: 'PY2', band: '', mode: 'FT8' }, 'no-qsl', 3),
    )
    expect(q.get('q')).toBe('PY2')
    expect(q.get('mode')).toBe('FT8')
    expect(q.get('confirmed')).toBe('false')
    expect(q.get('page')).toBe('3')
    expect(q.has('band')).toBe(false)
  })
})

describe('LogPage', () => {
  it('lists QSOs in a table with sources and status', async () => {
    stub([{ items: rows(3), total: 3, page: 1, pages: 1 }])
    renderLog()
    expect(await screen.findByRole('button', { name: 'PY0' })).toBeVisible()
    expect(
      screen.getByText('3 QSO(s) consolidados nesta visão. Horários em UTC.'),
    ).toBeVisible()
    expect(screen.getByText('−CL')).toBeVisible()
    expect(screen.getByText('2 dif.')).toBeVisible()
    expect(screen.getByText('QSL')).toBeVisible()
  })

  it('switches saved views by asking the server with the view filter', async () => {
    const fetch = stub([{ items: rows(1), total: 1, page: 1, pages: 1 }])
    renderLog()
    await screen.findByRole('button', { name: 'PY0' })
    await userEvent.click(screen.getByRole('tab', { name: 'Duplicados' }))
    await waitFor(() =>
      expect(
        fetch.mock.calls.some(([url]) => url.includes('duplicate=true')),
      ).toBe(true),
    )
    expect(screen.getByRole('tab', { name: 'Duplicados' })).toHaveAttribute(
      'aria-selected',
      'true',
    )
  })

  it('enables export and remote actions only after selecting QSOs', async () => {
    stub([{ items: rows(2), total: 2, page: 1, pages: 1 }])
    renderLog()
    await screen.findByRole('button', { name: 'PY0' })
    const exportButton = screen.getByRole('button', { name: /Exportar ADIF/ })
    expect(exportButton).toBeDisabled()
    await userEvent.click(
      screen.getByRole('checkbox', { name: 'Selecionar PY1' }),
    )
    expect(exportButton).toBeEnabled()
    expect(
      screen.getByRole('button', { name: /Adicionar \/ Editar \/ Excluir/ }),
    ).toBeEnabled()
    expect(screen.getByText('selecionado(s)')).toBeVisible()
  })

  it('loads the next page when the end of the list is reached', async () => {
    const fetch = stub([
      { items: rows(10), total: 15, page: 1, pages: 2 },
      { items: rows(5, 10), total: 15, page: 2, pages: 2 },
    ])
    renderLog()
    expect(await screen.findByRole('button', { name: 'PY14' })).toBeVisible()
    expect(fetch.mock.calls.some(([url]) => url.includes('page=2'))).toBe(true)
  })

  it('shows an empty state', async () => {
    stub([{ items: [], total: 0, page: 1, pages: 1 }])
    renderLog()
    expect(await screen.findByText('Nenhum QSO encontrado')).toBeVisible()
  })

  it('keeps the filters after visiting another area, and clears them', async () => {
    stub([{ items: rows(1), total: 1, page: 1, pages: 1 }])
    const first = renderLog()
    await userEvent.selectOptions(screen.getByLabelText('Banda'), '20M')
    await userEvent.click(screen.getByRole('tab', { name: 'Sem QSL' }))
    first.unmount()
    renderLog()
    expect(screen.getByLabelText('Banda')).toHaveValue('20M')
    expect(screen.getByRole('tab', { name: 'Sem QSL' })).toHaveAttribute(
      'aria-selected',
      'true',
    )
    await userEvent.click(
      screen.getByRole('button', { name: 'Limpar filtros' }),
    )
    expect(screen.getByLabelText('Banda')).toHaveValue('')
    expect(
      screen.queryByRole('button', { name: 'Limpar filtros' }),
    ).not.toBeInTheDocument()
  })

  it('remembers compact rows', async () => {
    stub([{ items: rows(1), total: 1, page: 1, pages: 1 }])
    const first = renderLog()
    await userEvent.click(
      screen.getByRole('button', { name: 'Linhas compactas' }),
    )
    first.unmount()
    renderLog()
    expect(
      screen.getByRole('button', { name: 'Linhas compactas' }),
    ).toHaveAttribute('aria-pressed', 'true')
  })
})
