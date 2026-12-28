import React, { useMemo, useRef, useState } from 'react'
import { useInfiniteQuery } from '@tanstack/react-query'
import { useVirtualizer } from '@tanstack/react-virtual'
import { Download, PencilLine, Search } from 'lucide-react'
import { BulkActionDialog } from '../components/BulkActionDialog.jsx'
import { QsoDrawer } from '../components/QsoDrawer.jsx'
import { Button, Empty, Notice } from '../components/ui.jsx'
import { api, downloadBlob } from '../lib/api.ts'
import { cls, fmt, short } from '../lib/format.ts'
import { SkeletonRows } from '../components/Skeleton.tsx'

const PAGE_SIZE = 200
const ROW_HEIGHT = { comfortable: 52, compact: 34 }
const STATE_KEY = 'qso-manager.log'
const DENSITY_KEY = 'qso-manager.log-density'

export const VIEWS = [
  ['all', 'Todos', {}],
  ['no-qsl', 'Sem QSL', { confirmed: 'false' }],
  ['differences', 'Com diferenças', { differences: 'true' }],
  ['duplicates', 'Duplicados', { duplicate: 'true' }],
]

const EMPTY_FILTERS = {
  q: '',
  band: '',
  mode: '',
  provider: '',
  missing_in: '',
}

export function logQuery(filters, view, page) {
  const p = new URLSearchParams({
    page: String(page),
    page_size: String(PAGE_SIZE),
  })
  const viewFilters = (VIEWS.find(([id]) => id === view) || VIEWS[0])[2]
  Object.entries({ ...filters, ...viewFilters }).forEach(
    ([k, v]) => v && p.set(k, v),
  )
  return p.toString()
}

// Filters survive a visit to another area, but not closing the app: a filter
// forgotten from yesterday would look like missing QSOs.
function savedState() {
  try {
    return JSON.parse(sessionStorage.getItem(STATE_KEY)) || {}
  } catch {
    return {}
  }
}

function savedDensity() {
  try {
    return localStorage.getItem(DENSITY_KEY) === 'compact'
      ? 'compact'
      : 'comfortable'
  } catch {
    return 'comfortable'
  }
}

function store(storage, key, value) {
  try {
    storage().setItem(key, value)
  } catch {
    // Private mode or blocked storage: the choice just is not remembered.
  }
}

function useDebounced(value, delay = 200) {
  const [debounced, setDebounced] = useState(value)
  React.useEffect(() => {
    const t = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(t)
  }, [value, delay])
  return debounced
}

