import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { render, screen, within } from '@testing-library/react'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import App900 from './App900.jsx'
import { NAV } from './lib/constants.ts'
import { VERSION } from './lib/version.js'

function stubBackend() {
  const fetch = vi.fn((path) => {
    const body =
      path === '/api/product/sync-all/active'
        ? { active: false }
        : path === '/api/product/status'
          ? { providers: [] }
          : {}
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

describe('App900 shell', () => {
  it('shows every navigation area and starts on the overview', () => {
    stubBackend()
    const { container } = render(
      <QueryClientProvider client={new QueryClient()}>
        <App900 />
      </QueryClientProvider>,
    )
    const sidebar = container.querySelector('.u-sidebar nav')
    for (const [, label] of NAV) {
      expect(within(sidebar).getByText(label)).toBeInTheDocument()
    }
    expect(within(sidebar).getByText('Painel').closest('button')).toHaveClass(
      'active',
    )
  })

  it('asks the backend for status and active sync jobs on start', () => {
    const fetch = stubBackend()
    render(
      <QueryClientProvider client={new QueryClient()}>
        <App900 />
      </QueryClientProvider>,
    )
    const paths = fetch.mock.calls.map(([path]) => path)
    expect(paths).toContain('/api/product/status')
    expect(paths).toContain('/api/product/sync-all/active')
    expect(
      screen.getAllByText(VERSION, { exact: false }).length,
    ).toBeGreaterThan(0)
  })
})
