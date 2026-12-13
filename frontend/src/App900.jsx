import React, { useEffect, useState } from 'react'
import { NavIcon, RefreshIcon } from './components/icons.jsx'
import { ConfirmHost } from './components/ConfirmHost.jsx'
import { ThemeToggle } from './components/ThemeToggle.jsx'
import { Button, Notice } from './components/ui.jsx'
import { api } from './lib/api.js'
import { NAV } from './lib/constants.js'
import { fmt } from './lib/format.js'
import { useHashRoute } from './lib/route.js'
import { VERSION } from './lib/version.js'
import { InboxPage } from './pages/InboxPage.jsx'
import { IntegrityPage } from './pages/IntegrityPage.jsx'
import { LogPage } from './pages/LogPage.jsx'
import { Overview } from './pages/Overview.jsx'
import { QslPage } from './pages/QslPage.jsx'
import { SourcesPage } from './pages/SourcesPage.jsx'
import { ToolsPage } from './pages/ToolsPage.jsx'

const ROUTES = NAV.map(([id]) => id)

export default function App900() {
  const [page, setPage] = useHashRoute(ROUTES, 'overview')
  const [boot, setBoot] = useState({
      status: { providers: [] },
      dashboard: { summary: {} },
      workspace: { summary: {} },
      issues: { items: [], total: 0, counts: {} },
      qsl: { summary: {} },
    }),
    [busy, setBusy] = useState(false),
    [message, setMessage] = useState(''),
    [syncJob, setSyncJob] = useState(null),
    [indexing, setIndexing] = useState(true)
  async function refresh() {
    const b = await api('/api/product/bootstrap')
    setBoot(b)
    setIndexing(false)
    return b
  }
  useEffect(() => {
    let timer
    api('/api/product/status')
      .then((status) => setBoot((v) => ({ ...v, status })))
      .catch(() => {})
      .finally(() => {
        timer = setTimeout(
          () =>
            refresh().catch((e) => {
              setIndexing(false)
              setMessage('Erro ao analisar o workspace: ' + e.message)
            }),
          300,
        )
      })
    api('/api/product/sync-all/active')
      .then((r) => {
        if (r?.active && r.job) {
          setSyncJob(r.job)
          setBusy(true)
          pollSyncJob(r.job.job_id)
        }
      })
      .catch(() => {})
    return () => clearTimeout(timer)
  }, [])
  async function pollSyncJob(jobId) {
    try {
      while (true) {
        await new Promise((resolve) => setTimeout(resolve, 550))
        const job = await api(
          '/api/product/sync-all/' + encodeURIComponent(jobId),
        )
        setSyncJob(job)
        if (['completed', 'completed_with_errors'].includes(job.status)) {
          const failed = Number(job.failed || 0)
          setMessage(
            failed
              ? `Atualização concluída: ${job.succeeded} fonte(s) atualizada(s), ${failed} com falha.`
              : `Fontes atualizadas em paralelo: ${job.succeeded} concluída(s).`,
          )
          await refresh()
          setBusy(false)
          return
        }
      }
    } catch (e) {
      setMessage('Erro ao acompanhar atualização: ' + e.message)
      setBusy(false)
    }
  }
  async function syncProvider(provider) {
    if (busy) return
    setBusy(true)
    setMessage(provider + ': iniciando download em segundo plano…')
    try {
      const job = await api(
        '/api/product/sync/' + encodeURIComponent(provider) + '/start',
        { method: 'POST', body: '{}' },
      )
      setSyncJob(job)
      if (['completed', 'completed_with_errors'].includes(job.status)) {
        setBusy(false)
        return
      }
      await pollSyncJob(job.job_id)
    } catch (e) {
      setMessage('Erro: ' + e.message)
      setBusy(false)
      throw e
    }
  }
  async function syncAll() {
    if (busy) return
    setBusy(true)
    setMessage('Iniciando downloads paralelos…')
    try {
      const job = await api('/api/product/sync-all/start', {
        method: 'POST',
        body: '{}',
      })
      setSyncJob(job)
      if (['completed', 'completed_with_errors'].includes(job.status)) {
        setMessage('Nenhuma fonte remota configurada para atualizar.')
        setBusy(false)
        return
      }
      await pollSyncJob(job.job_id)
    } catch (e) {
      setMessage('Erro: ' + e.message)
      setBusy(false)
    }
  }
  async function refreshIssues() {
    try {
      const issues = await api('/api/product/issues?limit=500')
      setBoot((v) => ({ ...v, issues }))
    } catch (e) {
      setMessage('Erro: ' + e.message)
    }
  }
  async function refreshQsl() {
    try {
      setBoot((v) => ({
        ...v,
        qsl: { ...(v.qsl || {}), lazy: false, loading: true },
      }))
      const [qsl, issues] = await Promise.all([
        api('/api/product/qsl'),
        api('/api/product/issues?limit=500'),
      ])
      setBoot((v) => ({
        ...v,
        qsl: { ...qsl, lazy: false, loading: false },
        issues,
      }))
    } catch (e) {
      setBoot((v) => ({
        ...v,
        qsl: {
          ready: false,
          lazy: false,
          loading: false,
          summary: {},
          proposals: [],
        },
      }))
      setMessage('Erro: ' + e.message)
    }
  }
  function nav(n) {
    // Opening QSL triggers its lazy analysis through the effect below.
    setPage(n)
  }
  async function refreshAfterQslChange() {
    await refresh()
    await refreshQsl()
  }
  useEffect(() => {
    if (page === 'qsl' && boot.qsl?.lazy) refreshQsl()
  }, [page, boot.qsl?.lazy])
  return (
    <div className="u-app">
      <aside className="u-sidebar">
        <div className="u-brand">
          <div className="u-brand-mark">PU2BRU</div>
          <span>
            <b>QSO Manager</b>
            <small>PU2BRU · v{VERSION}</small>
          </span>
        </div>
        <nav aria-label="Principal">
          {NAV.map(([id, label]) => (
            <button
              key={id}
              className={page === id ? 'active' : ''}
              aria-current={page === id ? 'page' : undefined}
              onClick={() => nav(id)}
            >
              <i>
                <NavIcon id={id} />
              </i>
              <span>{label}</span>
              {id === 'inbox' && boot?.issues?.total > 0 && (
                <em>{boot.issues.total > 99 ? '99+' : boot.issues.total}</em>
              )}
            </button>
          ))}
        </nav>
        <ThemeToggle />
        <div className="u-sidebar-foot">
          <span className={boot ? 'ok' : ''} />
          <div>
            <b>{indexing ? 'Preparando índice' : 'Workspace pronto'}</b>
            <small>
              {indexing
                ? 'Fontes locais disponíveis'
                : `${fmt(boot.workspace?.summary?.reference_qsos)} QSOs no QRZ`}
            </small>
          </div>
        </div>
      </aside>
      <header className="u-mobile-top">
        <div>
          <b>QSO Manager</b>
          <small>PU2BRU · v{VERSION}</small>
        </div>
        <Button
          small
          disabled={busy}
          onClick={syncAll}
          aria-label="Atualizar todas as fontes"
        >
          <RefreshIcon />
        </Button>
      </header>
      <main className="u-main">
        {message && (
          <Notice tone={message.startsWith('Erro') ? 'error' : 'info'}>
            {message}
            <button
              className="u-close"
              onClick={() => setMessage('')}
              aria-label="Fechar aviso"
            >
              ×
            </button>
          </Notice>
        )}
        {!boot && (
          <div className="u-loading-screen">
            <div className="u-pulse">PU2BRU</div>
            <h2>Montando seu workspace…</h2>
            <p>Validando banco local, frontend e fontes.</p>
          </div>
        )}
        {boot && (
          <>
            {indexing && (
              <Notice>
                Interface disponível. Reconciliando os QSOs ativos em segundo
                plano…
              </Notice>
            )}
            {page === 'overview' && (
              <Overview
                boot={boot}
                navigate={nav}
                syncAll={syncAll}
                busy={busy}
                syncJob={syncJob}
              />
            )}{' '}
            {page === 'log' && <LogPage workspace={boot.workspace} />}{' '}
            {page === 'inbox' && (
              <InboxPage issues={boot.issues} onRefresh={refreshIssues} />
            )}{' '}
            {page === 'integrity' && <IntegrityPage />}{' '}
            {page === 'qsl' && (
              <QslPage
                qsl={boot.qsl}
                onRefresh={refreshQsl}
                onChanged={refreshAfterQslChange}
                setGlobalMessage={setMessage}
              />
            )}{' '}
            {page === 'sources' && (
              <SourcesPage
                status={boot.status}
                workspace={boot.workspace}
                onChanged={refresh}
                setGlobalMessage={setMessage}
                onSyncAll={syncAll}
                onSyncProvider={syncProvider}
                syncJob={syncJob}
                globalBusy={busy}
              />
            )}{' '}
            {page === 'tools' && (
              <ToolsPage
                workspace={boot.workspace}
                status={boot.status}
                setGlobalMessage={setMessage}
              />
            )}
          </>
        )}
      </main>
      <ConfirmHost />
      <nav className="u-bottom">
        {NAV.map(([id, label]) => (
          <button
            key={id}
            className={page === id ? 'active' : ''}
            onClick={() => nav(id)}
          >
            <i>
              <NavIcon id={id} />
            </i>
            <span>{label}</span>
            {id === 'inbox' && boot?.issues?.total > 0 && (
              <em>{boot.issues.total > 99 ? '99+' : boot.issues.total}</em>
            )}
          </button>
        ))}
      </nav>
    </div>
  )
}
