import React, { useEffect, useRef, useState } from 'react'
import { ShieldAlert } from 'lucide-react'
import { setConfirmListener } from '../lib/confirm.js'
import { Button } from './ui.jsx'

export function ConfirmHost() {
  const [request, setRequest] = useState(null)
  const confirmRef = useRef(null)
  const returnFocus = useRef(null)

  useEffect(
    () =>
      setConfirmListener((next) => {
        returnFocus.current = document.activeElement
        setRequest(next)
      }),
    [],
  )

  useEffect(() => {
    if (!request) return undefined
    confirmRef.current?.focus()
    function onKey(event) {
      if (event.key === 'Escape') answer(false)
    }
    document.addEventListener('keydown', onKey)
    return () => document.removeEventListener('keydown', onKey)
  })

  function answer(value) {
    const current = request
    setRequest(null)
    current?.resolve(value)
    returnFocus.current?.focus?.()
  }

  if (!request) return null
  const {
    title = 'Confirmar ação',
    message,
    confirmLabel = 'Confirmar',
    cancelLabel = 'Cancelar',
  } = request
  return (
    <div className="u-modal-bg" onClick={() => answer(false)}>
      <div
        className="u-modal u-confirm"
        role="alertdialog"
        aria-modal="true"
        aria-labelledby="u-confirm-title"
        aria-describedby="u-confirm-message"
        onClick={(event) => event.stopPropagation()}
      >
        <div className="u-confirm-head">
          <ShieldAlert size={22} strokeWidth={2} aria-hidden="true" />
          <h2 id="u-confirm-title">{title}</h2>
        </div>
        <p id="u-confirm-message">{message}</p>
        <div className="u-confirm-actions">
          <Button kind="secondary" onClick={() => answer(false)}>
            {cancelLabel}
          </Button>
          <Button ref={confirmRef} onClick={() => answer(true)}>
            {confirmLabel}
          </Button>
        </div>
      </div>
    </div>
  )
}
