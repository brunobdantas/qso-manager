import React, { useEffect, useMemo, useState } from 'react'
import { useInfiniteQuery, useQuery } from '@tanstack/react-query'
import { Badge, Button, Empty, Notice, PageHead } from '../components/ui.jsx'
import { api } from '../lib/api.ts'
import { fmt, providerName } from '../lib/format.ts'
import { causeTitle, fieldLabel } from '../lib/causes.ts'
import { comparisonRows, displayValue } from '../lib/compare.js'
import { routeParams } from '../lib/route.ts'
import { QsoDrawer } from '../components/QsoDrawer.jsx'
import { ReviewGroups, useKeepIssues } from '../components/ReviewGroups.jsx'
import { NewQsoChecks } from '../components/NewQsoChecks.jsx'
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

export function kindsOf(item) {
  return item.types || [item.type]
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
      `As fontes discordam em ${item.difference_fields.map(fieldLabel).join(', ')}. Os campos destacados mostram o valor de cada uma.`,
    )
  }
  if (kindsOf(item).includes('DUPLICATE')) {
    parts.push(
      'Há mais de um registro para o mesmo contato. Confira hora, banda e modo antes de excluir qualquer um.',
    )
  }
  return parts.join(' ')
}

function QueueDetail({ item, onOpenIntegrity, onOpenQso, onRefresh }) {
  const actions = useKeepIssues(onRefresh)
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
        <Button
          disabled={actions.busy}
          onClick={() => actions.keep({ logical_ids: [item.logical_id] }, 1)}
        >
          {item.changes?.length
            ? 'Manter o QRZ e tirar da fila'
            : 'Deixar como está e tirar da fila'}
        </Button>
        <Button kind="secondary" onClick={onOpenQso}>
          Abrir o QSO
        </Button>
        <Button kind="secondary" onClick={onOpenIntegrity}>
          Resolver com prévia
        </Button>
        <span className="u-muted">
          Correções e exclusões passam por prévia, confirmação e verificação na
          aba Integridade.
        </span>
      </footer>
    </section>
  )
}

const PAGE_SIZE = 100

export function queueQuery(kind, search, offset, cause = '') {
  const p = new URLSearchParams({
    limit: String(PAGE_SIZE),
    offset: String(offset),
  })
  if (kind !== 'ALL') p.set('kind', kind)
  if (search) p.set('q', search)
  if (cause) p.set('cause', cause)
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

function Queue({ issues, cause, onClearCause, onRefresh, onOpenIntegrity }) {
  const [open, setOpen] = useState(null)
  const [kind, setKind] = useState('ALL')
  const [search, setSearch] = useState('')
  const [selectedId, setSelectedId] = useState(null)
  const counts = issues?.counts || {}
  const term = useDebounced(search.trim())
  // The server filters the whole log, so a rare kind is never hidden behind
  // the most recent cases.
  const queue = useInfiniteQuery({
    queryKey: ['issues', kind, term, cause],
    queryFn: ({ pageParam }) =>
      api('/api/product/issues?' + queueQuery(kind, term, pageParam, cause)),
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
      {cause && (
        <p className="u-rec-cause">
          Só o motivo <b>{causeTitle(cause)}</b>.{' '}
          <button className="u-link" onClick={onClearCause}>
            Ver todos
          </button>
        </p>
      )}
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
              onOpenQso={() => setOpen(selected.logical_id)}
              onRefresh={onRefresh}
            />
          )}
        </div>
      )}
      {open && (
        <QsoDrawer
          logicalId={open}
          onClose={() => setOpen(null)}
          onChanged={onRefresh}
        />
      )}
    </>
  )
}

export function ReconcilePage({ tab, issues, checks, onRefresh, navigate }) {
  // #/inbox/qsos opens the list; #/inbox/novos the check of new QSOs; #/inbox/<cause> opens that group.
  const [param] = useState(() => decodeURIComponent(routeParams()[0] || ''))
  const [mode, setMode] = useState(
    { qsos: 'qsos', novos: 'new' }[param] || 'groups',
  )
  const [cause, setCause] = useState('')
  function show(next, only = '') {
    setMode(next)
    setCause(only)
    navigate('inbox')
  }
  return (
    <>
      <PageHead
        eyebrow="CONCILIAÇÃO"
        title="Uma fila para tudo que precisa de atenção."
        subtitle="Faltantes, divergências e duplicados em um só lugar. Nada é gravado sem prévia."
      />
      <div className="u-tabs" role="tablist" aria-label="Conciliação">
        {[
          ['groups', 'Por motivo', issues?.groups?.length],
          ['qsos', 'QSO por QSO', issues?.total],
          ['new', 'QSOs novos', checks?.wrong],
        ].map(([id, label, n]) => (
          <button
            key={id}
            role="tab"
            aria-selected={tab === 'queue' && mode === id}
            className={tab === 'queue' && mode === id ? 'active' : ''}
            onClick={() => show(id)}
          >
            {label} <b>{fmt(n)}</b>
          </button>
        ))}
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
      ) : mode === 'new' ? (
        <NewQsoChecks onRefresh={onRefresh} />
      ) : mode === 'groups' ? (
        <ReviewGroups
          issues={issues}
          initial={param}
          onRefresh={onRefresh}
          onOneByOne={(only) => show('qsos', only)}
        />
      ) : (
        <Queue
          issues={issues}
          cause={cause}
          onClearCause={() => setCause('')}
          onRefresh={onRefresh}
          onOpenIntegrity={() => navigate('integrity')}
        />
      )}
    </>
  )
}
