import React, { useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { ChevronDown, ChevronUp, PencilLine } from 'lucide-react'
import { Badge, Button, Notice } from './ui.jsx'
import { BulkActionDialog } from './BulkActionDialog.jsx'
import { EditHistory } from './EditHistory.jsx'
import { EDIT_FIELDS, EditQso } from './EditQso.jsx'
import { api } from '../lib/api.ts'
import { causeTitle, fieldLabel } from '../lib/causes.ts'
import { comparisonRows, displayValue } from '../lib/compare.js'
import { providerName } from '../lib/format.ts'
import { toast } from '../lib/toast.ts'
import { useDialog } from '../lib/useDialog.js'
import { Skeleton, SkeletonRows } from './Skeleton.tsx'

const day = (v) => {
  const d = String(v || '').replace(/-/g, '')
  return /^\d{8}$/.test(d)
    ? `${d.slice(6)}/${d.slice(4, 6)}/${d.slice(0, 4)}`
    : ''
}

function Confirmations({ items }) {
  if (!items?.length)
    return <p className="u-muted">O QSO não está no QRZ, que é a referência.</p>
  return (
    <div className="u-badges">
      {items.map((c) => (
        <Badge key={c.service} tone={c.confirmed ? 'ok' : 'neutral'}>
          {c.service}:{' '}
          {c.confirmed
            ? day(c.date)
              ? 'confirmado em ' + day(c.date)
              : 'confirmado'
            : 'ainda não'}
        </Badge>
      ))}
    </div>
  )
}

function Comparison({ data }) {
  const flagged = data.difference_fields || []
  const [all, setAll] = useState(false)
  const showAll = all || !flagged.length
  const { providers, rows } = comparisonRows(data, data)
  const visible = showAll ? rows : rows.filter((r) => r.differs)
  return (
    <>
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
            {visible.map((r) => (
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
      {flagged.length > 0 && (
        <p className="u-muted">
          {all
            ? 'Os campos que diferem estão destacados. '
            : 'Só aparecem os campos que diferem. '}
          <button className="u-link" onClick={() => setAll(!all)}>
            {all ? 'Mostrar só as diferenças' : 'Mostrar todos'}
          </button>
        </p>
      )}
    </>
  )
}

function Master({ master }) {
  if (!master.included)
    return (
      <p>
        O QSO não está no QRZ. Ele só entra no Master se estiver confirmado no
        LoTW.
      </p>
    )
  if (!master.adjustments?.length)
    return (
      <p>
        {master.adjustments
          ? 'Incluído, com os valores do QRZ.'
          : 'Incluído, porque está no QRZ.'}
      </p>
    )
  return (
    <>
      <p>Incluído, com estes ajustes:</p>
      <ul className="u-master-adjust">
        {master.adjustments.map((a, i) => (
          <li key={i}>
            <b>
              {fieldLabel(a.field)}: {a.resolution || 'omitido'}
            </b>
            <small>{a.reason}</small>
          </li>
        ))}
      </ul>
    </>
  )
}

function RawRecords({ records }) {
  return (
    <details className="u-raw-details">
      <summary>Ver todos os campos brutos por fonte</summary>
      <div className="u-records">
        {Object.entries(records || {}).map(([provider, payload]) => (
          <section key={provider}>
            <header>
              <Badge tone={provider === 'QRZ' ? 'truth' : 'neutral'}>
                {providerName(provider)}
              </Badge>
              <span>{Object.keys(payload.record || {}).length} campos</span>
            </header>
            <div>
              {Object.entries(payload.record || {})
                .sort(([a], [b]) => a.localeCompare(b))
                .map(([k, v]) => (
                  <p key={k}>
                    <span>{k}</span>
                    <code>{String(v)}</code>
                  </p>
                ))}
            </div>
          </section>
        ))}
      </div>
    </details>
  )
}

function reviewText(review) {
  const parts = []
  if (review.missing_in.length)
    parts.push(`Falta em ${review.missing_in.map(providerName).join(', ')}.`)
  if (review.changes.length)
    parts.push(
      `Difere em ${review.changes.map((c) => fieldLabel(c.field)).join(', ')}.`,
    )
  if (review.types.includes('DUPLICATE'))
    parts.push('Há mais de um registro para o mesmo contato.')
  return parts.join(' ') || review.message
}

// Fixes one logbook can take: the QRZ value, where the source accepts edits.
export function fixesOf(review, capabilities) {
  return (review?.changes || []).flatMap((c) =>
    c.qrz
      ? Object.keys(c.others)
          .filter(
            (p) =>
              capabilities?.[p]?.update &&
              capabilities[p].update_fields?.includes(c.field),
          )
          .map((target) => ({ target, field: c.field, value: c.qrz }))
      : [],
  )
}

// What the edit screen can take from the check: it does not change the country,
// and an empty text there would clear the field.
export function suggestedEdit(findings) {
  return Object.fromEntries(
    (findings || [])
      .filter(
        (f) => f.suggestion && !f.accepted && EDIT_FIELDS.includes(f.field),
      )
      .map((f) => [f.field, f.suggestion]),
  )
}

function Checks({ items, onFix }) {
  const initial = suggestedEdit(items)
  return (
    <section>
      <h3>Conferência com o indicativo</h3>
      <ul className="u-master-adjust">
        {items.map((f) => (
          <li key={f.field}>
            <b>
              {fieldLabel(f.field)}: {f.value || 'vazio'}
              {f.suggestion && ` → ${f.suggestion}`}
            </b>
            <small>
              {f.reason}
              {f.field === 'COUNTRY' && ' O país se corrige no site do QRZ.'}
              {f.accepted && ' Você já marcou como certo.'}
            </small>
          </li>
        ))}
      </ul>
      {Object.keys(initial).length > 0 && (
        <div className="u-qso-actions">
          <Button small onClick={() => onFix(initial)}>
            Corrigir com estes valores…
          </Button>
        </div>
      )}
    </section>
  )
}

export function QsoDrawer({ logicalId, onClose, onPrev, onNext, onChanged }) {
  const client = useQueryClient()
  const [edit, setEdit] = useState(null)
  const [bulk, setBulk] = useState(null)
  const [busy, setBusy] = useState(false)
  const dialog = useDialog(onClose, { suspended: !!edit || !!bulk })
  const qso = useQuery({
    queryKey: ['qso', logicalId],
    queryFn: () => api('/api/product/log/' + encodeURIComponent(logicalId)),
  })
  const options = useQuery({
    queryKey: ['workspace-options'],
    queryFn: () => api('/api/qso-manager/options'),
  })
  const data = qso.data
  const review = data?.review
  const fixes = fixesOf(review, options.data?.capability_matrix)

  function changed() {
    for (const key of ['qso', 'issues', 'kept', 'log', 'checks'])
      client.invalidateQueries({ queryKey: [key] })
    onChanged?.()
  }
  async function keep() {
    setBusy(true)
    try {
      await api('/api/product/issues/keep', {
        method: 'POST',
        body: JSON.stringify({ logical_ids: [logicalId], expected: 1 }),
      })
      toast(`${data.call} fora da fila. Dá para desfazer em Conciliação.`)
      changed()
    } catch (e) {
      toast('Erro: ' + e.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <>
      <div
        className="u-drawer-bg"
        onMouseDown={(e) => e.target === e.currentTarget && onClose()}
      >
        <aside className="u-drawer" aria-label="Detalhe do QSO" {...dialog}>
          <div className="u-drawer-head">
            <div>
              <small>DETALHE DO QSO</small>
              <h2 className="u-mono">
                {data?.call || <Skeleton width={140} height={26} />}
              </h2>
              {data && (
                <p>
                  {[
                    `${data.date} ${data.time?.slice(0, 5)} UTC`,
                    data.band,
                    data.mode,
                    data.country,
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
              )}
            </div>
            <div className="u-drawer-tools">
              {(onPrev || onNext) && (
                <>
                  <button
                    onClick={onPrev}
                    disabled={!onPrev}
                    aria-label="QSO anterior"
                  >
                    <ChevronUp size={18} aria-hidden="true" />
                  </button>
                  <button
                    onClick={onNext}
                    disabled={!onNext}
                    aria-label="Próximo QSO"
                  >
                    <ChevronDown size={18} aria-hidden="true" />
                  </button>
                </>
              )}
              <Button small disabled={!data} onClick={() => setEdit({})}>
                <PencilLine size={14} aria-hidden="true" /> Corrigir
              </Button>
              <Button
                small
                kind="secondary"
                disabled={!data}
                onClick={() => setBulk({})}
              >
                Adicionar ou excluir
              </Button>
              <button onClick={onClose} aria-label="Fechar">
                ×
              </button>
            </div>
          </div>
          {qso.isError && <Notice tone="error">{qso.error.message}</Notice>}
          {qso.isPending && <SkeletonRows rows={8} label="Carregando QSO" />}
          {data && (
            <div className="u-qso">
              {review && (
                <section>
                  <h3>{causeTitle(review.cause)}</h3>
                  <p>
                    {review.kept
                      ? 'Fora da fila por decisão sua.'
                      : reviewText(review)}
                  </p>
                  <div className="u-qso-actions">
                    {!review.kept && (
                      <Button small disabled={busy} onClick={keep}>
                        {review.changes.length
                          ? 'Manter o QRZ e tirar da fila'
                          : 'Deixar como está e tirar da fila'}
                      </Button>
                    )}
                    {fixes.map((f) => (
                      <Button
                        key={f.target + f.field}
                        kind="secondary"
                        small
                        onClick={() =>
                          EDIT_FIELDS.includes(f.field)
                            ? setEdit({
                                initial: { [f.field]: f.value },
                                targets: [f.target],
                              })
                            : setBulk({ action: 'UPDATE', ...f })
                        }
                      >
                        Corrigir no {providerName(f.target)}:{' '}
                        {fieldLabel(f.field)} {f.value}…
                      </Button>
                    ))}
                  </div>
                  {fixes.length > 0 && (
                    <p className="u-muted">
                      Corrigir em outro logbook abre a prévia. Nada é gravado
                      sem a sua confirmação.
                    </p>
                  )}
                </section>
              )}
              {data.checks?.length > 0 && (
                <Checks
                  items={data.checks}
                  onFix={(initial) => setEdit({ initial })}
                />
              )}
              <section>
                <h3>Confirmações no QRZ</h3>
                <Confirmations items={data.confirmations} />
              </section>
              <section>
                <h3>Nos logbooks</h3>
                <Comparison key={logicalId} data={data} />
                <EditHistory qso={data} onChanged={onChanged} />
              </section>
              {data.master && (
                <section>
                  <h3>Master para awards</h3>
                  <Master master={data.master} />
                </section>
              )}
              <RawRecords records={data.source_records} />
            </div>
          )}
        </aside>
      </div>
      {edit && (
        <EditQso
          logicalId={logicalId}
          {...edit}
          onClose={() => setEdit(null)}
          onDone={changed}
        />
      )}
      {bulk && (
        <BulkActionDialog
          ids={[logicalId]}
          initial={bulk}
          onClose={() => setBulk(null)}
          onDone={changed}
        />
      )}
    </>
  )
}
