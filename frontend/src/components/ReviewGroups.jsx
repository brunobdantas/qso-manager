import React, { useState } from 'react'
import {
  useInfiniteQuery,
  useQuery,
  useQueryClient,
} from '@tanstack/react-query'
import { Button, Empty, Notice } from './ui.jsx'
import { AlignWrl } from './AlignWrl.jsx'
import { EditHistory } from './EditHistory.jsx'
import { QsoDrawer } from './QsoDrawer.jsx'
import { SkeletonRows } from './Skeleton.tsx'
import { api } from '../lib/api.ts'
import { causeHint, causeTitle, fieldLabel } from '../lib/causes.ts'
import { fmt, providerName } from '../lib/format.ts'
import { relativeTime, toast } from '../lib/toast.ts'

const PAGE = 50

// Takes QSOs out of the queue on this computer only. `expected` is what the
// user saw: the server refuses the decision when the queue changed since.
export function useKeepIssues(onRefresh) {
  const client = useQueryClient()
  const [busy, setBusy] = useState(false)
  async function send(path, body, done) {
    setBusy(true)
    try {
      const result = await api(path, {
        method: 'POST',
        body: JSON.stringify(body || {}),
      })
      toast(done(result))
      client.invalidateQueries({ queryKey: ['issues'] })
      client.invalidateQueries({ queryKey: ['kept'] })
      client.invalidateQueries({ queryKey: ['qso'] })
      await onRefresh?.()
      return true
    } catch (e) {
      toast('Erro: ' + e.message)
      return false
    } finally {
      setBusy(false)
    }
  }
  return {
    busy,
    keep: (selection, expected) =>
      send(
        '/api/product/issues/keep',
        { ...selection, expected },
        (r) =>
          `${fmt(r.kept)} QSO(s) fora da fila. Dá para desfazer em Conciliação.`,
      ),
    undo: (batch) =>
      send(
        `/api/product/issues/kept/${encodeURIComponent(batch)}/undo`,
        null,
        (r) => `${fmt(r.restored)} QSO(s) voltaram para a fila.`,
      ),
  }
}

function Kept({ actions }) {
  const kept = useQuery({
    queryKey: ['kept'],
    queryFn: () => api('/api/product/issues/kept'),
  })
  const batches = kept.data?.batches || []
  if (!batches.length) return null
  return (
    <details className="u-kept">
      <summary>
        Fora da fila por decisão sua:{' '}
        {fmt(batches.reduce((n, b) => n + b.total, 0))} QSO(s)
      </summary>
      <ul>
        {batches.map((b) => (
          <li key={b.batch}>
            <span>
              <b>{causeTitle(b.cause)}</b>
              <small>
                {fmt(b.total)} QSO(s), {relativeTime(b.created_at)}:{' '}
                {b.calls.join(', ')}
                {b.total > b.calls.length && '…'}
              </small>
            </span>
            <Button
              kind="secondary"
              small
              disabled={actions.busy}
              onClick={() => actions.undo(b.batch)}
            >
              Desfazer
            </Button>
          </li>
        ))}
      </ul>
    </details>
  )
}

