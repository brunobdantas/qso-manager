import { useEffect, useState } from 'react'
import { RefreshIcon } from './icons.jsx'
import { providerName } from '../lib/format.ts'
import { relativeTime } from '../lib/toast.ts'
import type { NavId } from '../lib/constants.ts'
import type {
  IssuesResponse,
  ProviderStatus,
  StatusResponse,
  SyncJob,
} from '../types/domain.ts'

// Always-visible strip with the freshness of every source, the running sync
// and how much is waiting in Conciliação.

export function sourceDot(p: Partial<ProviderStatus>): string {
  if (!p.configured) return 'muted'
  if (p.read_state === 'NOT_LOADED') return 'warn'
  return 'ok'
}

interface StatusBarProps {
  status?: StatusResponse | null
  issues?: Partial<IssuesResponse> | null
  syncJob?: SyncJob | null
  busy?: boolean
  onSyncAll: () => void
  navigate: (id: NavId) => void
}

export function StatusBar({
  status,
  issues,
  syncJob,
  busy,
  onSyncAll,
  navigate,
}: StatusBarProps) {
  const [now, setNow] = useState(() => Date.now())
  useEffect(() => {
    const t = setInterval(() => setNow(Date.now()), 60000)
    return () => clearInterval(t)
  }, [])
  const sources = (status?.providers || []).filter(
    (p) => p.participates !== false && p.configured,
  )
  const running =
    syncJob &&
    !['completed', 'completed_with_errors', 'failed'].includes(syncJob.status)
  const pending = Number(issues?.total || 0)
  return (
    <footer className="u-statusbar" aria-label="Status das fontes">
      <div className="u-statusbar-sources">
        {sources.length ? (
          sources.map((p) => (
            <span
              key={p.provider}
              className="u-statusbar-source"
              title={`${providerName(p.provider)}: atualizado ${relativeTime(p.snapshot?.downloaded_at, now)}`}
            >
              <span className={'u-status-dot ' + sourceDot(p)} />
              {providerName(p.provider)}
              <small>{relativeTime(p.snapshot?.downloaded_at, now)}</small>
            </span>
          ))
        ) : (
          <span className="u-muted">Nenhuma fonte configurada</span>
        )}
      </div>
      {running && (
        <span className="u-statusbar-job" role="status">
          Atualizando {syncJob.completed || 0} de {syncJob.total || 0} fontes…
        </span>
      )}
      {pending > 0 && (
        <button
          type="button"
          className="u-statusbar-link"
          onClick={() => navigate('inbox')}
        >
          {pending} na Conciliação
        </button>
      )}
      <button
        type="button"
        className="u-statusbar-sync"
        onClick={onSyncAll}
        disabled={busy}
        aria-label="Atualizar todas as fontes"
      >
        <RefreshIcon size={14} />
        <span>{busy ? 'Atualizando…' : 'Atualizar tudo'}</span>
      </button>
    </footer>
  )
}
