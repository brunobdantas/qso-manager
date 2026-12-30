import React, { useEffect, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Button, Notice } from './ui.jsx'
import { SkeletonRows } from './Skeleton.tsx'
import { api } from '../lib/api.ts'
import { fieldLabel } from '../lib/causes.ts'
import { confirmAction } from '../lib/confirm.ts'
import { fmt } from '../lib/format.ts'
import { relativeTime } from '../lib/toast.ts'
import { useDialog } from '../lib/useDialog.js'
import './align.css'

const TABS = [
  [
    'confirmed',
    'LoTW concorda com o QRZ',
    'O LoTW confirma o valor do QRZ, ou é o RST do seu log. São os mais seguros.',
  ],
  [
    'fill',
    'Falta no WRL',
    'O QRZ tem e o WRL não: estado, IOTA ou as letras finais do grid. Nenhum valor é trocado.',
  ],
  [
    'unproven',
    'Sem prova no LoTW',
    'O LoTW não tem o valor destes QSOs. Confira e marque só os que quiser gravar.',
  ],
  [
    'review',
    'QRZ pode estar errado',
    'Não dá para gravar daqui, porque o valor suspeito é o do QRZ.',
  ],
]
const REASONS = {
  lotw_disagrees: 'o LoTW discorda do QRZ',
  default_grid: 'grid padrão que o QRZ preenche sozinho',
  invalid: 'valor inválido no QRZ',
}
// A row costs time to draw; the choice still covers the whole group.
const MAX_ROWS = 300
const running = (job) => ['queued', 'running'].includes(job?.status)
const minutes = (count, seconds) => {
  const total = Math.ceil((count * seconds) / 60)
  return total <= 1 ? 'cerca de 1 minuto' : `cerca de ${fmt(total)} minutos`
}
const post = (path, body) =>
  api(path, { method: 'POST', body: JSON.stringify(body) })