function GroupTable({ group, items, onOpen }) {
  const presence = group.cause === 'presence' || group.cause === 'duplicate'
  const columns = group.providers.filter((p) => p !== 'QRZ')
  const call = (x) => (
    <button className="u-logx-call" onClick={() => onOpen(x.logical_id)}>
      {x.call}
    </button>
  )
  return (
    <div className="u-master-table" tabIndex={0}>
      <table>
        <thead>
          <tr>
            {[
              'Indicativo',
              'Data',
              ...(presence
                ? ['Banda', 'Modo', 'Existe em', 'Falta em']
                : ['Campo', 'QRZ', ...columns.map(providerName)]),
            ].map((h) => (
              <th key={h} scope="col">
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.flatMap((x) =>
            presence || !x.changes.length
              ? [
                  <tr key={x.logical_id}>
                    <td>{call(x)}</td>
                    <td>
                      {x.date} {x.time?.slice(0, 5)}
                    </td>
                    {presence ? (
                      <>
                        <td>{x.band}</td>
                        <td>{x.mode}</td>
                        <td>{x.sources.map(providerName).join(', ')}</td>
                        <td>
                          {x.missing_in.map(providerName).join(', ') || '—'}
                        </td>
                      </>
                    ) : (
                      <td colSpan={2 + columns.length}>{x.message}</td>
                    )}
                  </tr>,
                ]
              : x.changes.map((c, i) => (
                  <tr key={x.logical_id + c.field}>
                    <td>{i === 0 && call(x)}</td>
                    <td>
                      {i === 0 && (
                        <>
                          {x.date} {x.time?.slice(0, 5)}
                        </>
                      )}
                    </td>
                    <td>{fieldLabel(c.field)}</td>
                    <td className="u-mono">{c.qrz || '—'}</td>
                    {columns.map((p) => (
                      <td key={p} className="u-mono differs">
                        {c.others[p] || ''}
                      </td>
                    ))}
                  </tr>
                )),
          )}
        </tbody>
      </table>
    </div>
  )
}

function GroupDetail({ group, actions, onOneByOne, onRefresh }) {
  const [open, setOpen] = useState(null)
  const list = useInfiniteQuery({
    queryKey: ['issues', 'cause', group.cause],
    queryFn: ({ pageParam }) =>
      api(
        `/api/product/issues?limit=${PAGE}&offset=${pageParam}&cause=${encodeURIComponent(group.cause)}`,
      ),
    initialPageParam: 0,
    getNextPageParam: (last) => {
      const next = last.offset + last.items.length
      return last.items.length && next < last.filtered_total ? next : undefined
    },
  })
  const items = (list.data?.pages || []).flatMap((p) => p.items)
  const at = items.findIndex((x) => x.logical_id === open)
  return (
    <section
      className="u-rec-detail"
      aria-label={'Motivo: ' + causeTitle(group.cause)}
    >
      <header>
        <h2>{causeTitle(group.cause)}</h2>
        <p>
          {fmt(group.total)} QSO(s). {causeHint(group.cause)}
        </p>
      </header>
      <footer>
        <Button
          kind={group.cause === 'grid_invalid' ? 'secondary' : undefined}
          disabled={actions.busy}
          onClick={() => actions.keep({ cause: group.cause }, group.total)}
        >
          {group.cause === 'presence' || group.cause === 'duplicate'
            ? 'Deixar como está e tirar da fila'
            : 'Manter o QRZ e tirar da fila'}
        </Button>
        <Button kind="secondary" onClick={() => onOneByOne(group.cause)}>
          Decidir um a um
        </Button>
        <span className="u-muted">
          Tirar da fila não altera nenhum logbook e pode ser desfeito. O QSO
          volta se os dados mudarem.
        </span>
      </footer>
      {list.isError && <Notice tone="error">{list.error.message}</Notice>}
      {list.isPending && <SkeletonRows rows={6} label="Carregando QSOs" />}
      {items.length > 0 && (
        <>
          <GroupTable group={group} items={items} onOpen={setOpen} />
          <div className="u-more">
            <span>
              {fmt(items.length)} de {fmt(list.data.pages[0].filtered_total)}
            </span>
            {list.hasNextPage && (
              <Button
                kind="secondary"
                small
                disabled={list.isFetchingNextPage}
                onClick={() => list.fetchNextPage()}
              >
                {list.isFetchingNextPage ? 'Carregando…' : 'Mostrar mais'}
              </Button>
            )}
          </div>
        </>
      )}
      {open && (
        <QsoDrawer
          logicalId={open}
          onClose={() => setOpen(null)}
          onPrev={at > 0 ? () => setOpen(items[at - 1].logical_id) : null}
          onNext={
            at >= 0 && at < items.length - 1
              ? () => setOpen(items[at + 1].logical_id)
              : null
          }
          onChanged={onRefresh}
        />
      )}
    </section>
  )
}

// The queue by cause: thousands of QSOs usually come down to a few reasons.
export function ReviewGroups({ issues, initial, onRefresh, onOneByOne }) {
  const groups = issues?.groups || []
  const [cause, setCause] = useState(initial)
  const [aligning, setAligning] = useState(false)
  const actions = useKeepIssues(onRefresh)
  const selected = groups.find((g) => g.cause === cause) || groups[0]
  return (
    <>
      <div className="u-rec-toolbar">
        <p className="u-muted">
          {groups.length > 0 &&
            `${fmt(issues.total)} QSO(s) para revisar, em ${groups.length} ${groups.length === 1 ? 'motivo' : 'motivos'}.`}
        </p>
        <div className="u-badges">
          <Button kind="secondary" onClick={() => setAligning(true)}>
            Alinhar o WRL com o QRZ…
          </Button>
          <Button kind="secondary" onClick={onRefresh}>
            Recalcular
          </Button>
        </div>
      </div>
      {aligning && (
        <AlignWrl onClose={() => setAligning(false)} onChanged={onRefresh} />
      )}
      <Kept actions={actions} />
      <EditHistory onChanged={onRefresh} />
      {!selected ? (
        <Empty title="Fila limpa">
          {issues?.counts?.kept
            ? 'O que restou ficou fora da fila por decisão sua.'
            : 'Seus logbooks estão de acordo.'}
        </Empty>
      ) : (
        <div className="u-rec">
          <ul className="u-rec-list u-causes" aria-label="Motivos">
            {groups.map((g) => (
              <li key={g.cause}>
                <button
                  className={g === selected ? 'active' : ''}
                  aria-current={g === selected ? 'true' : undefined}
                  onClick={() => setCause(g.cause)}
                >
                  <b className="u-mono">{fmt(g.total)}</b>
                  <span>
                    <strong>{causeTitle(g.cause)}</strong>
                    <small>{g.calls.join(', ')}</small>
                  </span>
                </button>
              </li>
            ))}
          </ul>
          <GroupDetail
            key={selected.cause}
            group={selected}
            actions={actions}
            onOneByOne={onOneByOne}
            onRefresh={onRefresh}
          />
        </div>
      )}
    </>
  )
}
