import React, { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Button, Notice } from './ui.jsx'
import { SkeletonRows } from './Skeleton.tsx'
import { editRunning, undoQuestion, useEditJob } from './EditHistory.jsx'
import { api } from '../lib/api.ts'
import { fieldLabel } from '../lib/causes.ts'
import { confirmAction } from '../lib/confirm.ts'
import { providerName } from '../lib/format.ts'
import { useDialog } from '../lib/useDialog.js'
import './align.css'
import './edit.css'

// Same list as FIELDS in backend/app/services/qso_edit_service.py.
export const EDIT_FIELDS = [
  'GRIDSQUARE',
  'STATE',
  'CNTY',
  'IOTA',
  'CQZ',
  'ITUZ',
  'NAME',
  'QTH',
  'RST_SENT',
  'RST_RCVD',
  'COMMENT',
]
const STATUS = {
  same: 'Já está com este valor.',
  ready: '',
}
const STATES = {
  waiting: 'Na fila.',
  writing: 'Gravando…',
  settling:
    'Gravado. O QRZ está conferindo o QSO de novo; em até 3 minutos dá para saber se a estrela ficou. Pode fechar esta janela.',
}
const post = (path, body) =>
  api(path, { method: 'POST', body: JSON.stringify(body) })

function Fields({ form, values, level, onValue, onLevel }) {
  return (
    <div
      className="u-rec-compare u-edit-fields"
      tabIndex={0}
      role="region"
      aria-label="Campos"
    >
      <table>
        <thead>
          <tr>
            <th scope="col">Campo</th>
            <th scope="col">Valor certo</th>
            <th scope="col">Nos logbooks</th>
          </tr>
        </thead>
        <tbody>
          {form.fields.map((f) => {
            const value = values[f.field] ?? f.value
            const held = Object.entries(f.values)
            const alike = held.every(([, v]) => v === held[0]?.[1])
            return (
              <tr key={f.field}>
                <th scope="row">{fieldLabel(f.field)}</th>
                <td>
                  <input
                    type="text"
                    maxLength={250}
                    aria-label={fieldLabel(f.field)}
                    className={value !== f.value ? 'changed u-mono' : 'u-mono'}
                    value={value}
                    onChange={(e) => onValue(f.field, e.target.value)}
                  />
                  {f.differs && value === f.value && (
                    <label className="u-edit-level">
                      <input
                        type="checkbox"
                        checked={level.has(f.field)}
                        onChange={() => onLevel(f.field)}
                      />
                      Levar este valor aos outros
                    </label>
                  )}
                </td>
                <td>
                  {alike ? (
                    <small className="u-mono">{held[0]?.[1] || '—'}</small>
                  ) : (
                    held.map(([p, v]) => (
                      <small key={p}>
                        {providerName(p)}:{' '}
                        <span className="u-mono">{v || 'vazio'}</span>
                      </small>
                    ))
                  )}
                  {f.lotw && (
                    <small>
                      LoTW confirma: <span className="u-mono">{f.lotw}</span>
                    </small>
                  )}
                </td>
              </tr>
            )
          })}
        </tbody>
      </table>
    </div>
  )
}

function Preview({ plan, chosen, onToggle }) {
  return (
    <>
      {plan.notes.map((note) => (
        <Notice key={note} tone="warn">
          {note}
        </Notice>
      ))}
      <ul className="u-edit-targets" aria-label="O que muda em cada logbook">
        {plan.targets.map((t) => (
          <li key={t.provider}>
            {t.status === 'ready' ? (
              <label>
                <input
                  type="checkbox"
                  checked={chosen.has(t.provider)}
                  onChange={() => onToggle(t.provider)}
                />
                <b>Gravar no {providerName(t.provider)}</b>
              </label>
            ) : (
              <b>{providerName(t.provider)}: não muda</b>
            )}
            {t.changes.map((c) => (
              <p key={c.field}>
                {fieldLabel(c.field)}:{' '}
                <span className="u-mono">{c.from || 'vazio'}</span> →{' '}
                <b className="u-mono">{c.to || 'vazio'}</b>
              </p>
            ))}
            {t.risk && <p className="warn">{t.risk}</p>}
            {t.warnings.map((w) => (
              <p key={w} className="warn">
                {w}
              </p>
            ))}
            {t.left_out.map((x) => (
              <p key={x.field} className="u-muted">
                {fieldLabel(x.field)} fica de fora: {x.reason}.
              </p>
            ))}
            {(t.reason || (!t.left_out.length && STATUS[t.status])) && (
              <p className="u-muted">{t.reason || STATUS[t.status]}</p>
            )}
          </li>
        ))}
      </ul>
    </>
  )
}

function Result({ job }) {
  return (
    <ul className="u-edit-targets" aria-label="Resultado" aria-live="polite">
      {job.targets.map((t) => (
        <li key={t.provider}>
          <b>{providerName(t.provider)}</b>
          <p
            className={
              t.state === 'error' ? 'bad' : t.state === 'skipped' ? 'warn' : ''
            }
          >
            {t.state === 'skipped' && 'Não gravado. '}
            {STATES[t.state] || t.message}
          </p>
          {t.warnings.map((w) => (
            <p key={w} className="warn">
              {w}
            </p>
          ))}
        </li>
      ))}
    </ul>
  )
}

