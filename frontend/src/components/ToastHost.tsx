import { useEffect, useState } from 'react'
import { CircleAlert, Info, X } from 'lucide-react'
import { setToastListener, type ToastItem } from '../lib/toast.ts'

export function ToastHost() {
  const [items, setItems] = useState<ToastItem[]>([])

  useEffect(
    () =>
      setToastListener((item) =>
        setItems((list) => [
          ...list.filter((x) => x.message !== item.message).slice(-3),
          item,
        ]),
      ),
    [],
  )

  useEffect(() => {
    if (!items.length) return undefined
    const timers = items.map((item) =>
      setTimeout(
        () => setItems((list) => list.filter((x) => x.id !== item.id)),
        item.duration,
      ),
    )
    return () => timers.forEach(clearTimeout)
  }, [items])

  const dismiss = (id: number) =>
    setItems((list) => list.filter((x) => x.id !== id))

  return (
    <div className="u-toasts" aria-live="polite" aria-relevant="additions">
      {items.map((item) => (
        <div
          key={item.id}
          className={'u-toast ' + item.tone}
          role={item.tone === 'error' ? 'alert' : 'status'}
        >
          {item.tone === 'error' ? (
            <CircleAlert size={16} aria-hidden="true" />
          ) : (
            <Info size={16} aria-hidden="true" />
          )}
          <span>{item.message}</span>
          <button
            type="button"
            onClick={() => dismiss(item.id)}
            aria-label="Fechar notificação"
          >
            <X size={14} aria-hidden="true" />
          </button>
        </div>
      ))}
    </div>
  )
}