function Items({ items, group, chosen, onToggle }) {
  return (
    <div
      className="u-rec-compare u-align-list"
      tabIndex={0}
      role="region"
      aria-label="QSOs"
    >
      <table>
        <thead>
          <tr>
            {group !== 'review' && <th scope="col">Gravar</th>}
            <th scope="col">QSO</th>
            <th scope="col">Campo</th>
            <th scope="col">No WRL</th>
            <th scope="col">No QRZ</th>
            <th scope="col">LoTW</th>
          </tr>
        </thead>
        <tbody>
          {items.slice(0, MAX_ROWS).map((item) => (
            <tr key={item.item_id}>
              {group !== 'review' && (
                <td>
                  <input
                    type="checkbox"
                    aria-label={`Gravar ${item.call} de ${item.date}`}
                    checked={chosen.has(item.item_id)}
                    onChange={() => onToggle(item.item_id)}
                  />
                </td>
              )}
              <th scope="row">
                <b className="u-mono">{item.call}</b>
                <small>
                  {item.date} {item.time?.slice(0, 5)} {item.band}
                  {item.reason && ' · ' + REASONS[item.reason]}
                </small>
              </th>
              {['field', 'from', 'to', 'lotw'].map((key) => (
                <td key={key} className={key === 'field' ? '' : 'u-mono'}>
                  {item.changes.map((c) => (
                    <div key={c.field}>
                      {key === 'field' ? fieldLabel(c.field) : c[key] || '—'}
                    </div>
                  ))}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
      {items.length > MAX_ROWS && (
        <p className="u-muted">
          Aparecem os {fmt(MAX_ROWS)} mais recentes de {fmt(items.length)}.
          “Marcar todos” vale para todos.
        </p>
      )}
    </div>
  )
}

function Job({ job, onStop }) {
  if (!job) return null
  const verb = job.kind === 'undo' ? 'devolvidos' : 'gravados'
  if (running(job))
    return (
      <Notice>
        {fmt(job.processed)} de {fmt(job.total)} conferidos, {fmt(job.updated)}{' '}
        {verb} no WRL. Pode fechar esta janela: a gravação continua.{' '}
        <button className="u-link" onClick={onStop}>
          Parar
        </button>
      </Notice>
    )
  const trouble = job.errors.length || job.stopped
  return (
    <Notice tone={trouble ? 'warn' : 'info'}>
      {fmt(job.updated)} QSO(s) {verb} e conferidos no WRL.
      {job.stopped && ' ' + job.stopped}
      {job.skipped.length > 0 &&
        ` ${fmt(job.skipped.length)} não mexidos: ${job.skipped
          .slice(0, 5)
          .map((q) => `${q.call} (${q.reason})`)
          .join(', ')}.`}
      {job.errors.length > 0 &&
        ` Com erro: ${job.errors
          .slice(0, 5)
          .map((q) => `${q.call} (${q.error})`)
          .join(', ')}.`}
    </Notice>
  )
}

function History({ batches, disabled, onUndo }) {
  if (!batches?.length) return null
  return (
    <details className="u-kept">
      <summary>Gravações anteriores, para desfazer</summary>
      <ul>
        {batches.map((b) => (
          <li key={b.batch}>
            <span>
              <b>
                {fmt(b.total)} QSO(s), {relativeTime(b.created_at)}
              </b>
              <small>
                {b.undone >= b.total ? 'Desfeita.' : b.calls.join(', ')}
              </small>
            </span>
            {b.undone < b.total && (
              <Button
                kind="secondary"
                small
                disabled={disabled}
                onClick={() => onUndo(b)}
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

export function AlignWrl({ onClose, onChanged }) {
  const client = useQueryClient()
  const dialog = useDialog(onClose)
  const [tab, setTab] = useState('confirmed')
  const [chosen, setChosen] = useState(() => new Set())
  const [error, setError] = useState('')
  const [sending, setSending] = useState(false)
  const plan = useQuery({
    queryKey: ['align-plan'],
    queryFn: () => api('/api/product/align/plan'),
    staleTime: 0,
  })
  const history = useQuery({
    queryKey: ['align-history'],
    queryFn: () => api('/api/product/align/history'),
  })
  const status = useQuery({
    queryKey: ['align-job'],
    queryFn: () => api('/api/product/align/job'),
    refetchInterval: (q) => (running(q.state.data?.job) ? 1500 : false),
  })
  const job = status.data?.job
  const active = running(job)
  const finished = job?.completed_at
  useEffect(() => {
    if (!finished) return
    setChosen(new Set())
    for (const key of ['align-plan', 'align-history', 'issues', 'qso', 'log'])
      client.invalidateQueries({ queryKey: [key] })
    onChanged?.()
  }, [finished])

  const groups = plan.data?.groups
  const items = groups?.[tab] || []
  const pace = plan.data?.seconds_per_qso || 1
  const allChosen =
    items.length > 0 && items.every((i) => chosen.has(i.item_id))
  function change(update) {
    setChosen((old) => {
      const next = new Set(old)
      update(next)
      return next
    })
  }
  const toggle = (id) =>
    change((next) => (next.has(id) ? next.delete(id) : next.add(id)))
  const toggleAll = () =>
    change((next) =>
      items.forEach((i) =>
        allChosen ? next.delete(i.item_id) : next.add(i.item_id),
      ),
    )
  async function send(path, body, question) {
    if (!(await confirmAction(question))) return
    setSending(true)
    setError('')
    try {
      client.setQueryData(['align-job'], { job: await post(path, body) })
      await status.refetch()
    } catch (e) {
      setError(e.message)
      plan.refetch()
    } finally {
      setSending(false)
    }
  }
  const write = () =>
    send(
      '/api/product/align/apply',
      { confirm: true, item_ids: [...chosen] },
      {
        title: 'Gravar no WRL',
        confirmLabel: 'Gravar no WRL',
        message: `Gravar em ${fmt(chosen.size)} QSO(s) do WRL o valor que está no QRZ? Leva ${minutes(chosen.size, pace)}. O valor antigo fica guardado e dá para desfazer.`,
      },
    )
  const undo = (b) =>
    send(
      `/api/product/align/history/${b.batch}/undo`,
      { confirm: true },
      {
        title: 'Desfazer a gravação',
        confirmLabel: 'Desfazer',
        message: `Devolver ${fmt(b.total - b.undone)} QSO(s) do WRL ao valor anterior? Quem foi editado depois não é mexido.`,
      },
    )
  const [, , hint] = TABS.find(([key]) => key === tab)
  return (
    <div className="u-modal-bg">
      <div
        className="u-modal"
        style={{ width: 'min(860px, 94vw)', maxWidth: 860 }}
        aria-label="Alinhar o WRL com o QRZ"
        {...dialog}
      >
        <div className="u-modal-title">
          <div>
            <small>CONCILIAÇÃO</small>
            <h2>Alinhar o WRL com o QRZ</h2>
          </div>
          <button onClick={onClose} aria-label="Fechar">
            ×
          </button>
        </div>
        <p className="u-muted">
          Cada QSO recebe no WRL o seu próprio valor do QRZ. O QRZ e os outros
          logbooks não mudam.
        </p>
        <Job
          job={job}
          onStop={() =>
            post('/api/product/align/stop', {}).then(() => status.refetch())
          }
        />
        {error && <Notice tone="error">{error}</Notice>}
        {plan.isError && <Notice tone="error">{plan.error.message}</Notice>}
        {plan.isPending && <SkeletonRows rows={6} label="Comparando QSOs" />}
        {groups && (
          <>
            {!plan.data.configured && (
              <Notice tone="warn">Conecte o WRL em Fontes para gravar.</Notice>
            )}
            <div className="u-source-tags" role="group" aria-label="Grupos">
              {TABS.map(([key, title]) => (
                <Button
                  key={key}
                  small
                  kind={key === tab ? undefined : 'secondary'}
                  aria-pressed={key === tab}
                  onClick={() => setTab(key)}
                >
                  {title} ({fmt(groups[key].length)})
                </Button>
              ))}
            </div>
            <p className="u-muted">
              {hint}{' '}
              {tab !== 'review' && items.length > 0 && (
                <button className="u-link" onClick={toggleAll}>
                  {allChosen ? 'Desmarcar todos' : 'Marcar todos'}
                </button>
              )}
            </p>
            {items.length ? (
              <Items
                items={items}
                group={tab}
                chosen={chosen}
                onToggle={toggle}
              />
            ) : (
              <p>Nenhum QSO neste grupo.</p>
            )}
          </>
        )}
        <History
          batches={history.data?.batches}
          disabled={active || sending}
          onUndo={undo}
        />
        <div className="u-modal-actions">
          <Button kind="secondary" onClick={onClose}>
            Fechar
          </Button>
          <Button
            disabled={
              !chosen.size || active || sending || !plan.data?.configured
            }
            onClick={write}
          >
            Gravar {fmt(chosen.size)} no WRL…
          </Button>
        </div>
      </div>
    </div>
  )
}