// One QSO, one correction, every logbook. `initial` fills fields in (ADIF
// name to value); `targets` ticks only those logbooks in the preview, and then
// the preview opens at once. Nothing is written before it is shown.
export function EditQso({ logicalId, initial, targets, onClose, onDone }) {
  const client = useQueryClient()
  const [step, setStep] = useState('form')
  const [values, setValues] = useState(() => ({ ...initial }))
  const [level, setLevel] = useState(() => new Set())
  const [plan, setPlan] = useState(null)
  const [chosen, setChosen] = useState(() => new Set())
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const form = useQuery({
    queryKey: ['edit-form', logicalId],
    queryFn: () =>
      api('/api/product/edit/form/' + encodeURIComponent(logicalId)),
    staleTime: 0,
    gcTime: 0,
  })
  const { job, start } = useEditJob(changed)
  const states = job?.targets.map((t) => t.state) || []
  // The star is only watched from here on: every write has ended.
  const writing =
    editRunning(job) && states.some((s) => ['waiting', 'writing'].includes(s))
  const dialog = useDialog(onClose, {
    locked: busy || (step === 'result' && writing),
  })

  function changed() {
    for (const key of ['edit-history', 'qso', 'issues', 'log'])
      client.invalidateQueries({ queryKey: [key] })
    onDone?.()
  }
  const settling = step === 'result' && editRunning(job) && !writing
  useEffect(() => {
    if (settling) changed()
  }, [settling])

  const changes = {}
  for (const f of form.data?.fields || []) {
    const value = values[f.field] ?? f.value
    // A suggestion counts even when the reference already has it.
    if (value !== f.value || level.has(f.field) || f.field in (initial || {}))
      changes[f.field] = value
  }
  const count = Object.keys(changes).length

  async function run(action) {
    setBusy(true)
    setError('')
    try {
      await action()
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }
  const preview = () =>
    run(async () => {
      const next = await post('/api/product/edit/preview', {
        logical_id: logicalId,
        changes,
      })
      setPlan(next)
      setChosen(
        new Set(
          next.targets
            .filter(
              (t) => t.selected && (!targets || targets.includes(t.provider)),
            )
            .map((t) => t.provider),
        ),
      )
      setStep('preview')
    })
  const write = () =>
    run(async () => {
      await start('/api/product/edit/apply', {
        logical_id: logicalId,
        changes: plan.changes,
        targets: [...chosen],
        token: plan.token,
        confirm: true,
      })
      setStep('result')
    })
  const undo = () =>
    run(async () => {
      const { batches } = await api('/api/product/edit/history')
      const batch = batches.find((b) => b.batch === job.batch && !b.undone)
      if (!batch) throw new Error('Não há nada para desfazer.')
      if (!(await confirmAction(undoQuestion(batch)))) return
      await start(`/api/product/edit/history/${batch.batch}/undo`, {
        confirm: true,
      })
    })
  const toggle = (set, key) => {
    const next = new Set(set)
    if (!next.delete(key)) next.add(key)
    return next
  }

  const ready = !!form.data
  useEffect(() => {
    if (ready && targets && count) preview()
  }, [ready])

  const qso = form.data
  return (
    <div className="u-modal-bg">
      <div
        className="u-modal"
        style={{ width: 'min(760px, 94vw)', maxWidth: 760 }}
        aria-label="Corrigir o QSO"
        {...dialog}
      >
        <div className="u-modal-title">
          <div>
            <small>CORRIGIR EM TODOS OS LOGBOOKS</small>
            <h2 className="u-mono">{qso?.call || '…'}</h2>
          </div>
          <button
            disabled={busy || (step === 'result' && writing)}
            onClick={onClose}
            aria-label="Fechar"
          >
            ×
          </button>
        </div>
        {(form.isError || error) && (
          <Notice tone="error">{error || form.error.message}</Notice>
        )}
        {form.isPending && <SkeletonRows rows={8} label="Carregando o QSO" />}
        {qso && step === 'form' && (
          <>
            <p className="u-muted">
              {qso.date} {qso.time?.slice(0, 5)} UTC · {qso.band} · {qso.mode} ·{' '}
              {qso.country}. Mude só o que está errado. Indicativo, data, hora,
              banda, modo e país não mudam por aqui.
            </p>
            <Fields
              form={qso}
              values={values}
              level={level}
              onValue={(field, value) =>
                setValues((old) => ({ ...old, [field]: value }))
              }
              onLevel={(field) => setLevel((old) => toggle(old, field))}
            />
          </>
        )}
        {step === 'preview' && plan && (
          <Preview
            plan={plan}
            chosen={chosen}
            onToggle={(p) => setChosen((old) => toggle(old, p))}
          />
        )}
        {step === 'result' && job && <Result job={job} />}
        <div className="u-modal-actions">
          {step === 'preview' ? (
            <Button
              kind="secondary"
              disabled={busy}
              onClick={() => setStep('form')}
            >
              Voltar
            </Button>
          ) : (
            <Button
              kind="secondary"
              disabled={busy || (step === 'result' && writing)}
              onClick={onClose}
            >
              Fechar
            </Button>
          )}
          <div>
            {step === 'form' && (
              <Button disabled={busy || !count} onClick={preview}>
                Ver o que muda
              </Button>
            )}
            {step === 'preview' && (
              <Button disabled={busy || !chosen.size} onClick={write}>
                {chosen.size
                  ? `Gravar no ${plan.targets
                      .map((t) => t.provider)
                      .filter((p) => chosen.has(p))
                      .map(providerName)
                      .join(', ')}`
                  : 'Escolha um logbook'}
              </Button>
            )}
            {step === 'result' &&
              job?.kind === 'edit' &&
              !editRunning(job) &&
              states.includes('written') && (
                <Button kind="secondary" disabled={busy} onClick={undo}>
                  Desfazer
                </Button>
              )}
          </div>
        </div>
      </div>
    </div>
  )
}
