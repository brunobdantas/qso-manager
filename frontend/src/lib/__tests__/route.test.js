import { afterEach, describe, expect, it } from 'vitest'
import { act, renderHook } from '@testing-library/react'
import { readRoute, useHashRoute } from '../route.js'

const ROUTES = ['overview', 'log', 'sources']

describe('hash routes', () => {
  afterEach(() => {
    window.location.hash = ''
  })

  it('reads the area from the hash and falls back for unknown ones', () => {
    window.location.hash = '#/log'
    expect(readRoute(ROUTES)).toBe('log')
    window.location.hash = '#/nope'
    expect(readRoute(ROUTES)).toBe('overview')
    window.location.hash = ''
    expect(readRoute(ROUTES)).toBe('overview')
  })

  it('navigates by updating the URL and follows back/forward', () => {
    const { result } = renderHook(() => useHashRoute(ROUTES))
    act(() => result.current[1]('sources'))
    expect(window.location.hash).toBe('#/sources')
    expect(result.current[0]).toBe('sources')
    act(() => {
      window.location.hash = '#/log'
      window.dispatchEvent(new HashChangeEvent('hashchange'))
    })
    expect(result.current[0]).toBe('log')
  })

  it('ignores unknown areas', () => {
    const { result } = renderHook(() => useHashRoute(ROUTES))
    act(() => result.current[1]('admin'))
    expect(result.current[0]).toBe('overview')
  })
})
