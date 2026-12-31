import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Button, Empty, Notice } from './ui.jsx'
import { EditQso } from './EditQso.jsx'
import { QsoDrawer, suggestedEdit } from './QsoDrawer.jsx'
import { SkeletonRows } from './Skeleton.tsx'
import { api } from '../lib/api.ts'
import { fieldLabel } from '../lib/causes.ts'
import { fmt, providerName } from '../lib/format.ts'
import { relativeTime, toast } from '../lib/toast.ts'
import './checks.css'

const PAGE = 50

export const PERIODS = [
  [7, '7 dias'],
  [30, '30 dias'],
  [90, '90 dias'],
  [0, 'Log inteiro'],
]

const KINDS = [
  ['wrong', 'Não combinam'],
  ['empty', 'Falta o estado'],
]

function Accepted({ batches, busy, onUndo }) {
  if (!batches?.length) return null
  return (
    <details className="u-kept">
      <summary>Conferidos e certos: {fmt(batches.length)} decisão(ões)</summary>
      <ul>
        {batches.map((b) => (
          <li key={b.batch}>
            <span>
              <b className="u-mono">
                {b.calls.slice(0, 6).join(', ')}
                {b.calls.length > 6 && '…'}
              </b>
              <small>
                {b.fields.map(fieldLabel).join(', ')},{' '}
                {relativeTime(b.created_at)}
              </small>
            </span>
            <Button
              kind="secondary"
              small
              disabled={busy}
              onClick={() => onUndo(b.batch)}
            >
              Desfazer
            </Button>
          </li>
        ))}
      </ul>
    </details>
  )
}

