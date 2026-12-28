import React, { useEffect, useMemo, useState } from 'react'
import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { Badge, Button, Empty, Notice, PageHead } from '../components/ui.jsx'
import { api } from '../lib/api.ts'
import { fmt, providerName } from '../lib/format.ts'
import { IntegrityPage } from './IntegrityPage.jsx'
import { SkeletonRows } from '../components/Skeleton.tsx'

// One queue for everything that needs attention (Pendências), with the
// advanced integrity tools (cases, assisted fixes, audit, monitor) one tab
// away. Remote writes stay in the flows that already preview, confirm and
// verify them; this screen only reads.

export const KINDS = [
  ['ALL', 'Todos'],
  ['MISSING', 'Faltantes'],
  ['DIFFERENCE', 'Divergências'],
  ['DUPLICATE', 'Duplicados'],
]

export const KIND_LABEL = {
  MISSING: 'Faltante',
  DIFFERENCE: 'Divergência',
  DUPLICATE: 'Duplicado',
}

const KIND_TONE = { MISSING: 'accent', DIFFERENCE: 'warn', DUPLICATE: 'bad' }

const BASE_FIELDS = [
  ['CALL', 'Indicativo'],
  ['QSO_DATE', 'Data'],
  ['TIME_ON', 'Hora UTC'],
  ['BAND', 'Banda'],
  ['MODE', 'Modo'],
  ['FREQ', 'Frequência'],
  ['GRIDSQUARE', 'Grid'],
  ['RST_SENT', 'RST enviado'],
  ['RST_RCVD', 'RST recebido'],
]

// ADIF dates and times are compact (20261212, 205130); show them readable.
export function displayValue(key, value) {
  const v = String(value ?? '')
  if (key === 'QSO_DATE' && /^\d{8}$/.test(v))
    return `${v.slice(0, 4)}-${v.slice(4, 6)}-${v.slice(6)}`
  if (key === 'TIME_ON' && /^\d{4}(\d{2})?$/.test(v))
    return v.match(/\d{2}/g).join(':')
  return v || '—'
}

export function kindsOf(item) {
  return item.types || [item.type]
}

// Rows for the side-by-side comparison: the identity fields plus every field
// the reconciler flagged, one column per provider (missing ones included).
export function comparisonRows(detail, item) {
  const records = detail?.source_records || {}
  const providers = [
    ...Object.keys(records).sort((a, b) =>
      a === 'QRZ' ? -1 : b === 'QRZ' ? 1 : a.localeCompare(b),
    ),
    ...(item?.missing_in || []).filter((p) => !(p in records)),
  ]
  const flagged = detail?.difference_fields || item?.difference_fields || []
  const fields = [
    ...BASE_FIELDS,
    ...flagged
      .filter((f) => !BASE_FIELDS.some(([k]) => k === f))
      .map((f) => [f, f]),
  ]
  const rows = fields
    .map(([key, label]) => {
      const values = providers.map((p) =>
        p in records ? (records[p]?.record?.[key] ?? '') : null,
      )
      if (values.every((v) => !v)) return null
      return {
        key,
        label,
        values,
        // Highlight only what the reconciler counts as a difference: a few
        // seconds in TIME_ON or "15m" against "15M" is the same QSO.
        differs: flagged.includes(key),
      }
    })
    .filter(Boolean)
  return { providers, rows }
}

function explain(item) {
  const parts = []
  if (item.missing_in?.length) {
    parts.push(
      `O QSO não aparece no log completo de ${item.missing_in.map(providerName).join(', ')}, mas existe em ${(item.sources || []).map(providerName).join(', ') || 'outra fonte'}.`,
    )
  }
  if (item.difference_fields?.length) {
    parts.push(
      `As fontes discordam em ${item.difference_fields.join(', ')}. Os campos destacados mostram o valor de cada uma.`,
    )
  }
  if (kindsOf(item).includes('DUPLICATE')) {
    parts.push(
      'Há mais de um registro para o mesmo contato. Confira hora, banda e modo antes de excluir qualquer um.',
    )
  }
  return parts.join(' ')
}

