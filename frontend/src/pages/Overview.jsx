import React from 'react'
import { ArrowRight, RefreshCw } from 'lucide-react'
import { DailyRoutine } from '../components/DailyRoutine.jsx'
import { SyncProgress } from '../components/SyncProgress.jsx'
import { SkeletonRows } from '../components/Skeleton.tsx'
import { Button, Empty } from '../components/ui.jsx'
import { causeTitle } from '../lib/causes.ts'
import { openRoute } from '../lib/route.ts'
import { dt, fmt, sourceCountLabel } from '../lib/format.ts'
import '../components/checks.css'

export function headline(total, checking) {
  if (checking) return 'Conferindo o seu log…'
  if (!total) return 'Seu log está em dia'
  if (total === 1) return 'Seu log tem 1 caso para revisar'
  return `Seu log tem ${fmt(total)} casos para revisar`
}

export function issueBreakdown(counts = {}) {
  const parts = [
    [counts.missing, 'faltante', 'faltantes'],
    [counts.differences, 'divergência', 'divergências'],
    [counts.duplicates, 'duplicado', 'duplicados'],
  ]
    .filter(([n]) => n > 0)
    .map(([n, one, many]) => `${fmt(n)} ${n === 1 ? one : many}`)
  return parts.join(' · ')
}

export function checksText({ wrong = 0, empty = 0, days = 30 } = {}) {
  const parts = []
  if (wrong)
    parts.push(
      wrong === 1
        ? '1 QSO tem país, estado, grid, zona ou IOTA que não combina com o indicativo.'
        : `${fmt(wrong)} QSOs têm país, estado, grid, zona ou IOTA que não combinam com o indicativo.`,
    )
  if (empty)
    parts.push(
      empty === 1
        ? '1 está sem o estado.'
        : `${fmt(empty)} estão sem o estado.`,
    )
  return parts.length ? `Últimos ${days} dias: ${parts.join(' ')}` : ''
}

export function sourceState(p) {
  if (p.participates === false) return ['muted', 'Fora do escopo']
  if (!p.configured) return ['muted', 'Não configurada']
  if (p.read_state === 'NOT_LOADED') return ['warn', 'Aguardando leitura']
  return ['ok', null]
}

function today() {
  return new Date().toLocaleDateString('pt-BR', {
    weekday: 'long',
    day: 'numeric',
    month: 'long',
  })
}

export function Overview({ boot, navigate, syncAll, busy, syncJob, indexing }) {
  const summary = boot?.dashboard?.summary || {},
    issues = boot?.issues || {},
    counts = issues.counts || {},
    providers = boot?.status?.providers || []
  const scoped = providers.filter((p) => p.participates !== false)
  const ready = scoped.filter((p) => sourceState(p)[0] === 'ok').length
  const total = Number(issues.total || 0)
  // Before the first analysis ends, zero would read as "nothing to do".
  const count = (value) => (indexing ? '…' : fmt(value))
  const breakdown = issueBreakdown(counts)
  const groups = issues.groups || []
  const checks = checksText(boot?.checks)

  return (
    <div className="u-dash">
      <section className="u-dash-head">
        <div>
          <small>{today()}</small>
          <h1>
            {ready ? 'Rotina de hoje' : 'Conecte suas fontes para começar'}
          </h1>
          {!ready && (
            <p>
              Configure o QRZ e os outros logbooks em Fontes para consolidar
              seus QSOs.
            </p>
          )}
        </div>
        {!ready && (
          <div className="u-dash-actions">
            <Button kind="secondary" disabled={busy} onClick={syncAll}>
              <RefreshCw size={16} aria-hidden="true" />
              {busy ? 'Atualizando…' : 'Atualizar tudo'}
            </Button>
            <Button onClick={() => navigate('sources')}>
              Configurar fontes
              <ArrowRight size={16} aria-hidden="true" />
            </Button>
          </div>
        )}
      </section>

      {ready > 0 && (
        <DailyRoutine status={boot.status} syncAll={syncAll} busy={busy} />
      )}

      {syncJob && <SyncProgress job={syncJob} />}

      {checks && (
        <section className="u-checks-banner" aria-label="QSOs novos">
          <div>
            <h2>Confira os QSOs novos</h2>
            <p>{checks}</p>
          </div>
          <Button kind="secondary" onClick={() => openRoute('inbox/novos')}>
            Conferir
          </Button>
        </section>
      )}

      <section className="u-dash-kpis" aria-label="Resumo">
        <button onClick={() => navigate('log')}>
          <span>QSOs no QRZ</span>
          <b>{count(summary.reference_qsos)}</b>
          <small>referência operacional</small>
        </button>
        <button onClick={() => navigate('inbox')}>
          <span>Casos para revisar</span>
          <b className={total ? 'warn' : ''}>{count(total)}</b>
          <small>
            {indexing ? 'conferindo' : breakdown || 'nada pendente'}
          </small>
        </button>
        <button onClick={() => navigate('qsl')}>
          <span>Com evidência QSL</span>
          <b>{count(counts.qsl)}</b>
          <small>LoTW ou eQSL</small>
        </button>
        <button onClick={() => navigate('log')}>
          <span>QSOs multifonte</span>
          <b>{count(summary.multi_source)}</b>
          <small>presentes em mais de uma fonte</small>
        </button>
      </section>

      <div className="u-dash-grid">
        <section className="u-dash-card">
          <header>
            <h2>{headline(total, indexing)}</h2>
            {total > 0 && (
              <button className="u-link" onClick={() => navigate('inbox')}>
                Ver {total === 1 ? 'o caso' : `os ${fmt(total)}`}
              </button>
            )}
          </header>
          {groups.length ? (
            <ol className="u-dash-cases">
              {groups.map((g) => (
                <li key={g.cause}>
                  <button
                    onClick={() =>
                      openRoute('inbox/' + encodeURIComponent(g.cause))
                    }
                  >
                    <b className="u-mono u-dash-count">{fmt(g.total)}</b>
                    <span className="u-dash-cause">
                      {causeTitle(g.cause)}
                      <small>{g.calls.join(', ')}</small>
                    </span>
                    <ArrowRight size={16} aria-hidden="true" />
                  </button>
                </li>
              ))}
            </ol>
          ) : indexing ? (
            <SkeletonRows rows={4} />
          ) : (
            <Empty title="Nenhum caso pendente">
              Atualize as fontes para conferir de novo.
            </Empty>
          )}
        </section>

        <section className="u-dash-card">
          <header>
            <h2>
              {fmt(ready)} de {fmt(scoped.length)} fontes prontas
            </h2>
            <button className="u-link" onClick={() => navigate('sources')}>
              Gerenciar
            </button>
          </header>
          <ul className="u-dash-sources">
            {providers.map((p) => {
              const [tone, label] = sourceState(p)
              return (
                <li key={p.provider}>
                  <span className={'u-status-dot ' + tone} aria-hidden="true" />
                  <span className="u-dash-source-name">
                    <b>{p.label}</b>
                    <small>
                      {label ||
                        sourceCountLabel(
                          p,
                          boot?.workspace?.source_counts?.[p.provider],
                        )}
                    </small>
                  </span>
                  <small className="u-dash-source-when">
                    {p.snapshot?.downloaded_at
                      ? dt(p.snapshot.downloaded_at)
                      : ''}
                  </small>
                </li>
              )
            })}
          </ul>
        </section>
      </div>
    </div>
  )
}
