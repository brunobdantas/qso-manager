import React from 'react'
import { SyncProgress } from '../components/SyncProgress.jsx'
import { Button, Card } from '../components/ui.jsx'
import { fmt, short, sourceCountLabel } from '../lib/format.js'

export function Overview({ boot, navigate, syncAll, busy, syncJob }) {
  const summary = boot?.dashboard?.summary || {},
    counts = boot?.issues?.counts || {},
    providers = boot?.status?.providers || []
  const scoped = providers.filter((p) => p.participates !== false),
    configured = scoped.filter((p) => p.configured).length
  return (
    <>
      <div className="u-hero">
        <div>
          <small>QRZ · REFERÊNCIA OPERACIONAL</small>
          <h1>{fmt(summary.reference_qsos)} QSOs no QRZ</h1>
          <p>
            {fmt(summary.observed_logical_qsos)} contatos lógicos observados nas
            fontes ativas; {fmt(summary.external_observations)} ainda não têm
            pareamento seguro no QRZ.
          </p>
          <div className="u-hero-actions">
            <Button onClick={() => navigate('inbox')}>
              Revisar pendências
            </Button>
            <Button kind="secondary" disabled={busy} onClick={syncAll}>
              {busy ? 'Atualizando…' : 'Atualizar tudo'}
            </Button>
          </div>
        </div>
        <div className="u-health">
          <span>Fontes ativas</span>
          <b>
            {configured}/{scoped.length}
          </b>
          <small>configuradas ou carregadas</small>
          <i className={configured ? 'ok' : ''} />
        </div>
      </div>
      {syncJob && <SyncProgress job={syncJob} />}
      <div className="u-metrics">
        <button onClick={() => navigate('log')}>
          <span>QSOs multifonte</span>
          <b>{fmt(summary.multi_source)}</b>
          <small>presentes em mais de uma fonte</small>
        </button>
        <button onClick={() => navigate('inbox')}>
          <span>Ausências</span>
          <b>{fmt(counts.missing)}</b>
          <small>QSOs que pedem revisão</small>
        </button>
        <button onClick={() => navigate('inbox')}>
          <span>Divergências</span>
          <b>{fmt(counts.differences)}</b>
          <small>sem ruído apenas informativo</small>
        </button>
        <button onClick={() => navigate('qsl')}>
          <span>Com evidência QSL</span>
          <b>{fmt(counts.qsl)}</b>
          <small>não entram como pendência</small>
        </button>
      </div>
      <div className="u-two">
        <Card
          title="Próximas ações"
          subtitle="O sistema prioriza decisões, não telas."
        >
          <div className="u-actions-list">
            <button onClick={() => navigate('inbox')}>
              <i>01</i>
              <span>
                <b>Resolver o que está divergente</b>
                <small>
                  {fmt(boot?.issues?.total || 0)} QSO(s) na caixa de entrada
                </small>
              </span>
              <em>›</em>
            </button>
            <button onClick={() => navigate('sources')}>
              <i>02</i>
              <span>
                <b>Manter as fontes frescas</b>
                <small>Veja autenticação, cobertura e última atualização</small>
              </span>
              <em>›</em>
            </button>
            <button onClick={() => navigate('tools')}>
              <i>03</i>
              <span>
                <b>Auditar e proteger o log</b>
                <small>Comparação ADIF, exportação, backup e atividade</small>
              </span>
              <em>›</em>
            </button>
          </div>
        </Card>
        <Card
          title="Cobertura das fontes"
          subtitle="Escopo e estado de leitura ficam separados da configuração."
        >
          <div className="u-source-mini">
            {providers.map((p) => (
              <button key={p.provider} onClick={() => navigate('sources')}>
                <i className={p.configured ? 'ok' : ''}>{short(p.provider)}</i>
                <span>
                  <b>{p.label}</b>
                  <small>
                    {p.participates === false
                      ? 'fora do escopo'
                      : p.configured
                        ? sourceCountLabel(
                            p,
                            boot?.workspace?.source_counts?.[p.provider],
                          )
                        : 'não configurado'}
                  </small>
                </span>
              </button>
            ))}
          </div>
        </Card>
      </div>
    </>
  )
}
