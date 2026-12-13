import React, { useEffect, useState } from 'react'
import { BulkActionDialog } from '../components/BulkActionDialog.jsx'
import { QsoDrawer } from '../components/QsoDrawer.jsx'
import { Badge, Button, Empty, Notice, PageHead } from '../components/ui.jsx'
import { api, downloadBlob } from '../lib/api.js'
import { fmt, short } from '../lib/format.js'

export function LogPage({ workspace }) {
  const [data, setData] = useState({ items: [], total: 0, page: 1, pages: 1 }),
    [filters, setFilters] = useState({
      q: '',
      band: '',
      mode: '',
      provider: '',
      missing_in: '',
      differences: '',
      duplicate: '',
      confirmed: '',
    }),
    [page, setPage] = useState(1),
    [loading, setLoading] = useState(false),
    [msg, setMsg] = useState(''),
    [detail, setDetail] = useState(null),
    [selected, setSelected] = useState(new Set()),
    [bulkOpen, setBulkOpen] = useState(false)
  const query = () => {
    const p = new URLSearchParams({ page: String(page), page_size: '100' })
    Object.entries(filters).forEach(([k, v]) => v && p.set(k, v))
    return p.toString()
  }
  async function load() {
    setLoading(true)
    setMsg('')
    try {
      setData(await api('/api/product/log?' + query()))
    } catch (e) {
      setMsg('Erro: ' + e.message)
    } finally {
      setLoading(false)
    }
  }
  useEffect(() => {
    const t = setTimeout(load, 160)
    return () => clearTimeout(t)
  }, [
    page,
    filters.q,
    filters.band,
    filters.mode,
    filters.provider,
    filters.missing_in,
    filters.differences,
    filters.duplicate,
    filters.confirmed,
  ])
  useEffect(
    () => setPage(1),
    [
      filters.q,
      filters.band,
      filters.mode,
      filters.provider,
      filters.missing_in,
      filters.differences,
      filters.duplicate,
      filters.confirmed,
    ],
  )
  function toggle(id) {
    setSelected((prev) => {
      const n = new Set(prev)
      n.has(id) ? n.delete(id) : n.add(id)
      return n
    })
  }
  async function selectAll() {
    try {
      const p = new URLSearchParams()
      Object.entries(filters).forEach(([k, v]) => v && p.set(k, v))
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
  return (
    <>
      <PageHead
        eyebrow="LOG CONSOLIDADO"
        title="Um QSO. Todas as fontes."
        subtitle="Pesquise, filtre e abra qualquer contato para entender exatamente de onde cada campo veio."
        action={
          <Button kind="secondary" onClick={selectAll}>
            Selecionar todos
          </Button>
        }
      />
      {msg && (
        <Notice tone={msg.startsWith('Erro') ? 'error' : 'info'}>{msg}</Notice>
      )}
      <section className="u-filterbar">
        <div className="u-search">
          <span>⌕</span>
          <input
            value={filters.q}
            onChange={(e) =>
              setFilters((v) => ({ ...v, q: e.target.value.toUpperCase() }))
            }
            placeholder="Indicativo, país, grid, comentário…"
          />
        </div>
        <select
          value={filters.band}
          onChange={(e) => setFilters((v) => ({ ...v, band: e.target.value }))}
        >
          <option value="">Todas as bandas</option>
          {(opts.bands || []).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          value={filters.mode}
          onChange={(e) => setFilters((v) => ({ ...v, mode: e.target.value }))}
        >
          <option value="">Todos os modos</option>
          {(opts.modes || []).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          value={filters.provider}
          onChange={(e) =>
            setFilters((v) => ({ ...v, provider: e.target.value }))
          }
        >
          <option value="">Qualquer fonte</option>
          {(opts.providers || []).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          value={filters.missing_in}
          onChange={(e) =>
            setFilters((v) => ({ ...v, missing_in: e.target.value }))
          }
        >
          <option value="">Sem filtro de ausência</option>
          {(opts.available_providers || []).map((x) => (
            <option key={x}>{x}</option>
          ))}
        </select>
        <select
          value={filters.differences}
          onChange={(e) =>
            setFilters((v) => ({ ...v, differences: e.target.value }))
          }
        >
          <option value="">Diferenças: todas</option>
          <option value="true">Com diferenças</option>
          <option value="false">Sem diferenças</option>
        </select>
      </section>
      {selected.size > 0 && (
        <div className="u-selection">
          <span>
            <b>{fmt(selected.size)}</b> selecionado(s)
          </span>
          <div>
            <Button small kind="secondary" onClick={exportSelected}>
              Exportar ADIF
            </Button>
            <Button
              small
              disabled={selected.size > 10000}
              onClick={() => setBulkOpen(true)}
            >
              Adicionar / Editar / Excluir
            </Button>
            <button onClick={() => setSelected(new Set())}>Limpar</button>
          </div>
        </div>
      )}
      <div className="u-log-list">
        {loading && !data.items?.length ? (
          <div className="u-loading">Carregando log…</div>
        ) : (
          (data.items || []).map((row) => (
            <article
              key={row.logical_id}
              className={selected.has(row.logical_id) ? 'selected' : ''}
            >
              <input
                type="checkbox"
                checked={selected.has(row.logical_id)}
                onChange={() => toggle(row.logical_id)}
              />
              <button
                className="u-log-main"
                onClick={() => setDetail(row.logical_id)}
              >
                <span>
                  <b>{row.call}</b>
                  <small>
                    {row.date} · {row.time?.slice(0, 5)} UTC
                  </small>
                </span>
                <span className="u-band">
                  <b>{row.band || '—'}</b>
                  <small>
                    {row.mode || '—'} {row.freq ? `· ${row.freq}` : ''}
                  </small>
                </span>
                <span className="u-place">
                  <b>{row.country || '—'}</b>
                  <small>{row.grid || row.state || 'sem localização'}</small>
                </span>
                <span className="u-badges">
                  {row.providers?.map((p) => (
                    <Badge key={p} tone={p === 'QRZ' ? 'truth' : 'ok'}>
                      {short(p)}
                    </Badge>
                  ))}
                  {row.missing_in?.slice(0, 3).map((p) => (
                    <Badge key={p} tone="warn">
                      −{short(p)}
                    </Badge>
                  ))}
                </span>
                <span className="u-row-status">
                  {row.duplicate && <Badge tone="danger">dup</Badge>}
                  {row.difference_count > 0 && (
                    <Badge tone="warn">{row.difference_count} dif.</Badge>
                  )}
                  {row.confirmed && <Badge tone="ok">QSL</Badge>}
                  <em>›</em>
                </span>
              </button>
            </article>
          ))
        )}
      </div>
      {!loading && !data.items?.length && (
        <Empty title="Nenhum QSO encontrado">
          Ajuste os filtros ou atualize as fontes.
        </Empty>
      )}
      <div className="u-pager">
        <Button
          kind="secondary"
          small
          disabled={page <= 1}
          onClick={() => setPage((p) => p - 1)}
        >
          ← Anterior
        </Button>
        <span>
          Página <b>{data.page || page}</b> de {data.pages || 1} ·{' '}
          {fmt(data.total)} resultados
        </span>
        <Button
          kind="secondary"
          small
          disabled={page >= (data.pages || 1)}
          onClick={() => setPage((p) => p + 1)}
        >
          Próxima →
        </Button>
      </div>
      {detail && (
        <QsoDrawer logicalId={detail} onClose={() => setDetail(null)} />
      )}{' '}
      {bulkOpen && (
        <BulkActionDialog
          ids={[...selected]}
          onClose={() => setBulkOpen(false)}
          onDone={() => {
            load()
            setSelected(new Set())
          }}
        />
      )}
    </>
  )
}
