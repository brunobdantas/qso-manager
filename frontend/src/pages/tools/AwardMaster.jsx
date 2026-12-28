import React, { useState } from 'react'
import { Badge, Button, Card, Notice } from '../../components/ui.jsx'
import { downloadBlob } from '../../lib/api.ts'
import { fmt } from '../../lib/format.ts'

export function AwardMaster({ status }) {
  const [qrzFile, setQrzFile] = useState(null),
    [lotwFile, setLotwFile] = useState(null),
    [report, setReport] = useState(null),
    [busy, setBusy] = useState(''),
    [msg, setMsg] = useState(''),
    [advanced, setAdvanced] = useState(false)
  const providers = status?.providers || []
  const qrzSnap = providers.find((x) => x.provider === 'QRZ')?.snapshot || {}
  const lotwSnap = providers.find((x) => x.provider === 'LOTW')?.snapshot || {}
  const clubSnap =
    providers.find((x) => x.provider === 'CLUBLOG')?.snapshot || {}
  const lotwMeta = lotwSnap.metadata || {}
  const legacyLotw = lotwMeta.confirmations_only === true
  const snapshotReady =
    (qrzSnap.records || 0) > 0 && (lotwSnap.records || 0) > 0 && !legacyLotw
  const uploadReady = !!qrzFile && !!lotwFile
  const ready = advanced ? uploadReady : snapshotReady
  const stamp = (v) => (v ? new Date(v).toLocaleString('pt-BR') : 'Nunca')

  async function submit(kind, blob = false) {
    if (!ready)
      throw new Error(
        advanced
          ? 'Selecione os exports completos do QRZ e do LoTW.'
          : 'Atualize QRZ e LoTW em Fontes antes de gerar o Master.',
      )
    let response
    if (advanced) {
      const path = {
        preview: '/api/product/award-master/preview',
        export: '/api/product/award-master/export',
        audit: '/api/product/award-master/audit',
      }[kind]
      const form = new FormData()
      form.append('qrz', qrzFile)
      form.append('lotw', lotwFile)
      response = await fetch(path, { method: 'POST', body: form })
    } else {
      const path = {
        preview: '/api/product/award-master/snapshot/preview',
        export: '/api/product/award-master/snapshot/export',
        audit: '/api/product/award-master/snapshot/audit',
      }[kind]
      response = await fetch(path, { method: 'POST' })
    }
    if (!response.ok) {
      let detail = await response.text()
      try {
        detail = JSON.parse(detail)?.detail || detail
      } catch {}
      throw new Error(detail || 'Falha ao montar o Master')
    }
    if (blob)
      return {
        blob: await response.blob(),
        disposition: response.headers.get('content-disposition') || '',
      }
    return response.json()
  }
  async function preview() {
    setBusy('preview')
    setMsg('')
    setReport(null)
    try {
      const r = await submit('preview')
      setReport(r)
      const warnings = r.coverage?.warnings?.length || 0
      setMsg(
        r.safe_to_export
          ? warnings
            ? `Validação concluída com ${warnings} alerta(s) auditado(s). A exportação segura continua liberada.`
            : 'Validação concluída: nenhuma regressão crítica foi detectada.'
          : 'O Master exige revisão antes da exportação. Veja os bloqueios abaixo.',
      )
    } catch (e) {
      setMsg('Erro: ' + e.message)
    } finally {
      setBusy('')
    }
  }
  async function exportMaster() {
    if (!report?.safe_to_export) return
    setBusy('export')
    setMsg('')
    try {
      const r = await submit('export', true)
      const m = /filename="?([^";]+)"?/i.exec(r.disposition)
      downloadBlob(m?.[1] || 'PU2BRU-UltimateAAC-MASTER.adi', r.blob)
      setMsg('Master ADIF gerado. Nenhum log remoto foi alterado.')
    } catch (e) {
      setMsg('Erro: ' + e.message)
    } finally {
      setBusy('')
    }
  }
  async function exportAudit() {
    setBusy('audit')
    setMsg('')
    try {
      const r = await submit('audit', true)
      const m = /filename="?([^";]+)"?/i.exec(r.disposition)
      downloadBlob(
        m?.[1] || 'PU2BRU-Award-Master-audit.csv',
        r.blob,
        'text/csv;charset=utf-8',
      )
    } catch (e) {
      setMsg('Erro: ' + e.message)
    } finally {
      setBusy('')
    }
  }
  function clear() {
    setQrzFile(null)
    setLotwFile(null)
    setReport(null)
    setMsg('')
  }
  function toggleAdvanced() {
    setAdvanced((v) => !v)
    setReport(null)
    setMsg('')
  }
  const m = report?.coverage?.master || {},
    merge = report?.merge || {},
    conf = report?.conflicts || {},
    regs = report?.coverage?.blocking_regressions || [],
    warnings = report?.coverage?.warnings || []
  return (
    <div className="u-tool">
      <div className="u-tool-intro">
        <div>
          <h2>Master ADIF para awards</h2>
          <p>
            Usa por padrão os snapshots já carregados em Fontes. O QRZ é a base;
            o LoTW prevalece nos campos geográficos de award e o Club Log
            completa a zona CQ. QSOs sem confirmação que só existem no LoTW
            ficam de fora.
          </p>
        </div>
        <Badge
          tone={
            report?.safe_to_export
              ? warnings.length
                ? 'warn'
                : 'ok'
              : report
                ? 'warn'
                : 'neutral'
          }
        >
          {report?.safe_to_export
            ? warnings.length
              ? 'SAFE + AUDIT'
              : 'SAFE'
            : report
              ? 'REVISAR'
              : 'READ-ONLY'}
        </Badge>
      </div>
      {!advanced && (
        <>
          <Notice>
            Fluxo principal automático: atualize as fontes uma vez e gere o
            Master sem reenviar arquivos. Nada é gravado no QRZ, LoTW ou em
            outro logbook.
          </Notice>
          <div className="u-master-snapshots">
            <div>
              <span>QRZ carregado</span>
              <b>{fmt(qrzSnap.records || 0)} QSOs</b>
              <small>{stamp(qrzSnap.downloaded_at)}</small>
            </div>
            <div className={legacyLotw ? 'warn' : ''}>
              <span>LoTW carregado</span>
              <b>{fmt(lotwSnap.records || 0)} QSOs</b>
              <small>
                {legacyLotw
                  ? 'Snapshot antigo: somente QSLs — atualize em Fontes'
                  : `${fmt(lotwMeta.confirmed_qsos || 0)} confirmados · ${stamp(lotwSnap.downloaded_at)}`}
              </small>
            </div>
            <div>
              <span>Club Log carregado</span>
              <b>{fmt(clubSnap.records || 0)} QSOs</b>
              <small>
                {clubSnap.records
                  ? stamp(clubSnap.downloaded_at)
                  : 'Opcional: atualize em Fontes para corrigir a zona CQ'}
              </small>
            </div>
          </div>
        </>
      )}
      {legacyLotw && !advanced && (
        <Notice tone="warn">
          O LoTW desta instalação ainda está no formato antigo, somente
          confirmações. Volte em <b>Fontes</b>, atualize o LoTW e então gere o
          Master.
        </Notice>
      )}
      {advanced && (
        <>
          <Notice tone="warn">
            Modo avançado: use apenas se quiser testar arquivos externos
            diferentes dos snapshots já carregados.
          </Notice>
          <div className="u-master-files">
            <label>
              <span>Export QRZ</span>
              <b>{qrzFile?.name || 'Selecionar ADIF do QRZ'}</b>
              <input
                type="file"
                accept=".adi,.adif,.txt"
                onChange={(e) => {
                  setQrzFile(e.target.files?.[0] || null)
                  setReport(null)
                }}
              />
            </label>
            <label>
              <span>Export LoTW</span>
              <b>{lotwFile?.name || 'Selecionar lotwreport.adi'}</b>
              <input
                type="file"
                accept=".adi,.adif,.txt"
                onChange={(e) => {
                  setLotwFile(e.target.files?.[0] || null)
                  setReport(null)
                }}
              />
            </label>
          </div>
        </>
      )}
      <div className="u-master-actions">
        <Button disabled={!ready || !!busy} onClick={preview}>
          {busy === 'preview'
            ? 'Validando…'
            : advanced
              ? 'Validar arquivos externos'
              : 'Validar fontes carregadas'}
        </Button>
        <Button
          kind="secondary"
          disabled={!report?.safe_to_export || !!busy}
          onClick={exportMaster}
        >
          {busy === 'export' ? 'Gerando…' : 'Baixar Master seguro'}
        </Button>
        <Button
          kind="secondary"
          disabled={!report || !!busy}
          onClick={exportAudit}
        >
          {busy === 'audit' ? 'Gerando…' : 'Baixar auditoria CSV'}
        </Button>
        <button
          className="u-text-link"
          disabled={!!busy}
          onClick={toggleAdvanced}
        >
          {advanced
            ? 'usar fontes carregadas'
            : 'usar ADIFs externos (avançado)'}
        </button>
        {advanced && (
          <button className="u-text-danger" disabled={!!busy} onClick={clear}>
            limpar
          </button>
        )}
      </div>
      {msg && (
        <Notice
          tone={
            msg.startsWith('Erro')
              ? 'error'
              : report?.safe_to_export
                ? 'ok'
                : 'warn'
          }
        >
          {msg}
        </Notice>
      )}
      {report && (
        <>
          <div className="u-metrics static">
            <div>
              <span>QSOs no Master</span>
              <b>{fmt(merge.master_records)}</b>
              <small>
                {fmt(merge.matched_pairs)} pareados ·{' '}
                {fmt(
                  (merge.lotw_only_unconfirmed_excluded || 0) +
                    (merge.unreadable_calls_excluded || 0),
                )}{' '}
                deixados de fora
              </small>
            </div>
            <div>
              <span>Grids únicos</span>
              <b>{fmt(m.grids4)}</b>
              <small>guardrail de cobertura</small>
            </div>
            <div>
              <span>IOTAs</span>
              <b>{fmt(m.iota)}</b>
              <small>preservadas do melhor dado</small>
            </div>
            <div>
              <span>Conflitos críticos</span>
              <b>{fmt(conf.critical)}</b>
              <small>{fmt(merge.ambiguous_groups)} grupo(s) ambíguo(s)</small>
            </div>
          </div>
          <div className="u-master-was">
            <div>
              <span>FT8 · 10 m</span>
              <b>{fmt(m.ft8_10m_states)}/50</b>
            </div>
            <div>
              <span>FT8 · 12 m</span>
              <b>{fmt(m.ft8_12m_states)}/50</b>
            </div>
            <div>
              <span>FT8 · 15 m</span>
              <b>{fmt(m.ft8_15m_states)}/50</b>
            </div>
            <div>
              <span>Estados EUA</span>
              <b>{fmt(m.us_states_all)}/50</b>
            </div>
          </div>
          {regs.length > 0 && (
            <Card
              title="Exportação bloqueada"
              subtitle="O arquivo não será liberado enquanto alguma dimensão crítica ficar abaixo da melhor fonte."
            >
              <div className="u-master-problems">
                {regs.map((x, i) => (
                  <p key={i}>
                    <b>{x.metric}</b>
                    <span>
                      QRZ {x.qrz} · LoTW {x.lotw} · Master {x.master}
                    </span>
                  </p>
                ))}
              </div>
            </Card>
          )}
          {warnings.length > 0 && (
            <Card
              title="Alertas auditados"
              subtitle="Há diferenças entre as fontes que não podem ser preservadas simultaneamente sem duplicar ou falsificar um QSO."
            >
              <div className="u-master-problems">
                {warnings.map((x, i) => (
                  <p key={i}>
                    <b>{x.metric}</b>
                    <span>
                      QRZ {x.qrz} · LoTW {x.lotw} · Master {x.master}
                    </span>
                  </p>
                ))}
              </div>
              <p className="u-muted">
                Esses alertas não bloqueiam o Master porque a rotina prioriza
                integridade e mantém o conflito documentado no CSV.
              </p>
            </Card>
          )}
          {merge.ambiguous_groups > 0 && (
            <Notice tone="warn">
              {fmt(merge.ambiguous_groups)} grupo(s) têm mais de um pareamento
              possível. O QSO Manager preservou os registros separados e
              bloqueou a exportação segura para não inflar awards por
              duplicidade.
            </Notice>
          )}
          <div className="u-master-foot">
            <span>SHA-256 do Master</span>
            <code>{report.master_sha256}</code>
          </div>
        </>
      )}
    </div>
  )
}