function QueueDetail({ item, onOpenIntegrity }) {
  const detail = useQuery({
    queryKey: ['qso', item.logical_id],
    queryFn: () =>
      api('/api/product/log/' + encodeURIComponent(item.logical_id)),
  })
  const { providers, rows } = useMemo(
    () => comparisonRows(detail.data, item),
    [detail.data, item],
  )
  return (
    <section className="u-rec-detail" aria-label={'Detalhe de ' + item.call}>
      <header>
        <div className="u-badges">
          {kindsOf(item).map((k) => (
            <span key={k} className={'u-chip ' + KIND_TONE[k]}>
              {KIND_LABEL[k] || k}
            </span>
          ))}
          {item.severity === 'HIGH' && <Badge tone="danger">alta</Badge>}
        </div>
        <h2 className="u-mono">{item.call}</h2>
        <p>
          {item.band} · {item.mode} · {item.date} {item.time?.slice(0, 5)} UTC
        </p>
      </header>
      <p className="u-rec-why">{explain(item)}</p>
      {detail.isError && <Notice tone="error">{detail.error.message}</Notice>}
      {detail.isPending && (
        <SkeletonRows rows={6} label="Carregando registros" />
      )}
      {detail.data && (
        <div className="u-rec-compare" role="region" aria-label="Comparação">
          <table>
            <thead>
              <tr>
                <th scope="col">Campo</th>
                {providers.map((p) => (
                  <th key={p} scope="col">
                    {providerName(p)}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {rows.map((r) => (
                <tr key={r.key} className={r.differs ? 'differs' : ''}>
                  <th scope="row">{r.label}</th>
                  {r.values.map((v, i) => (
                    <td
                      key={providers[i]}
                      className={v === null ? 'missing u-mono' : 'u-mono'}
                    >
                      {v === null ? 'ausente' : displayValue(r.key, v)}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      <footer>
        <Button onClick={onOpenIntegrity}>Resolver com prévia</Button>
        <span className="u-muted">
          Correções e exclusões passam por prévia, confirmação e verificação na
          aba Integridade.
        </span>
      </footer>
    </section>
  )
}

const PAGE_SIZE = 100

export function queueQuery(kind, search, offset) {
  const p = new URLSearchParams({
    limit: String(PAGE_SIZE),
    offset: String(offset),
  })
  if (kind !== 'ALL') p.set('kind', kind)
  if (search) p.set('q', search)
  return p.toString()
}

function useDebounced(value, delay = 200) {
  const [debounced, setDebounced] = useState(value)
  useEffect(() => {
    const t = setTimeout(() => setDebounced(value), delay)
    return () => clearTimeout(t)
  }, [value, delay])
  return debounced
}

function Queue({ issues, onRefresh, onOpenIntegrity }) {
  const [kind, setKind] = useState('ALL')
  const [search, setSearch] = useState('')
  const [selectedId, setSelectedId] = useState(null)
  const counts = issues?.counts || {}
  const term = useDebounced(search.trim())
  // The server filters the whole log, so a rare kind is never hidden behind
  // the most recent cases.
  const queue = useInfiniteQuery({
    queryKey: ['issues', kind, term],
    queryFn: ({ pageParam }) =>
      api('/api/product/issues?' + queueQuery(kind, term, pageParam)),
    initialPageParam: 0,
    getNextPageParam: (last) => {
      const next = (last?.offset || 0) + (last?.items?.length || 0)
      return last?.items?.length && next < last.filtered_total
        ? next
        : undefined
    },
  })
  const visible = useMemo(
    () => (queue.data?.pages || []).flatMap((p) => p?.items || []),
    [queue.data],
  )
  const found = queue.data?.pages?.[0]?.filtered_total || 0
  const selected =
    visible.find((x) => x.logical_id === selectedId) || visible[0] || null

  useEffect(() => {
    function onKey(e) {
      if (e.target.closest?.('input, textarea, select, [role=dialog]')) return
      if (!['j', 'k', 'ArrowDown', 'ArrowUp'].includes(e.key)) return
      if (!visible.length) return
      e.preventDefault()
      const at = Math.max(0, visible.indexOf(selected))
      const step = e.key === 'j' || e.key === 'ArrowDown' ? 1 : -1
      const next = visible[Math.min(visible.length - 1, Math.max(0, at + step))]
      setSelectedId(next.logical_id)
      document
        .getElementById('rec-' + next.logical_id)
        ?.scrollIntoView?.({ block: 'nearest' })
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [visible, selected])

  const total = {
    ALL: issues?.total,
    MISSING: counts.missing,
    DIFFERENCE: counts.differences,
    DUPLICATE: counts.duplicates,
  }
  return (
    <>
      <div className="u-rec-toolbar">
        <div className="u-chips" role="tablist" aria-label="Tipo">
          {KINDS.map(([id, label]) => (
            <button
              key={id}
              role="tab"
              aria-selected={kind === id}
              className={kind === id ? 'active' : ''}
              onClick={() => setKind(id)}
            >
              {label} <b>{fmt(total[id])}</b>
            </button>
          ))}
        </div>
        <input
          type="search"
          placeholder="Filtrar indicativo"
          aria-label="Filtrar indicativo"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        <Button kind="secondary" onClick={onRefresh}>
          Recalcular
        </Button>
      </div>
      {counts.informational > 0 && (
        <Notice>
          {fmt(counts.informational)} diferença(s) somente informativa(s) de
          nome, QTH ou comentário ficaram fora da fila.
        </Notice>
      )}
      {queue.isError && <Notice tone="error">{queue.error.message}</Notice>}
      {queue.isPending && <SkeletonRows rows={8} label="Carregando a fila" />}
      {queue.isSuccess && !visible.length && (
        <Empty
          title={issues?.total ? 'Nenhum caso neste filtro' : 'Fila limpa'}
        >
          {issues?.total
            ? 'Troque o tipo ou limpe a busca para ver os outros casos.'
            : 'Seus logbooks estão de acordo.'}
        </Empty>
      )}
      {visible.length > 0 && (
        <div className="u-rec">
          <ul className="u-rec-list" aria-label="Fila de conciliação">
            {visible.map((x) => (
              <li key={x.logical_id}>
                <button
                  id={'rec-' + x.logical_id}
                  className={selected === x ? 'active' : ''}
                  aria-current={selected === x ? 'true' : undefined}
                  onClick={() => setSelectedId(x.logical_id)}
                >
                  <span
                    className={'u-status-dot ' + KIND_TONE[kindsOf(x)[0]]}
                  />
                  <span>
                    <b className="u-mono">{x.call}</b>
                    <small>
                      {x.band} · {x.mode} · {x.message}
                    </small>
                  </span>
                  <em>{KIND_LABEL[kindsOf(x)[0]]}</em>
                </button>
              </li>
            ))}
            <li className="u-more">
              <span>
                {fmt(visible.length)} de {fmt(found)}
              </span>
              {queue.hasNextPage && (
                <Button
                  kind="secondary"
                  small
                  disabled={queue.isFetchingNextPage}
                  onClick={() => queue.fetchNextPage()}
                >
                  {queue.isFetchingNextPage ? 'Carregando…' : 'Mostrar mais'}
                </Button>
              )}
            </li>
          </ul>
          {selected && (
            <QueueDetail
              key={selected.logical_id}
              item={selected}
              onOpenIntegrity={onOpenIntegrity}
            />
          )}
        </div>
      )}
    </>
  )
}

export function ReconcilePage({ tab, issues, onRefresh, navigate }) {
  return (
    <>
      <PageHead
        eyebrow="CONCILIAÇÃO"
        title="Uma fila para tudo que precisa de atenção."
        subtitle="Faltantes, divergências e duplicados em um só lugar. Nada é gravado sem prévia."
      />
      <div className="u-tabs" role="tablist" aria-label="Conciliação">
        <button
          role="tab"
          aria-selected={tab === 'queue'}
          className={tab === 'queue' ? 'active' : ''}
          onClick={() => navigate('inbox')}
        >
          Fila <b>{fmt(issues?.total || 0)}</b>
        </button>
        <button
          role="tab"
          aria-selected={tab === 'integrity'}
          className={tab === 'integrity' ? 'active' : ''}
          onClick={() => navigate('integrity')}
        >
          Integridade
        </button>
      </div>
      {tab === 'integrity' ? (
        <IntegrityPage embedded reviewQsos={issues?.total} />
      ) : (
        <Queue
          issues={issues}
          onRefresh={onRefresh}
          onOpenIntegrity={() => navigate('integrity')}
        />
      )}
    </>
  )
}
