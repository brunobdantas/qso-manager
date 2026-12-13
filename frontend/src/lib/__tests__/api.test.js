import { describe, expect, it, vi } from 'vitest'
import { api } from '../api.js'

function mockFetch(status, body) {
  const fetch = vi.fn().mockResolvedValue({
    ok: status >= 200 && status < 300,
    status,
    statusText: 'X',
    text: () => Promise.resolve(body),
  })
  vi.stubGlobal('fetch', fetch)
  return fetch
}

describe('api', () => {
  it('sends JSON headers and parses JSON responses', async () => {
    const fetch = mockFetch(200, '{"ok":true}')
    await expect(api('/api/health')).resolves.toEqual({ ok: true })
    expect(fetch).toHaveBeenCalledWith(
      '/api/health',
      expect.objectContaining({
        headers: expect.objectContaining({
          'Content-Type': 'application/json',
        }),
      }),
    )
  })

  it('returns null for an empty body', async () => {
    mockFetch(204, '')
    await expect(api('/api/x')).resolves.toBeNull()
  })

  it('raises the backend detail message on errors', async () => {
    mockFetch(400, '{"detail":"Snapshot desatualizado"}')
    await expect(api('/api/x')).rejects.toThrow('Snapshot desatualizado')
  })

  it('serializes structured error details', async () => {
    mockFetch(422, '{"detail":[{"loc":["body"]}]}')
    await expect(api('/api/x')).rejects.toThrow('[{"loc":["body"]}]')
  })
})
