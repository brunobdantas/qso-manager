import { afterEach, describe, expect, it, vi } from 'vitest'
import { downloadBlob } from '../api.ts'
import { onPhone } from '../phone.ts'
import { setToastListener } from '../toast.ts'

function useAgent(value) {
  vi.spyOn(window.navigator, 'userAgent', 'get').mockReturnValue(value)
}

describe('saving files in the Android app', () => {
  afterEach(() => {
    vi.restoreAllMocks()
    vi.unstubAllGlobals()
  })

  it('hands the file to the app and says where it went', async () => {
    useAgent('Mozilla/5.0 QSOManagerAndroid')
    const fetch = vi.fn(async () => ({
      ok: true,
      json: async () => ({ name: 'MASTER 1.adi' }),
    }))
    vi.stubGlobal('fetch', fetch)
    const messages = []
    const stop = setToastListener((item) => messages.push(item.message))
    downloadBlob('MASTER 1.adi', 'x')
    await vi.waitFor(() => expect(messages).toHaveLength(1))
    stop()
    expect(fetch.mock.calls[0][0]).toBe('/android/save?name=MASTER%201.adi')
    expect(messages[0]).toContain('Downloads')
  })

  it('shows why a file was not saved', async () => {
    useAgent('Mozilla/5.0 QSOManagerAndroid')
    vi.stubGlobal(
      'fetch',
      vi.fn(async () => ({
        ok: false,
        json: async () => ({ detail: 'sem espaço' }),
      })),
    )
    const messages = []
    const stop = setToastListener((item) => messages.push(item))
    downloadBlob('a.adi', 'x')
    await vi.waitFor(() => expect(messages).toHaveLength(1))
    stop()
    expect(messages[0]).toMatchObject({
      message: 'Erro: sem espaço',
      tone: 'error',
    })
  })

  it('is off in the browser of the computer', () => {
    useAgent('Mozilla/5.0 Chrome')
    expect(onPhone()).toBe(false)
  })
})