function CheckTable({ items, busy, onOpen, onFix, onAccept }) {
  return (
    <div className="u-master-table u-checks" tabIndex={0}>
      <table>
        <thead>
          <tr>
            {['QSO', 'Campo', 'Está', 'Sugestão', 'Por quê', ''].map((h) => (
              <th key={h} scope="col">
                {h || <span className="u-sr">Ação</span>}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {items.flatMap((x) =>
            x.findings.map((f, i) => (
              <tr key={x.logical_id + f.field}>
                <td>
                  {i === 0 && (
                    <>
                      <button
                        className="u-logx-call"
                        onClick={() => onOpen(x.logical_id)}
                      >
                        {x.call}
                      </button>
                      <small>
                        {x.date} {x.time?.slice(0, 5)} · {x.band} · {x.mode}
                        {x.provider !== 'QRZ' &&
                          ` · só no ${providerName(x.provider)}`}
                      </small>
                    </>
                  )}
                </td>
                <td>{fieldLabel(f.field)}</td>
                <td className="u-mono differs">{f.value || 'vazio'}</td>
                <td className="u-mono">{f.suggestion || '—'}</td>
                <td>{f.reason}</td>
                <td>
                  {i === 0 && (
                    <div className="u-checks-actions">
                      {Object.keys(suggestedEdit(x.findings)).length > 0 && (
                        <Button
                          small
                          aria-label={`Corrigir: ${x.call}`}
                          onClick={() => onFix(x)}
                        >
                          Corrigir…
                        </Button>
                      )}
                      <Button
                        kind="secondary"
                        small
                        disabled={busy}
                        aria-label={`Está certo: ${x.call}`}
                        onClick={() => onAccept(x)}
                      >
                        Está certo
                      </Button>
                    </div>
                  )}
                </td>
              </tr>
            )),
          )}
        </tbody>
      </table>
    </div>
  )
}

// New QSOs whose country, state, grid, zone or IOTA does not fit the callsign.
// It only reads: "Está certo" is a local decision about that station.
export function NewQsoChecks({ onRefresh }) {
  const client = useQueryClient()
  const [days, setDays] = useState(30)
  const [kind, setKind] = useState('wrong')
  const [limit, setLimit] = useState(PAGE)
  const [open, setOpen] = useState(null)
  const [fix, setFix] = useState(null)
  const [busy, setBusy] = useState(false)
  const checks = useQuery({
    queryKey: ['checks', days],
    queryFn: () => api('/api/product/checks?days=' + days),
  })
  const data = checks.data
  const items = (data?.items || []).filter((x) => x.kind === kind)
  const visible = items.slice(0, limit)
  const at = visible.findIndex((x) => x.logical_id === open)

  function refresh() {
    client.invalidateQueries({ queryKey: ['checks'] })
    client.invalidateQueries({ queryKey: ['qso'] })
    return onRefresh?.()
  }
  async function send(path, body, message) {
    setBusy(true)
    try {
      toast(
        message(
          await api(path, { method: 'POST', body: JSON.stringify(body) }),
        ),
      )
      await refresh()
    } catch (e) {
      toast('Erro: ' + e.message)
    } finally {
      setBusy(false)
    }
  }
  const accept = (x) =>
    send(
      '/api/product/checks/accept',
      { logical_ids: [x.logical_id] },
      () => `${x.call}: não aviso mais sobre esse valor.`,
    )
  const undo = (batch) =>
    send(
      `/api/product/checks/accepted/${encodeURIComponent(batch)}/undo`,
      {},
      (r) => `${fmt(r.restored)} aviso(s) de volta.`,
    )

  return (
    <>
      <div className="u-rec-toolbar">
        <div className="u-chips" role="group" aria-label="Tipo de aviso">
          {KINDS.map(([id, label]) => (
            <button
              key={id}
              aria-pressed={kind === id}
              className={kind === id ? 'active' : ''}
              onClick={() => {
                setKind(id)
                setLimit(PAGE)
              }}
            >
              {label} <b>{data ? fmt(data[id]) : '…'}</b>
            </button>
          ))}
        </div>
        <div className="u-chips" role="group" aria-label="Período">
          {PERIODS.map(([id, label]) => (
            <button
              key={id}
              aria-pressed={days === id}
              className={days === id ? 'active' : ''}
              onClick={() => {
                setDays(id)
                setLimit(PAGE)
              }}
            >
              {label}
            </button>
          ))}
        </div>
      </div>
      <p className="u-muted">
        {data && `${fmt(data.checked)} QSO(s) conferidos. `}
        Nada é gravado sem a sua confirmação. O país se corrige no site do QRZ.
        &quot;Está certo&quot; vale para a estação: os próximos QSOs dela com o
        mesmo valor não avisam de novo.
      </p>
      {data && !data.lotw && (
        <Notice>
          Sem o LoTW, a conferência do grid fora dos Estados Unidos fica
          limitada. Atualize o LoTW em Fontes.
        </Notice>
      )}
      <Accepted batches={data?.accepted} busy={busy} onUndo={undo} />
      {checks.isError && <Notice tone="error">{checks.error.message}</Notice>}
      {checks.isPending && <SkeletonRows rows={6} label="Conferindo os QSOs" />}
      {data && !items.length && (
        <Empty
          title={
            kind === 'wrong' ? 'Tudo combina' : 'Nenhum estado para preencher'
          }
        >
          {kind === 'wrong'
            ? 'País, estado, grid, zonas e IOTA combinam com os indicativos deste período.'
            : 'Nos países em que o estado conta, não falta nenhum que o app saiba sugerir.'}
        </Empty>
      )}
      {visible.length > 0 && (
        <>
          <CheckTable
            items={visible}
            busy={busy}
            onOpen={setOpen}
            onFix={setFix}
            onAccept={accept}
          />
          {items.length > visible.length && (
            <div className="u-more">
              <span>
                {fmt(visible.length)} de {fmt(items.length)}
              </span>
              <Button
                kind="secondary"
                small
                onClick={() => setLimit(limit + PAGE)}
              >
                Mostrar mais
              </Button>
            </div>
          )}
        </>
      )}
      {fix && (
        <EditQso
          logicalId={fix.logical_id}
          initial={suggestedEdit(fix.findings)}
          onClose={() => setFix(null)}
          onDone={refresh}
        />
      )}
      {open && (
        <QsoDrawer
          logicalId={open}
          onClose={() => setOpen(null)}
          onPrev={at > 0 ? () => setOpen(visible[at - 1].logical_id) : null}
          onNext={
            at >= 0 && at < visible.length - 1
              ? () => setOpen(visible[at + 1].logical_id)
              : null
          }
          onChanged={refresh}
        />
      )}
    </>
  )
}
