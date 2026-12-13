import React, {
  useEffect,
  useMemo,
  useRef,
  useState,
  type KeyboardEvent as ReactKeyboardEvent,
  type ReactNode,
} from 'react'
import { useQuery } from '@tanstack/react-query'
import { Search } from 'lucide-react'
import { NavIcon } from './icons.jsx'
import { apiGet } from '../lib/api.ts'
import type { NavId } from '../lib/constants.ts'
import type { LogPage } from '../types/domain.ts'

export interface PaletteAction {
  id: string
  label: string
  run: () => void
}

interface PaletteItem {
  group: 'Áreas' | 'Ações' | 'QSOs'
  key: string
  label: string
  hint?: string
  icon?: ReactNode
  run: () => void
}

interface CommandPaletteProps {
  nav: [NavId, string, ...unknown[]][]
  actions?: PaletteAction[]
  navigate: (id: NavId) => void
  onOpenQso: (logicalId: string) => void
}

// Ctrl+K / Cmd+K: jump to any area, run a global action or find a QSO by
// callsign from anywhere in the app.

export function isPaletteShortcut(e: {
  ctrlKey?: boolean
  metaKey?: boolean
  altKey?: boolean
  key?: string
}): boolean {
  return Boolean(
    (e.ctrlKey || e.metaKey) && !e.altKey && e.key?.toLowerCase() === 'k',
  )
}

export function matches(label: string, query: string): boolean {
  const q = query.trim().toLowerCase()
  if (!q) return true
  const text = label.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '')
  return q
    .normalize('NFD')
    .replace(/[̀-ͯ]/g, '')
    .split(/\s+/)
    .every((part) => text.includes(part))
}

function useDebounced<T>(value: T, delay = 180): T {
  const [v, setV] = useState(value)
  useEffect(() => {
    const t = setTimeout(() => setV(value), delay)
    return () => clearTimeout(t)
  }, [value, delay])
  return v
}

export function CommandPalette({
  nav,
  actions = [],
  navigate,
  onOpenQso,
}: CommandPaletteProps) {
  const [open, setOpen] = useState(false)
  const [query, setQuery] = useState('')
  const [active, setActive] = useState(0)
  const inputRef = useRef<HTMLInputElement>(null)
  const restoreRef = useRef<HTMLElement | null>(null)

  useEffect(() => {
    function onKey(e: KeyboardEvent) {
      if (isPaletteShortcut(e)) {
        e.preventDefault()
        setOpen((o) => !o)
      }
    }
    function onOpen() {
      setOpen(true)
    }
    window.addEventListener('keydown', onKey)
    window.addEventListener('qso-manager:command-palette', onOpen)
    return () => {
      window.removeEventListener('keydown', onKey)
      window.removeEventListener('qso-manager:command-palette', onOpen)
    }
  }, [])

  useEffect(() => {
    if (open) {
      restoreRef.current = document.activeElement as HTMLElement | null
      setQuery('')
      setActive(0)
      setTimeout(() => inputRef.current?.focus(), 0)
    } else {
      restoreRef.current?.focus?.()
    }
  }, [open])

  const term = useDebounced(query.trim())
  const callsign = term.length >= 3 && /^[a-z0-9/]+$/i.test(term)
  const qsos = useQuery({
    queryKey: ['palette-qsos', term.toUpperCase()],
    queryFn: () =>
      apiGet('/api/product/log', {
        q: term,
        page: 1,
        page_size: 8,
      }) as Promise<LogPage>,
    enabled: open && callsign,
  })

  const items = useMemo(() => {
    const list: PaletteItem[] = []
    nav
      .filter(([, label]) => matches('Ir para ' + label, query))
      .forEach(([id, label]) =>
        list.push({
          group: 'Áreas',
          key: 'nav-' + id,
          label,
          icon: <NavIcon id={id} size={16} />,
          run: () => navigate(id),
        }),
      )
    actions
      .filter((a) => matches(a.label, query))
      .forEach((a) => list.push({ group: 'Ações', key: 'act-' + a.id, ...a }))
    if (callsign) {
      ;(qsos.data?.items || []).forEach((q) =>
        list.push({
          group: 'QSOs',
          key: 'qso-' + q.logical_id,
          label: q.call,
          hint: `${q.date} ${String(q.time || '').slice(0, 5)} · ${q.band} · ${q.mode}`,
          icon: <Search size={16} aria-hidden="true" />,
          run: () => onOpenQso(q.logical_id),
        }),
      )
    }
    return list
  }, [nav, actions, query, callsign, qsos.data, navigate, onOpenQso])

  useEffect(() => {
    setActive((a) => Math.min(a, Math.max(0, items.length - 1)))
  }, [items.length])

  if (!open) return null

  function run(item: PaletteItem) {
    setOpen(false)
    item.run()
  }

  function onKeyDown(e: ReactKeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Escape') {
      e.preventDefault()
      setOpen(false)
    } else if (e.key === 'ArrowDown') {
      e.preventDefault()
      setActive((a) => Math.min(items.length - 1, a + 1))
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      setActive((a) => Math.max(0, a - 1))
    } else if (e.key === 'Enter' && items[active]) {
      e.preventDefault()
      run(items[active])
    }
  }

  let lastGroup: string | null = null
  return (
    <div
      className="u-cmdk-bg"
      onMouseDown={(e) => e.target === e.currentTarget && setOpen(false)}
    >
      <div
        className="u-cmdk"
        role="dialog"
        aria-modal="true"
        aria-label="Paleta de comandos"
      >
        <input
          ref={inputRef}
          role="combobox"
          aria-expanded="true"
          aria-controls="u-cmdk-list"
          aria-activedescendant={items[active]?.key}
          placeholder="Buscar área, ação ou indicativo…"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value)
            setActive(0)
          }}
          onKeyDown={onKeyDown}
        />
        <ul id="u-cmdk-list" role="listbox">
          {items.map((item, i) => {
            const header =
              item.group !== lastGroup ? (
                <li role="presentation" key={'g-' + item.group}>
                  {item.group}
                </li>
              ) : null
            lastGroup = item.group
            return (
              <React.Fragment key={item.key}>
                {header}
                <li
                  id={item.key}
                  role="option"
                  aria-selected={i === active}
                  onMouseEnter={() => setActive(i)}
                  onClick={() => run(item)}
                >
                  {item.icon}
                  <span className={item.group === 'QSOs' ? 'u-mono' : ''}>
                    {item.label}
                  </span>
                  {item.hint && <small>{item.hint}</small>}
                </li>
              </React.Fragment>
            )
          })}
        </ul>
        {!items.length && (
          <div className="u-cmdk-empty">
            {callsign && qsos.isFetching
              ? 'Buscando no log…'
              : 'Nada encontrado.'}
          </div>
        )}
      </div>
    </div>
  )
}

export function openCommandPalette() {
  window.dispatchEvent(new Event('qso-manager:command-palette'))
}
