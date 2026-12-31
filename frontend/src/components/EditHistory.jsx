import React, { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Button } from './ui.jsx'
import { api } from '../lib/api.ts'
import { fieldLabel } from '../lib/causes.ts'
import { confirmAction } from '../lib/confirm.ts'
import { providerName } from '../lib/format.ts'
import { relativeTime, toast } from '../lib/toast.ts'

export const editRunning = (job) => ['queued', 'running'].includes(job?.status)

// Follows the correction in progress. `onSettled` runs once for each job that
// ends while this screen is open.
export function useEditJob(onSettled) {
  const client = useQueryClient()
  const status = useQuery({
    queryKey: ['edit-job'],
    queryFn: () => api('/api/product/edit/job'),
    refetchInterval: (q) => (editRunning(q.state.data?.job) ? 1000 : false),
  })
  const job = status.data?.job
  const watching = useRef(null)
  useEffect(() => {
    if (editRunning(job)) watching.current = job.started_at
    else if (job && watching.current === job.started_at) {
      watching.current = null
      onSettled?.(job)
    }
  }, [job?.started_at, job?.status])
  return {
    job,
    async start(path, body) {
      const next = await api(path, {
        method: 'POST',
        body: JSON.stringify(body),
      })
      watching.current = next.started_at
      client.setQueryData(['edit-job'], { job: next })
      return next
    },
  }
}

export const jobText = (job) => {
  const written = job.targets
    .filter((t) => t.state === 'written')
    .map((t) => providerName(t.provider))
  const verb = job.kind === 'undo' ? 'valor anterior de volta' : 'corrigido'
  const trouble = job.targets
    .filter((t) => ['error', 'skipped'].includes(t.state))
    .map((t) => `${providerName(t.provider)}: ${t.message}`)
  return [
    written.length
      ? `${job.call}: ${verb} em ${written.join(', ')}.`
      : `${job.call}: nada foi gravado.`,
    ...trouble,
    ...job.targets.flatMap((t) => t.warnings),
  ].join(' ')
}

export const undoQuestion = (batch) => ({
  title: 'Desfazer a correção',
  confirmLabel: 'Desfazer',
  message:
    `Devolver o valor anterior de ${batch.call} em ${batch.targets
      .filter((t) => !t.undone)
      .map((t) => providerName(t.provider))
      .join(', ')}? Se o valor mudou depois, ele não é mexido.` +
    (batch.touches_qrz
      ? ' No QRZ é uma nova gravação pela API: a estrela do QSO pode cair e não volta ao desfazer.'
      : ''),
})

// The list may be on two open screens at once; the result is told only once.
let announced = null
function announce(job) {
  const id = job.batch + job.started_at
  if (announced === id) return
  announced = id
  toast(jobText(job))
}

const changesText = (targets) =>
  targets
    .map(
      (t) =>
        `${providerName(t.provider)}: ` +
        Object.keys(t.after)
          .map(
            (f) =>
              `${fieldLabel(f)} ${t.before[f] || 'vazio'} → ${t.after[f] || 'vazio'}`,
          )
          .join(', '),
    )
    .join(' · ')

// Corrections already made, newest first. `qso` keeps only the ones of a QSO.
export function EditHistory({ qso, onChanged }) {
  const client = useQueryClient()
  const [busy, setBusy] = useState(false)
  const history = useQuery({
    queryKey: ['edit-history'],
    queryFn: () => api('/api/product/edit/history'),
  })
  const { job, start } = useEditJob((done) => {
    announce(done)
    for (const key of ['edit-history', 'qso', 'issues', 'log'])
      client.invalidateQueries({ queryKey: [key] })
    onChanged?.()
  })
  const batches = (history.data?.batches || []).filter(
    (b) =>
      !qso || ['call', 'date', 'time', 'band'].every((k) => b[k] === qso[k]),
  )
  if (!batches.length) return null
  async function undo(batch) {
    if (!(await confirmAction(undoQuestion(batch)))) return
    setBusy(true)
    try {
      await start(`/api/product/edit/history/${batch.batch}/undo`, {
        confirm: true,
      })
    } catch (e) {
      toast('Erro: ' + e.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <details className="u-kept">
      <summary>
        {qso ? 'Correções deste QSO' : 'Correções feitas pelo app'}, para
        desfazer
      </summary>
      <ul>
        {batches.map((b) => (
          <li key={b.batch}>
            <span>
              <b>
                {b.call}, {relativeTime(b.created_at)}
              </b>
              <small>
                {b.undone && 'Desfeita. '}
                {changesText(b.targets)}
              </small>
            </span>
            {!b.undone && (
              <Button
                kind="secondary"
                small
                disabled={busy || editRunning(job)}
                onClick={() => undo(b)}
              >
                Desfazer
              </Button>
            )}
          </li>
        ))}
      </ul>
    </details>
  )
}
