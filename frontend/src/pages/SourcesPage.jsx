import React, { useState } from 'react'
import { ConnectionModal } from '../components/ConnectionModal.jsx'
import { SyncProgress } from '../components/SyncProgress.jsx'
import { Badge, Button, Card, PageHead } from '../components/ui.jsx'
import { api } from '../lib/api.ts'
import { dt, fmt } from '../lib/format.ts'
import { confirmAction } from '../lib/confirm.ts'
import { sourceKindLabel } from '../lib/labels.ts'

export function SourcesPage({
  status,
  workspace,
  onChanged,
  setGlobalMessage,
  onSyncAll,
  onSyncProvider,
  syncJob,
  globalBusy,
}) {
  const [config, setConfig] = useState(null),
    [busy, setBusy] = useState('')
  const providers = status?.providers || []
  async function sync(p) {
    setBusy(p)
    try {
      await onSyncProvider(p)
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setBusy('')
    }
  }
  async function importAdif(p, file) {
    if (!file) return
    if (
      p === 'WRL' &&
      !(await confirmAction({
        title: 'Importar exportação completa do WRL',
        confirmLabel: 'Importar',
        message:
          'Confirma que este arquivo é a EXPORTAÇÃO COMPLETA do World Radio League? Uma exportação parcial não serve para conciliação. O snapshot anterior será preservado em backup.',
      }))
    )
      return
    setBusy(p)
    try {
      const r = await api('/api/product/sources/' + p + '/adif', {
        method: 'PUT',
        body: JSON.stringify({
          content: await file.text(),
          filename: file.name,
        }),
      })
      setGlobalMessage(
        `${p}: ${fmt(r.records)} QSOs importados de ${file.name}.`,
      )
      await onChanged()
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setBusy('')
    }
  }
  async function updateHrdlog() {
    setBusy('HRDLOG')
    try {
      const plan = await api('/api/product/hrdlog/plan?limit=500')
      if (!plan.safe_missing) {
        setGlobalMessage(
          'HRDLog já está alinhado com o estado conhecido do QRZ.',
        )
        return
      }
      if (
        !(await confirmAction({
          title: 'Enviar ao HRDLog.net',
          confirmLabel: 'Enviar',
          message: `Enviar ${plan.candidates.length} QSO(s) seguros ao HRDLog.net?`,
        }))
      )
        return
      const r = await api('/api/product/hrdlog/push', {
        method: 'POST',
        body: JSON.stringify({ confirm: true, limit: 500 }),
      })
      setGlobalMessage(
        `HRDLog: ${fmt(r.sent_or_already_remote)} atualizados; ${fmt(r.errors?.length)} erro(s).`,
      )
      await onChanged()
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setBusy('')
    }
  }
  async function clear(p) {
    if (
      !(await confirmAction({
        title: 'Apagar snapshot local',
        confirmLabel: 'Apagar snapshot',
        message: `Apagar somente o snapshot local de ${p}? Nada será removido na plataforma remota.`,
      }))
    )
      return
    setBusy(p)
    try {
      await api('/api/product/sources/' + p + '/snapshot', {
        method: 'DELETE',
      })
      setGlobalMessage(`${p}: snapshot local removido.`)
      await onChanged()
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setBusy('')
    }
  }
  async function setScope(p) {
    const next = p.participates === false ? 'ACTIVE' : 'OUT_OF_SCOPE'
    setBusy('scope-' + p.provider)
    try {
      await api('/api/product/sources/' + p.provider + '/scope', {
        method: 'PUT',
        body: JSON.stringify({ scope: next }),
      })
      setGlobalMessage(
        next === 'ACTIVE'
          ? `${p.label}: incluído novamente na comparação.`
          : `${p.label}: preservado, mas fora da comparação.`,
      )
      await onChanged()
    } catch (e) {
      setGlobalMessage('Erro: ' + e.message)
    } finally {
      setBusy('')
    }
  }
  return (
    <>
      <PageHead
        eyebrow="FONTES"
        title="Uma central para todas as conexões."
        subtitle="Conexão, estado de leitura e participação na comparação são controles independentes."
        action={
          <Button disabled={globalBusy || !!busy} onClick={onSyncAll}>
            {globalBusy ? 'Atualizando…' : 'Atualizar todas'}
          </Button>
        }
      />
      {syncJob && <SyncProgress job={syncJob} />}
      <div className="u-source-grid">
        {providers.map((p) => (
          <Card
            key={p.provider}
            title={p.label}
            subtitle={p.note}
            action={<span className={'u-dot ' + (p.configured ? 'ok' : '')} />}
          >
            <div className="u-source-number">
              <b>
                {fmt(
                  workspace?.source_counts?.[p.provider]?.comparable_records ??
                    p.snapshot?.records,
                )}
              </b>
              <span>
                {workspace?.source_counts?.[p.provider]
                  ? 'QSOs comparáveis'
                  : 'registros brutos'}
              </span>
              {workspace?.source_counts?.[p.provider] && (
                <>
                  <small>
                    {fmt(workspace.source_counts[p.provider].raw_records)}{' '}
                    registros brutos
                    {workspace.source_counts[p.provider].excluded_swl > 0 && (
                      <>
                        {' '}
                        ·{' '}
                        {fmt(
                          workspace.source_counts[p.provider].excluded_swl,
                        )}{' '}
                        SWL fora da comparação
                      </>
                    )}
                    {workspace.source_counts[p.provider].unclassified_records >
                      0 && (
                      <>
                        {' '}
                        ·{' '}
                        {fmt(
                          workspace.source_counts[p.provider]
                            .unclassified_records,
                        )}{' '}
                        não classificáveis
                      </>
                    )}
                  </small>
                  {workspace.source_counts[p.provider].matched != null && (
                    <small>
                      {fmt(workspace.source_counts[p.provider].matched)}{' '}
                      pareados com QRZ ·{' '}
                      {fmt(workspace.source_counts[p.provider].missing)}{' '}
                      faltantes ·{' '}
                      {fmt(workspace.source_counts[p.provider].extra)} extras
                    </small>
                  )}
                </>
              )}
              <small>Atualizado: {dt(p.snapshot?.downloaded_at)}</small>
            </div>
            <div className="u-source-tags">
              <Badge>{sourceKindLabel(p.source_kind)}</Badge>
              <Badge tone={p.participates === false ? 'neutral' : 'ok'}>
                {p.participates === false
                  ? 'fora do escopo'
                  : 'comparação ativa'}
              </Badge>
              <Badge tone={p.read_state === 'READY' ? 'ok' : 'neutral'}>
                leitura:{' '}
                {p.read_state === 'READY'
                  ? 'pronta'
                  : p.read_state === 'OUT_OF_SCOPE'
                    ? 'ignorada'
                    : 'aguardando'}
              </Badge>
              {p.comparison_role === 'qsl_evidence' && (
                <Badge tone="ok">evidência QSL</Badge>
              )}
              {p.provider === 'QRZ' && <Badge tone="truth">referência</Badge>}
            </div>
            <div className="u-source-actions">
              {!['HRD'].includes(p.provider) && (
                <Button kind="secondary" small onClick={() => setConfig(p)}>
                  {p.configured ? 'Conexão' : 'Configurar'}
                </Button>
              )}
              {p.provider === 'HRD' && (
                <label className="u-file">
                  {p.configured ? 'Substituir ADIF' : 'Importar ADIF'}
                  <input
                    type="file"
                    accept=".adi,.adif,.txt"
                    onChange={(e) => {
                      importAdif('HRD', e.target.files?.[0])
                      e.target.value = ''
                    }}
                  />
                </label>
              )}
              {p.provider === 'WRL' && (
                <label className="u-file">
                  Importar ADIF completo
                  <input
                    type="file"
                    accept=".adi,.adif,.txt"
                    onChange={(e) => {
                      importAdif('WRL', e.target.files?.[0])
                      e.target.value = ''
                    }}
                  />
                </label>
              )}
              {p.provider === 'HRDLOG' && (
                <label className="u-file">
                  Reconciliar ADIF
                  <input
                    type="file"
                    accept=".adi,.adif,.txt"
                    onChange={(e) => {
                      importAdif('HRDLOG', e.target.files?.[0])
                      e.target.value = ''
                    }}
                  />
                </label>
              )}
              {p.provider === 'HRDLOG' ? (
                <Button
                  small
                  disabled={
                    globalBusy ||
                    busy === p.provider ||
                    !p.configured ||
                    !p.snapshot?.downloaded_at
                  }
                  onClick={updateHrdlog}
                >
                  {busy === p.provider ? 'Processando…' : 'Atualizar online'}
                </Button>
              ) : (
                p.capabilities?.read &&
                p.source_kind !== 'local_adif' && (
                  <Button
                    small
                    disabled={
                      globalBusy || busy === p.provider || !p.configured
                    }
                    onClick={() => sync(p.provider)}
                  >
                    {busy === p.provider ? 'Atualizando…' : 'Atualizar'}
                  </Button>
                )
              )}
              {p.comparison_role === 'log' && p.provider !== 'QRZ' && (
                <Button
                  kind="secondary"
                  small
                  disabled={busy === 'scope-' + p.provider}
                  onClick={() => setScope(p)}
                >
                  {p.participates === false
                    ? 'Incluir na comparação'
                    : 'Retirar da comparação'}
                </Button>
              )}
              {p.snapshot?.records > 0 && (
                <button
                  className="u-text-danger"
                  disabled={globalBusy || busy === p.provider}
                  onClick={() => clear(p.provider)}
                >
                  limpar cópia local
                </button>
              )}
            </div>
          </Card>
        ))}
      </div>
      {config && (
        <ConnectionModal
          source={config}
          onClose={() => setConfig(null)}
          onChanged={async () => {
            await onChanged()
            setConfig(null)
          }}
        />
      )}
    </>
  )
}
