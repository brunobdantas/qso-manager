import React from 'react'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { render, screen, waitFor } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { api } from '../../lib/api.ts'
import { downloadMasterAndAudit } from '../../lib/master.ts'
import {
  DailyRoutine,
  eqslStep,
  masterStep,
  sourcesStep,
} from '../DailyRoutine.jsx'

vi.mock('../../lib/api.ts', () => ({ api: vi.fn() }))
vi.mock('../../lib/master.ts', () => ({
  downloadMasterAndAudit: vi.fn(async () => 'MASTER.adi'),
}))

const NOW = Date.parse('2026-12-28T20:00:00Z')
const source = (provider, hours, extra) => ({
  provider,
  configured: true,
  snapshot: {
    downloaded_at: new Date(Date.now() - hours * 3600000).toISOString(),
  },
  ...extra,
})
const state = (safe_updates, up_to_date) => ({
  eqsl_qrz: { ready: true, safe_updates },
  master: {
    ready: true,
    up_to_date,
    last_export: {
      records: 28416,
      excluded: 581,
      generated_at: new Date().toISOString(),
    },
  },
})

function show(providers, syncAll = vi.fn()) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <DailyRoutine status={{ providers }} syncAll={syncAll} />
    </QueryClientProvider>,
  )
  return syncAll
}
const rest = () =>
  screen.findByRole('button', { name: 'Fazer os passos restantes' })

beforeEach(() => {
  vi.clearAllMocks()
  window.location.hash = ''
})

describe('routine steps', () => {
  it('asks for a new read only of online sources that are old', () => {
    const at = (h) => ({
      downloaded_at: new Date(NOW - h * 3600000).toISOString(),
    })
    const list = [
      { provider: 'QRZ', configured: true, snapshot: at(1) },
      { provider: 'LOTW', configured: true, snapshot: at(20) },
      {
        provider: 'HRD',
        configured: true,
        source_kind: 'local_adif',
        snapshot: at(900),
      },
      { provider: 'WRL', configured: true, participates: false, snapshot: {} },
    ]
    expect(sourcesStep(list, NOW)).toEqual({
      done: false,
      text: 'LoTW precisa de uma leitura nova.',
    })
    expect(sourcesStep(list.slice(0, 1), NOW).done).toBe(true)
    expect(sourcesStep([], NOW).done).toBe(false)
  })

  it('describes eQSL and Master states', () => {
    expect(eqslStep({ ready: true, safe_updates: 22 }).text).toBe(
      '22 confirmações prontas para gravar.',
    )
    expect(eqslStep({ ready: true, safe_updates: 0 }).done).toBe(true)
    expect(eqslStep({ ready: true, safe_updates: 0, review: 103 })).toEqual({
      done: true,
      text: 'Nenhuma confirmação nova para gravar. 103 para aprovar.',
    })
    expect(eqslStep({ ready: false, safe_updates: 0 }).done).toBe(false)
    expect(masterStep({ ready: false }).blocked).toBe(true)
    expect(masterStep(state(0, true).master).done).toBe(true)
    expect(masterStep(state(0, false).master).text).toMatch(
      /^As fontes mudaram\. O último tinha 28\.416 QSOs/,
    )
  })
})

describe('Fazer os passos restantes', () => {
  it('stops at the eQSL review instead of writing', async () => {
    api.mockResolvedValue(state(22, false))
    const syncAll = show([source('QRZ', 1)])
    await userEvent.click(await rest())
    await waitFor(() => expect(window.location.hash).toBe('#/qsl/revisar'))
    expect(syncAll).not.toHaveBeenCalled()
    expect(downloadMasterAndAudit).not.toHaveBeenCalled()
    expect(api.mock.calls.every(([path]) => path.endsWith('/routine'))).toBe(
      true,
    )
  })

  it('updates old sources and then downloads the Master', async () => {
    api.mockResolvedValue(state(0, false))
    const syncAll = show(
      [source('QRZ', 30)],
      vi.fn(async () => ({ failed: 0 })),
    )
    await userEvent.click(await rest())
    await waitFor(() => expect(downloadMasterAndAudit).toHaveBeenCalledOnce())
    expect(syncAll).toHaveBeenCalledOnce()
  })

  it('does not go on when a source failed', async () => {
    api.mockResolvedValue(state(0, false))
    show(
      [source('QRZ', 30)],
      vi.fn(async () => ({ failed: 1 })),
    )
    await userEvent.click(await rest())
    expect(
      await screen.findByText(/Nem todas as fontes foram atualizadas/),
    ).toBeVisible()
    expect(downloadMasterAndAudit).not.toHaveBeenCalled()
  })

  it('says so when nothing is left', async () => {
    api.mockResolvedValue(state(0, true))
    show([source('QRZ', 1)])
    expect(await screen.findByText('Tudo feito por hoje.')).toBeVisible()
    expect(
      screen.queryByRole('button', { name: 'Fazer os passos restantes' }),
    ).toBeNull()
    await userEvent.click(
      screen.getByRole('button', { name: '581 ficaram de fora' }),
    )
    expect(window.location.hash).toBe('#/tools/award/excluded')
  })
})
