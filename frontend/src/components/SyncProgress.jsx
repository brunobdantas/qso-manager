import React from 'react'
import { Notice } from './ui.jsx'
import { fmt } from '../lib/format.js'

export function SyncProgress({ job }) {
  if (!job) return null
  const rows = Object.values(job.providers || {}).filter((x) => x.configured)
  const finished = ['completed', 'completed_with_errors'].includes(job.status)
  const statusLabel = (x) =>
    ({
      queued: 'na fila',
      running: 'baixando',
      success: 'concluído',
      failed: 'falhou',
      skipped: 'ignorado',
    })[x] || x
  return (
    <section className="u-sync-progress">
      <div className="u-sync-progress-head">
        <div>
          <b>
            {finished
              ? 'Atualização concluída'
              : 'Atualizando fontes em paralelo'}
          </b>
          <small>
            {job.completed || 0} de {job.total || 0} fontes · até{' '}
            {job.parallelism || 0} downloads simultâneos
          </small>
        </div>
        <strong>{job.progress || 0}%</strong>
      </div>
      <div className="u-progress-track">
        <i style={{ width: (job.progress || 0) + '%' }} />
      </div>
      <div className="u-sync-provider-list">
        {rows.map((x) => (
          <div key={x.provider} className={'state-' + x.status}>
            <span className="u-sync-state" />
            <b>{x.label || x.provider}</b>
            <small>
              {x.status === 'success'
                ? fmt(x.records) + ' registros'
                : x.status === 'failed'
                  ? x.error || 'falha'
                  : x.status === 'running' && x.loaded_records > 0
                    ? fmt(x.loaded_records) +
                      ' registros · ' +
                      fmt(x.pages) +
                      ' páginas'
                    : statusLabel(x.status)}
            </small>
            {x.duration_ms != null && x.status === 'success' && (
              <em>{(x.duration_ms / 1000).toFixed(1)}s</em>
            )}
          </div>
        ))}
      </div>
      {finished && job.failed > 0 && (
        <Notice tone="warn">
          {job.failed} fonte(s) falharam. As demais foram preservadas e
          atualizadas normalmente.
        </Notice>
      )}
    </section>
  )
}
