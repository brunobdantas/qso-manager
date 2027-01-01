import React, { useEffect, useMemo, useState } from 'react'
import { useQueryClient } from '@tanstack/react-query'
import { Search } from 'lucide-react'
import { NavIcon, RefreshIcon } from './components/icons.jsx'
import {
  CommandPalette,
  openCommandPalette,
} from './components/CommandPalette.tsx'
import { ConfirmHost } from './components/ConfirmHost.jsx'
import { StatusBar } from './components/StatusBar.tsx'
import { ToastHost } from './components/ToastHost.tsx'
import { toast } from './lib/toast.ts'
import { QsoDrawer } from './components/QsoDrawer.jsx'
import { ThemeToggle } from './components/ThemeToggle.jsx'
import { Button, Notice } from './components/ui.jsx'
import { api } from './lib/api.ts'
import { NAV } from './lib/constants.ts'
import { fmt } from './lib/format.ts'
import { useHashRoute } from './lib/route.ts'
import { VERSION } from './lib/version.js'
import { LogPage } from './pages/LogPage.jsx'
import { Overview } from './pages/Overview.jsx'
import { ReconcilePage } from './pages/ReconcilePage.jsx'
import { QslPage } from './pages/QslPage.jsx'
import { SourcesPage } from './pages/SourcesPage.jsx'
import { ToolsPage } from './pages/ToolsPage.jsx'
import { Skeleton, SkeletonRows } from './components/Skeleton.tsx'

// 'integrity' is the Integridade tab of Conciliação; it keeps its own URL.
const ROUTES = [...NAV.map(([id]) => id), 'integrity']
// Global feedback goes to toasts; pages receive it as setGlobalMessage.
const setMessage = (text) => toast(text)
const navOf = (page) => (page === 'integrity' ? 'inbox' : page)

export default function App900() {
  const [page, setPage] = useHashRoute(ROUTES, 'overview')
  const queryClient = useQueryClient()
  const [boot, setBoot] = useState({
      status: { providers: [] },
      dashboard: { summary: {} },
      workspace: { summary: {} },
      issues: { items: [], total: 0, counts: {} },
      qsl: { summary: {} },
    }),
    [busy, setBusy] = useState(false),
    [syncJob, setSyncJob] = useState(null),
    [indexing, setIndexing] = useState(true),
    [paletteQso, setPaletteQso] = useState(null)
  async function refresh() {
    const b = await api('/api/product/bootstrap')
    setBoot(b)
    setIndexing(false)
    // The Log, the queue and the QSL list come from the same snapshots.
    queryClient.invalidateQueries()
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
          return job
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
      return await pollSyncJob(job.job_id)
    } catch (e) {
      setMessage('Erro: ' + e.message)
      setBusy(false)
    }
  }
  async function refreshIssues() {
    try {
      const [issues, checks] = await Promise.all([
        api('/api/product/issues?limit=50'),
        api('/api/product/checks'),
      ])
      queryClient.invalidateQueries({ queryKey: ['issues'] })
      setBoot((v) => ({ ...v, issues, checks }))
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
        api('/api/product/qsl?limit=1'),
        api('/api/product/issues?limit=50'),
      ])
      queryClient.invalidateQueries({ queryKey: ['qsl-proposals'] })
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
  const paletteActions = useMemo(
    () => [
      { id: 'sync', label: 'Atualizar todas as fontes', run: () => syncAll() },
      {
        id: 'recalc',
        label: 'Recalcular conciliação',
        run: () => {
          setPage('inbox')
          refreshIssues()
        },
      },
    ],
    // syncAll and refreshIssues read current state when they run.
    // eslint-disable-next-line react-hooks/exhaustive-deps
    [],
  )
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
        <button
          type="button"
          className="u-cmdk-trigger"
          onClick={openCommandPalette}
        >
          <Search size={15} aria-hidden="true" />
          Buscar
          <kbd>Ctrl K</kbd>
        </button>
        <nav aria-label="Principal">
          {NAV.map(([id, label]) => (
            <button
              key={id}
              className={navOf(page) === id ? 'active' : ''}
              aria-current={navOf(page) === id ? 'page' : undefined}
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
        <div className="u-mobile-actions">
          <ThemeToggle />
          <button
            type="button"
            className="u-theme-toggle"
            onClick={openCommandPalette}
            aria-label="Buscar QSO ou ação"
          >
            <Search size={16} aria-hidden="true" />
          </button>
          <Button
            small
            disabled={busy}
            onClick={syncAll}
            aria-label="Atualizar todas as fontes"
          >
            <RefreshIcon />
          </Button>
        </div>
      </header>
      <main className="u-main">
        {!boot && (
          <div className="u-loading-screen" role="status">
            <Skeleton width="38%" height={30} />
            <Skeleton width="62%" />
            <div className="u-skel-cards">
              <Skeleton height={96} radius={12} />
              <Skeleton height={96} radius={12} />
              <Skeleton height={96} radius={12} />
            </div>
            <SkeletonRows rows={5} label="Montando seu workspace" />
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
                indexing={indexing}
                navigate={nav}
                syncAll={syncAll}
                busy={busy}
                syncJob={syncJob}
              />
            )}{' '}
            {page === 'log' && <LogPage workspace={boot.workspace} />}{' '}
            {(page === 'inbox' || page === 'integrity') && (
              <ReconcilePage
                tab={page === 'integrity' ? 'integrity' : 'queue'}
                issues={boot.issues}
                checks={boot.checks}
                onRefresh={refreshIssues}
                navigate={nav}
              />
            )}{' '}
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
        {boot && (
          <StatusBar
            status={boot.status}
            issues={boot.issues}
            syncJob={syncJob}
            busy={busy}
            onSyncAll={syncAll}
            navigate={nav}
          />
        )}
      </main>
      <CommandPalette
        nav={NAV}
        actions={paletteActions}
        navigate={nav}
        onOpenQso={setPaletteQso}
      />
      {paletteQso && (
        <QsoDrawer logicalId={paletteQso} onClose={() => setPaletteQso(null)} />
      )}
      <ConfirmHost />
      <ToastHost />
      <nav className="u-bottom">
        {NAV.map(([id, label]) => (
          <button
            key={id}
            className={navOf(page) === id ? 'active' : ''}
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
