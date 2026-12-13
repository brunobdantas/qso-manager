import { useCallback, useEffect, useState } from 'react'

// Hash-based routes (#/log, #/sources…) give every area its own URL, so the
// back button, bookmarks and "open in new window" work without any change to
// the local FastAPI server or the packaged Windows launcher.

export function readRoute(valid, fallback = valid[0]) {
  const id = window.location.hash.replace(/^#\/?/, '').split(/[/?]/)[0]
  return valid.includes(id) ? id : fallback
}

export function useHashRoute(valid, fallback = valid[0]) {
  const [route, setRoute] = useState(() => readRoute(valid, fallback))

  useEffect(() => {
    const onChange = () => setRoute(readRoute(valid, fallback))
    window.addEventListener('hashchange', onChange)
    return () => window.removeEventListener('hashchange', onChange)
  }, [valid, fallback])

  const navigate = useCallback(
    (id) => {
      if (!valid.includes(id)) return
      if (readRoute(valid, fallback) !== id) window.location.hash = '/' + id
      setRoute(id)
      window.scrollTo?.(0, 0)
    },
    [valid, fallback],
  )

  return [route, navigate]
}
