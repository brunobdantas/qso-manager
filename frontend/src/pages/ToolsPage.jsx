import React, { useEffect, useState } from 'react'
import { Badge, Button, Card, Empty, PageHead } from '../components/ui.jsx'
import { api, downloadBlob } from '../lib/api.ts'
import { dt, fmt, short, sourceCountLabel } from '../lib/format.ts'
import { VERSION } from '../lib/version.js'
import { AdvancedCompare } from './tools/AdvancedCompare.jsx'
import { AwardMaster } from './tools/AwardMaster.jsx'
import { routeParams } from '../lib/route.ts'
import { confirmAction } from '../lib/confirm.ts'

const TABS = [
  ['compare', 'Comparar ADIF'],
  ['award', 'Master para awards'],
  ['backup', 'Importar & exportar'],
  ['activity', 'Atividade'],
  ['security', 'Segurança & diagnóstico'],
]

export function ToolsPage({ workspace, status, setGlobalMessage }) {
  const [tab, setTab] = useState(() =>
      TABS.some(([id]) => id === routeParams()[0])
        ? routeParams()[0]
        : 'compare',
    ),
    [activity, setActivity] = useState([]),
    [diagnostics, setDiagnostics] = useState(null),
    [busy, setBusy] = useState(false)
  async function loadActivity() {
    try {
      setActivity(await api('/api/qso-manager/activity?limit=300'))
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    }
  }
  async function loadDiagnostics() {
    try {
      setDiagnostics(await api('/api/product/diagnostics'))
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    }
  }
  useEffect(() => {
    if (tab === 'activity') loadActivity()
    if (tab === 'security') loadDiagnostics()
  }, [tab])
  async function exportReference() {
    setBusy(true)
    try {
      const response = await fetch('/api/product/export/reference')
      if (!response.ok) {
        let x = {}
        try {
          x = await response.json()
        } catch {}
        throw new Error(x.detail || 'Falha no backup QRZ')
      }
      const disposition = response.headers.get('content-disposition') || ''
      const m = /filename="?([^";]+)"?/i.exec(disposition)
      const count = response.headers.get('x-qso-records')
      downloadBlob(
        m?.[1] || `PU2BRU-QRZ-REFERENCIA-v${VERSION}.adi`,
        await response.blob(),
      )
      setGlobalMessage(
        `${fmt(count)} QSOs do QRZ exportados sem incorporar registros externos.`,
      )
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setBusy(false)
    }
  }
  async function exportAll() {
    if (
      !(await confirmAction({
        title: 'Exportar união bruta',
        confirmLabel: 'Exportar mesmo assim',
        message:
          'Esta união inclui observações externas ainda não pareadas no QRZ e não deve substituir seu log principal. Continuar?',
      }))
    )
      return
    setBusy(true)
    try {
      const ids = await api('/api/qso-manager/ids?limit=50000')
      if (!ids.ids?.length) throw new Error('Nenhum QSO observado disponível')
      const filename = `PU2BRU-QSO-Manager-UNIAO-BRUTA-v${VERSION}.adi`
      const response = await fetch('/api/qso-manager/export', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ logical_ids: ids.ids, filename }),
      })
      if (!response.ok)
        throw new Error((await response.json()).detail || 'Falha no export')
      downloadBlob(filename, await response.blob())
      setGlobalMessage(
        `${fmt(ids.ids.length)} observações exportadas para auditoria.`,
      )
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setBusy(false)
    }
  }
  async function exportDiagnostics() {
    const d = diagnostics || (await api('/api/product/diagnostics'))
    downloadBlob(
      'PU2BRU-QSO-Manager-diagnostico.json',
      JSON.stringify(d, null, 2),
      'application/json;charset=utf-8',
    )
  }
  return (
    <>
      <PageHead
        eyebrow="FERRAMENTAS"
        title="Tudo que é avançado, em um único lugar."
        subtitle="O fluxo principal fica limpo. Auditoria, exportações e diagnóstico continuam acessíveis sem espalhar a navegação."
      />
      <div className="u-tool-tabs">
        {TABS.map((x) => (
          <button
            key={x[0]}
            className={tab === x[0] ? 'active' : ''}
            onClick={() => setTab(x[0])}
          >
            {x[1]}
          </button>
        ))}
      </div>
      {tab === 'compare' && <AdvancedCompare />}
      {tab === 'award' && <AwardMaster status={status} />}
      {tab === 'backup' && (
        <div className="u-two">
          <Card
            title="Backup fiel da referência"
            subtitle="Exporta somente o snapshot do QRZ. É a opção segura para restauração e migração."
          >
            <div className="u-backup-big">
              <b>{fmt(workspace?.summary?.reference_qsos)}</b>
              <span>QSOs no QRZ</span>
            </div>
            <Button disabled={busy} onClick={exportReference}>
              {busy ? 'Gerando…' : 'Baixar backup do QRZ'}
            </Button>
            <Button kind="secondary" disabled={busy} onClick={exportAll}>
              Exportar união bruta para auditoria
            </Button>
          </Card>
          <Card
            title="Fontes manuais"
            subtitle="HRD e HRDLog usam ADIF quando uma leitura remota completa não existe."
          >
            <div className="u-source-mini">
              {(status?.providers || [])
                .filter((p) => ['HRD', 'HRDLOG'].includes(p.provider))
                .map((p) => (
                  <div key={p.provider}>
                    <i className={p.configured ? 'ok' : ''}>
                      {short(p.provider)}
                    </i>
                    <span>
                      <b>{p.label}</b>
                      <small>
                        {p.participates === false ? 'fora do escopo · ' : ''}
                        {sourceCountLabel(
                          p,
                          workspace?.source_counts?.[p.provider],
                        )}{' '}
                        · {dt(p.snapshot?.downloaded_at)}
                      </small>
                    </span>
                  </div>
                ))}
            </div>
            <p className="u-muted">
              A importação é feita na página Fontes, onde a cobertura e o efeito
              de cada arquivo ficam explícitos.
            </p>
          </Card>
        </div>
      )}
      {tab === 'activity' && (
        <Card
          title="Histórico de atividade"
          subtitle="Sincronizações, exportações e ações em lote registradas pelo workspace."
        >
          {!activity.length ? (
            <Empty title="Sem atividade registrada" />
          ) : (
            <div className="u-activity">
              {activity.map((x, i) => (
                <article key={x.id || i}>
                  <Badge>{x.kind || x.type || 'EVENTO'}</Badge>
                  <div>
                    <b>{x.summary || x.message || x.action || 'Atividade'}</b>
                    <small>{dt(x.at || x.created_at || x.timestamp)}</small>
                  </div>
                </article>
              ))}
            </div>
          )}
        </Card>
      )}
      {tab === 'security' && (
        <div className="u-two">
          <Card
            title="Credenciais"
            subtitle="Nenhuma chave é exposta em texto aberto pela interface."
          >
            <div className="u-security-list">
              {(status?.providers || [])
                .filter((p) => p.source_kind !== 'local_adif')
                .map((p) => (
                  <div key={p.provider}>
                    <span className={'u-dot ' + (p.configured ? 'ok' : '')} />
                    <b>{p.label}</b>
                    <small>
                      {p.configured ? 'configurada' : 'não configurada'}
                    </small>
                  </div>
                ))}
            </div>
          </Card>
          <Card
            title="Diagnóstico do produto"
            subtitle="Estado mínimo para suporte e validação, sem incluir segredos."
          >
            <div className="u-diagnostic">
              <p>
                <span>Versão</span>
                <b>{diagnostics?.version || VERSION}</b>
              </p>
              <p>
                <span>Windows</span>
                <b>
                  {diagnostics?.windows_production_ready
                    ? 'produção'
                    : 'verificar'}
                </b>
              </p>
              <p>
                <span>Android</span>
                <b>{diagnostics?.android_stage || 'preview'}</b>
              </p>
              <p>
                <span>QSOs no QRZ</span>
                <b>{fmt(diagnostics?.workspace?.summary?.reference_qsos)}</b>
              </p>
              <p>
                <span>Observações lógicas</span>
                <b>
                  {fmt(diagnostics?.workspace?.summary?.observed_logical_qsos)}
                </b>
              </p>
            </div>
            <Button kind="secondary" onClick={exportDiagnostics}>
              Baixar diagnóstico JSON
            </Button>
          </Card>
        </div>
      )}
    </>
  )
}
