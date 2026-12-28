import { useCallback, useEffect, useState } from 'react'

// Hash-based routes (#/log, #/sources…) give every area its own URL, so the
// back button, bookmarks and "open in new window" work without any change to
// the local FastAPI server or the packaged Windows launcher.

export function readRoute<T extends string>(
  valid: readonly T[],
  fallback: T = valid[0],
): T {
  const id = window.location.hash.replace(/^#\/?/, '').split(/[/?]/)[0]
  return (valid as readonly string[]).includes(id) ? (id as T) : fallback
}

export function useHashRoute<T extends string>(
  valid: readonly T[],
  fallback: T = valid[0],
): [T, (id: T) => void] {
  const [route, setRoute] = useState<T>(() => readRoute(valid, fallback))

  useEffect(() => {
    const onChange = () => setRoute(readRoute(valid, fallback))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [valid, fallback])

  const navigate = useCallback(
    (id: T) => {
      if (!valid.includes(id)) return
      if (readRoute(valid, fallback) !== id) window.location.hash = '/' + id
      setRoute(id)
      window.scrollTo?.(0, 0)
    },
    [valid, fallback],
  )

  return [route, navigate]
}

// Extra segments select something inside an area: #/tools/award/excluded.
export function routeParams(): string[] {
  return window.location.hash
    .replace(/^#\/?/, '')
    .split('?')[0]
    .split('/')
    .slice(1)
}

export function openRoute(path: string): void {
  window.location.hash = '/' + path
  window.scrollTo?.(0, 0)
}
