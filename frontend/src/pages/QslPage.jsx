import React, { useEffect, useRef, useState } from 'react'
import {
  Badge,
  Button,
  Card,
  Empty,
  Notice,
  PageHead,
} from '../components/ui.jsx'
import { api } from '../lib/api.ts'
import { dt, fmt } from '../lib/format.ts'
import { routeParams } from '../lib/route.ts'
import { confirmAction } from '../lib/confirm.ts'
import { QslProposals } from '../components/QslProposals.jsx'
import { SkeletonRows } from '../components/Skeleton.tsx'
import { EqslQrzResult } from '../components/EqslQrzResult.jsx'
import { EqslReview, EqslUnmatched } from '../components/EqslReview.jsx'
import { EqslRoutine } from '../components/EqslRoutine.jsx'

export function QslPage({ qsl, onRefresh, onChanged, setGlobalMessage }) {
  const s = qsl?.summary || {}
  const [syncPlan, setSyncPlan] = useState(null)
  const [syncBusy, setSyncBusy] = useState('')
  const [syncResult, setSyncResult] = useState(null)
  const dateLabel = (value) => {
    const v = String(value || '').replace(/-/g, '')
    return /^\d{8}$/.test(v)
      ? v.slice(6, 8) + '/' + v.slice(4, 6) + '/' + v.slice(0, 4)
      : value || '—'
  }

  const card = useRef(null)
  // Coming from the Painel, the sources were just read: show the local plan.
  useEffect(() => {
    if (routeParams()[0] !== 'revisar') return
    setSyncBusy('check')
    card.current?.scrollIntoView?.({ block: 'start' })
    api('/api/product/qsl/eqsl-qrz/plan')
      .then((plan) => {
        setSyncPlan(plan)
        // The page is tall enough to scroll only after the plan is drawn.
        setTimeout(() => card.current?.scrollIntoView?.({ block: 'start' }))
      })
      .catch((e) => setGlobalMessage('Erro: ' + e.message))
      .finally(() => setSyncBusy(''))
    // Only when the page opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function analyzeEqslQrz() {
    setSyncBusy('plan')
    try {
      const plan = await api('/api/product/qsl/eqsl-qrz/plan?refresh=true')
      setSyncPlan(plan)
      const n = plan.summary?.safe_updates || 0
      setGlobalMessage(
        n
          ? 'eQSL → QRZ: ' +
              fmt(n) +
              ' atualização(ões) segura(s) pronta(s) para revisão.'
          : 'eQSL → QRZ: nenhuma atualização segura pendente.',
      )
      await onRefresh()
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setSyncBusy('')
    }
  }

  async function applyEqslQrz() {
    const n = Number(syncPlan?.summary?.safe_updates || 0)
    if (!n) return
    if (
      !(await confirmAction({
        title: 'Atualizar o QRZ com o eQSL',
        confirmLabel: 'Aplicar no QRZ',
        message:
          'Aplicar ' +
          n +
          ' atualização(ões) eQSL seguras no QRZ?\n\nO sistema fará preflight, backup, canário e validação pós-gravação. Somente EQSL_QSL_RCVD e EQSL_QSLRDATE serão alterados.',
      }))
    )
      return
    await runApply({ limit: Math.min(n, 500) })
  }

  async function approvePairs(rows) {
    if (
      !(await confirmAction({
        title: 'Gravar os pares aprovados',
        confirmLabel: 'Gravar ' + fmt(rows.length) + ' no QRZ',
        message:
          'Marcar ' +
          fmt(rows.length) +
          ' QSO(s) como confirmados por eQSL no QRZ, com a data de recebimento do cartão?\n\nSó esses dois campos mudam. O aplicativo faz backup, grava um primeiro QSO, confere e só então segue com os demais.',
      }))
    )
      return
    await runApply({ pair_ids: rows.map((r) => r.pair_id) })
  }

  async function ignorePairs(pair_ids, ignored) {
    setSyncBusy('ignore')
    try {
      await api('/api/product/qsl/eqsl-qrz/ignore', {
        method: 'POST',
        body: JSON.stringify({ pair_ids, ignored }),
      })
      setSyncPlan(await api('/api/product/qsl/eqsl-qrz/plan'))
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setSyncBusy('')
    }
  }

  async function runApply(request) {
    setSyncBusy('apply')
    setSyncResult(null)
    try {
      const result = await api('/api/product/qsl/eqsl-qrz/apply', {
        method: 'POST',
        body: JSON.stringify({ confirm: true, ...request }),
      })
      setSyncResult(result)
      const failed = (result.errors || []).length
      const suffix = result.full_resync
        ? 'QRZ resincronizado após a gravação.'
        : 'Atualizações verificadas; uma resincronização completa do QRZ ficou pendente.'
      setGlobalMessage(
        'eQSL → QRZ: ' +
          fmt(result.updated) +
          ' atualizado(s), ' +
          fmt(result.skipped) +
          ' já alinhado(s)' +
          (failed ? ', ' + fmt(failed) + ' com erro' : '') +
          '. ' +
          suffix,
      )
      await onChanged()
      const plan = await api('/api/product/qsl/eqsl-qrz/plan')
      setSyncPlan(plan)
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setSyncBusy('')
    }
  }

  const ps = syncPlan?.summary || {}
  const diagnosticTotal =
    Number(ps.date_conflicts || 0) + Number(ps.missing_explicit_date || 0)
  return (
    <>
      <PageHead
        eyebrow="CENTRAL DE QSL"
        title="Confirmações com evidência."
        subtitle="eQSL Inbox e LoTW são tratados como fontes de confirmação. A análise pesada é carregada somente ao abrir esta área."
        action={
          <Button kind="secondary" onClick={onRefresh}>
            Atualizar análise
          </Button>
        }
      />
      {(qsl?.lazy || qsl?.loading) && (
        <>
          <div className="u-loading">
            Analisando evidências QSL sob demanda…
          </div>
          <SkeletonRows rows={5} label="Analisando evidências QSL" />
        </>
      )}
      <div className="u-metrics static">
        <div>
          <span>Grupos confirmados</span>
          <b>{fmt(s.matched_confirmation_groups)}</b>
        </div>
        <div>
          <span>Propostas</span>
          <b>{fmt(s.actionable_proposals)}</b>
        </div>
        <div>
          <span>Sem par</span>
          <b>{fmt(s.unmatched_evidence)}</b>
        </div>
        <div>
          <span>Conflitos</span>
          <b>{fmt(s.date_conflicts)}</b>
        </div>
      </div>
      <div ref={card} className="u-anchor" />{' '}
      <Card
        title="eQSL → QRZ"
        subtitle="Sincronização segura das confirmações recebidas. Atualiza somente eQSL recebido e a data de recebimento no QRZ."
      >
        <div className="u-eqsl-sync-head">
          <div>
            <p>
              Critério automático: CALL + data + banda + modo compatível,
              diferença máxima de 2 minutos e pareamento estritamente 1:1.
            </p>
            <small>
              Os demais casos, com até 5 minutos de diferença, ficam para a sua
              aprovação e nunca são gravados automaticamente.
            </small>
          </div>
          <Button disabled={!!syncBusy} onClick={analyzeEqslQrz}>
            {syncBusy === 'plan'
              ? 'Atualizando fontes…'
              : syncBusy === 'check'
                ? 'Conferindo…'
                : 'Atualizar fontes e analisar'}
          </Button>
        </div>
        {syncPlan && (
          <>
            <div className="u-metrics static">
              <div>
                <span>Automáticas</span>
                <b>{fmt(ps.safe_updates)}</b>
              </div>
              <div>
                <span>Novas confirmações</span>
                <b>{fmt(ps.new_confirmations)}</b>
              </div>
              <div>
                <span>Datas a alinhar</span>
                <b>{fmt(ps.date_alignments)}</b>
              </div>
              <div>
                <span>Para aprovar</span>
                <b>{fmt(ps.review)}</b>
              </div>
            </div>
            <div className="u-eqsl-sync-meta">
              <span>QRZ: {dt(syncPlan.snapshot_freshness?.QRZ)}</span>
              <span>
                eQSL Inbox: {dt(syncPlan.snapshot_freshness?.EQSL_INBOX)}
              </span>
            </div>
            {(syncPlan.candidates || []).length > 0 ? (
              <div className="u-eqsl-sync-list">
                {(syncPlan.candidates || []).slice(0, 200).map((p, i) => (
                  <article key={p.logid || i}>
                    <div>
                      <b>{p.call}</b>
                      <small>
                        {p.qso_date} · {p.time_qrz} · {p.band} · {p.mode_qrz}
                      </small>
                    </div>
                    <Badge tone={p.kind === 'NEW_CONFIRMATION' ? 'ok' : 'warn'}>
                      {p.kind === 'NEW_CONFIRMATION'
                        ? 'nova QSL'
                        : 'alinhar data'}
                    </Badge>
                    <div>
                      <small>QRZ atual</small>
                      <b>
                        {p.current_received || '—'} /{' '}
                        {dateLabel(p.current_date)}
                      </b>
                    </div>
                    <div>
                      <small>eQSL alvo</small>
                      <b>Y / {dateLabel(p.target_date)}</b>
                    </div>
                  </article>
                ))}
              </div>
            ) : (
              <Empty title="QRZ e eQSL alinhados">
                Nenhuma atualização automática segura foi encontrada.
              </Empty>
            )}
            {(syncPlan.candidates || []).length > 200 && (
              <p className="u-muted">
                Mostrando os primeiros 200 de {fmt(syncPlan.candidates.length)}{' '}
                candidatos. A aplicação processa no máximo 500 por rodada.
              </p>
            )}
            <div className="u-eqsl-sync-actions">
              <Button
                disabled={!!syncBusy || !ps.safe_updates}
                onClick={applyEqslQrz}
              >
                {syncBusy === 'apply'
                  ? 'Aplicando e validando…'
                  : 'Aplicar ' +
                    fmt(ps.safe_updates) +
                    ' atualização(ões) seguras'}
              </Button>
              <span>
                Backup local + backup ADIF live + canário + verificação de
                CONTEST_ID e LoTW.
              </span>
            </div>
            <EqslQrzResult result={syncResult} />
            <EqslReview
              key={syncPlan.snapshot_freshness?.QRZ + '-' + ps.review}
              plan={syncPlan}
              busy={!!syncBusy}
              onApprove={approvePairs}
              onIgnore={ignorePairs}
            />
            <EqslUnmatched groups={syncPlan.unmatched_groups} />
            {!!diagnosticTotal && (
              <Notice>
                {fmt(ps.date_conflicts)} cartão(ões) com mais de uma data de
                recebimento e {fmt(ps.missing_explicit_date)} sem data ficam de
                fora.
              </Notice>
            )}
          </>
        )}
        <EqslRoutine onError={(text) => setGlobalMessage('Erro: ' + text)} />
      </Card>
      {!qsl?.ready ? (
        qsl?.loading || qsl?.lazy ? null : (
          <Empty title="Ainda sem evidência online">
            Atualize QRZ e ao menos eQSL Inbox ou LoTW.
          </Empty>
        )
      ) : (
        <QslProposals />
      )}
    </>
  )
}