export function LogPage({ workspace }) {
  const [filters, setFilters] = useState(() => ({
    ...EMPTY_FILTERS,
    ...savedState().filters,
  }))
  const [view, setView] = useState(() => savedState().view || 'all')
  const [density, setDensity] = useState(savedDensity)
  const rowHeight = ROW_HEIGHT[density]
  const [msg, setMsg] = useState('')
  const [detail, setDetail] = useState(null)
  const [selected, setSelected] = useState(() => new Set())
  const [bulkOpen, setBulkOpen] = useState(false)
  const debouncedFilters = useDebounced(filters)
  const scrollRef = useRef(null)
  const filtered = view !== 'all' || Object.values(filters).some(Boolean)

  React.useEffect(() => {
    store(() => sessionStorage, STATE_KEY, JSON.stringify({ filters, view }))
  }, [filters, view])

  const log = useInfiniteQuery({
    queryKey: ['log', debouncedFilters, view],
    queryFn: ({ pageParam }) =>
      api('/api/product/log?' + logQuery(debouncedFilters, view, pageParam)),
    initialPageParam: 1,
    getNextPageParam: (last) =>
      last && last.page < last.pages ? last.page + 1 : undefined,
  })
  const rows = useMemo(
    () => (log.data?.pages || []).flatMap((p) => p?.items || []),
    [log.data],
  )
  const total = log.data?.pages?.[0]?.total ?? 0

  const virtualizer = useVirtualizer({
    count: rows.length,
    getScrollElement: () => scrollRef.current,
    estimateSize: () => rowHeight,
    overscan: 12,
    initialRect: { width: 1000, height: 640 },
  })
  React.useEffect(() => {
    virtualizer.measure?.()
  }, [rowHeight, virtualizer])
  const items = virtualizer.getVirtualItems()
  const last = items.at(-1)
  React.useEffect(() => {
    if (
      last &&
      last.index >= rows.length - 20 &&
      log.hasNextPage &&
      !log.isFetchingNextPage
    )
      log.fetchNextPage()
  }, [last?.index, rows.length, log])

  function setFilter(key, value) {
    setFilters((v) => ({ ...v, [key]: value }))
  }
  function toggle(id) {
    setSelected((prev) => {
      const n = new Set(prev)
      n.has(id) ? n.delete(id) : n.add(id)
      return n
    })
  }
  function clearFilters() {
    setFilters(EMPTY_FILTERS)
    setView('all')
  }
  function toggleDensity() {
    const next = density === 'compact' ? 'comfortable' : 'compact'
    setDensity(next)
    store(() => localStorage, DENSITY_KEY, next)
  }
  async function selectAll() {
    try {
      const p = new URLSearchParams(logQuery(filters, view, 1))
      p.delete('page')
      p.delete('page_size')
      p.set('limit', '50000')
      const r = await api('/api/qso-manager/ids?' + p.toString())
      setSelected(new Set(r.ids || []))
      setMsg(`${fmt(r.ids?.length)} QSO(s) selecionados.`)
    } catch (e) {
      setMsg('Erro: ' + e.message)
    }
  }
  async function exportSelected() {
    if (!selected.size) return
    try {
      const response = await fetch('/api/qso-manager/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ logical_ids: [...selected] }),
      })
      if (!response.ok) {
        const x = await response.json()
        throw new Error(x.detail || 'Falha no export')
      }
      const blob = await response.blob()
      downloadBlob('PU2BRU-QSO-Manager-export.adi', blob)
      setMsg(`${fmt(selected.size)} QSO(s) exportados.`)
    } catch (e) {
      setMsg('Erro: ' + e.message)
    }
  }

  const opts = workspace || {}
  const at = detail ? rows.findIndex((r) => r.logical_id === detail) : -1
  const paddingTop = items.length ? items[0].start : 0
  const paddingBottom = items.length
    ? virtualizer.getTotalSize() - items.at(-1).end
    : 0

  return (
    <div className="u-logx">
      <section className="u-logx-head">
        <div>
          <h1>Log</h1>
          <p>{fmt(total)} QSO(s) consolidados nesta visão. Horários em UTC.</p>
        </div>
        <div className="u-logx-actions">
          <Button kind="secondary" onClick={selectAll}>
            Selecionar todos
          </Button>
          <Button
            kind="secondary"
            disabled={!selected.size}
            onClick={exportSelected}
          >
            <Download size={16} aria-hidden="true" />
            Exportar ADIF
          </Button>
          <Button
            disabled={!selected.size || selected.size > 10000}
            onClick={() => setBulkOpen(true)}
          >
            <PencilLine size={16} aria-hidden="true" />
            Adicionar / Editar / Excluir
          </Button>
        </div>
      </section>

      {msg && (
        <Notice tone={msg.startsWith('Erro') ? 'error' : 'info'}>{msg}</Notice>
      )}
      {log.isError && <Notice tone="error">Erro: {log.error.message}</Notice>}

      <div className="u-logx-views" role="tablist" aria-label="Visões">
        {VIEWS.map(([id, label]) => (
          <button
            key={id}
            role="tab"
            aria-selected={view === id}
            className={view === id ? 'active' : ''}
            onClick={() => setView(id)}
          >
            {label}
          </button>
        ))}
      </div>

      <section className="u-logx-filters" aria-label="Filtros">
        <label className="u-logx-search">
          <Search size={16} aria-hidden="true" />
          <input
            aria-label="Buscar no log"
            value={filters.q}
            onChange={(e) => setFilter('q', e.target.value.toUpperCase())}
            placeholder="Indicativo, país, grid, comentário…"
          />
        </label>
        <select
          aria-label="Banda"
          value={filters.band}
          onChange={(e) => setFilter('band', e.target.value)}
        >
          <option value="">Todas as bandas</option>
          {(opts.bands || []).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          aria-label="Modo"
          value={filters.mode}
          onChange={(e) => setFilter('mode', e.target.value)}
        >
          <option value="">Todos os modos</option>
          {(opts.modes || []).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          aria-label="Fonte"
          value={filters.provider}
          onChange={(e) => setFilter('provider', e.target.value)}
        >
          <option value="">Qualquer fonte</option>
          {(opts.providers || []).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          aria-label="Ausente em"
          value={filters.missing_in}
          onChange={(e) => setFilter('missing_in', e.target.value)}
        >
          <option value="">Sem filtro de ausência</option>
          {(opts.available_providers || []).map((x) => (
            <option key={x} value={x}>
              Ausente em {x}
            </option>
          ))}
        </select>
        {filtered && (
          <button className="u-link" onClick={clearFilters}>
            Limpar filtros
          </button>
        )}
        <button
          className="u-link"
          aria-pressed={density === 'compact'}
          onClick={toggleDensity}
        >
          Linhas compactas
        </button>
        {selected.size > 0 && (
          <span className="u-logx-selected">
            <b>{fmt(selected.size)}</b> selecionado(s)
            <button className="u-link" onClick={() => setSelected(new Set())}>
              Limpar
            </button>
          </span>
        )}
      </section>

      <div className={cls('u-logx-table', density)} ref={scrollRef}>
        <table>
          <thead>
            <tr>
              <th scope="col" className="u-logx-check">
                <span className="u-sr">Selecionar</span>
              </th>
              <th scope="col">Data · UTC</th>
              <th scope="col">Indicativo</th>
              <th scope="col">Banda</th>
              <th scope="col">Modo</th>
              <th scope="col">País</th>
              <th scope="col">Grid</th>
              <th scope="col">Fontes</th>
              <th scope="col">Situação</th>
            </tr>
          </thead>
          <tbody>
            {paddingTop > 0 && (
              <tr aria-hidden="true" style={{ height: paddingTop }} />
            )}
            {items.map((v) => {
              const row = rows[v.index]
              const isSelected = selected.has(row.logical_id)
              return (
                <tr
                  key={row.logical_id}
                  className={isSelected ? 'selected' : ''}
                  style={{ height: rowHeight }}
                >
                  <td className="u-logx-check">
                    <input
                      type="checkbox"
                      aria-label={`Selecionar ${row.call}`}
                      checked={isSelected}
                      onChange={() => toggle(row.logical_id)}
                    />
                  </td>
                  <td className="u-mono">
                    {row.date} {row.time?.slice(0, 5)}
                  </td>
                  <th scope="row">
                    <button
                      className="u-logx-call"
                      onClick={() => setDetail(row.logical_id)}
                    >
                      {row.call}
                    </button>
                  </th>
                  <td>{row.band || '—'}</td>
                  <td>{row.mode || '—'}</td>
                  <td>{row.country || '—'}</td>
                  <td className="u-mono">{row.grid || '—'}</td>
                  <td>
                    <span className="u-logx-sources">
                      {row.providers?.map((p) => (
                        <span key={p}>{short(p)}</span>
                      ))}
                      {row.missing_in?.slice(0, 3).map((p) => (
                        <span key={p} className="missing">
                          −{short(p)}
                        </span>
                      ))}
                    </span>
                  </td>
                  <td>
                    <span className="u-logx-status">
                      {row.duplicate && <span className="u-chip bad">dup</span>}
                      {row.difference_count > 0 && (
                        <span className="u-chip warn">
                          {row.difference_count} dif.
                        </span>
                      )}
                      {row.confirmed && <span className="u-chip ok">QSL</span>}
                    </span>
                  </td>
                </tr>
              )
            })}
            {paddingBottom > 0 && (
              <tr aria-hidden="true" style={{ height: paddingBottom }} />
            )}
          </tbody>
        </table>
        {log.isPending && <SkeletonRows rows={10} label="Carregando log" />}
        {!log.isPending && !rows.length && (
          <Empty title="Nenhum QSO encontrado">
            Ajuste os filtros ou atualize as fontes.
          </Empty>
        )}
        {log.isFetchingNextPage && (
          <div className="u-loading">Carregando mais QSOs…</div>
        )}
      </div>

      {detail && (
        <QsoDrawer
          logicalId={detail}
          onClose={() => setDetail(null)}
          onPrev={at > 0 ? () => setDetail(rows[at - 1].logical_id) : null}
          onNext={
            at >= 0 && at < rows.length - 1
              ? () => setDetail(rows[at + 1].logical_id)
              : null
          }
        />
      )}
      {bulkOpen && (
        <BulkActionDialog
          ids={[...selected]}
          onClose={() => setBulkOpen(false)}
          onDone={() => {
            log.refetch()
            setSelected(new Set())
          }}
        />
      )}
    </div>
  )
}
