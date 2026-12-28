import { useEffect, useRef } from 'react'

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), select:not([disabled]), textarea:not([disabled]), summary, [tabindex]:not([tabindex="-1"])'

// A confirmation or the command palette may open on top of a dialog. They
// handle their own keys, so the dialog underneath must stay as it is.
const covered = () =>
  Boolean(document.querySelector('[role="alertdialog"], .u-cmdk'))

// Keyboard behavior shared by drawers and dialogs: Esc closes, Tab stays
// inside, and focus goes back to where it was. Spread the result on the
// element that holds the dialog. `suspended` hands the keys to a dialog this
// one opened on top of itself.
export function useDialog(onClose, { locked = false, suspended = false } = {}) {
  const ref = useRef(null)
  const state = useRef({ onClose, locked, suspended })
  useEffect(() => {
    state.current = { onClose, locked, suspended }
  })
  useEffect(() => {
    const previous = document.activeElement
    ref.current?.focus()
    function onKey(event) {
      const box = ref.current
      if (!box || state.current.suspended || covered()) return
      if (event.key === 'Escape') {
        if (!state.current.locked) state.current.onClose()
        return
      }
      if (event.key !== 'Tab') return
      const items = [...box.querySelectorAll(FOCUSABLE)]
      if (!items.length) {
        event.preventDefault()
        return
      }
      const at = document.activeElement
      const outside = !box.contains(at) || at === box
      if (event.shiftKey && (outside || at === items[0])) {
        event.preventDefault()
        items.at(-1).focus()
      } else if (
        !event.shiftKey &&
        (!box.contains(at) || at === items.at(-1))
      ) {
        event.preventDefault()
        items[0].focus()
      }
    }
    // Capture runs before a confirmation closes itself with the same key.
    document.addEventListener('keydown', onKey, true)
    return () => {
      document.removeEventListener('keydown', onKey, true)
      previous?.focus?.()
    }
  }, [])
  return { ref, role: 'dialog', 'aria-modal': 'true', tabIndex: -1 }
}
