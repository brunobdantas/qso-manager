import React, { useEffect, useState } from 'react'
import { Badge, Notice } from './ui.jsx'
import { api } from '../lib/api.ts'
import { short } from '../lib/format.ts'
import { useDialog } from '../lib/useDialog.js'
import { Skeleton, SkeletonRows } from './Skeleton.tsx'

export function QsoDrawer({ logicalId, onClose }) {
  const [data, setData] = useState(null),
    [msg, setMsg] = useState('')
  const dialog = useDialog(onClose)
  useEffect(() => {
    let alive = true
    api('/api/product/log/' + encodeURIComponent(logicalId))
      .then((x) => alive && setData(x))
      .catch((e) => alive && setMsg(e.message))
    return () => {
      alive = false
    }
  }, [logicalId])
  return (
    <div
      className="u-drawer-bg"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <aside className="u-drawer" aria-label="Detalhe do QSO" {...dialog}>
        <div className="u-drawer-head">
          <div>
            <small>DETALHE DO QSO</small>
            <h2>{data?.call || <Skeleton width={140} height={26} />}</h2>
            {data && (
              <p>
                {data.date} {data.time} · {data.band} · {data.mode}
              </p>
            )}
          </div>
          <button onClick={onClose} aria-label="Fechar">
            ×
          </button>
        </div>
        {msg && <Notice tone="error">{msg}</Notice>}
        {!data && !msg && <SkeletonRows rows={8} label="Carregando QSO" />}
        {data && (
          <>
            <div className="u-detail-kpis">
              <div>
                <span>Fontes</span>
                <b>{data.providers?.length || 0}</b>
              </div>
              <div>
                <span>Ausente em</span>
                <b>{data.missing_in?.length || 0}</b>
              </div>
              <div>
                <span>Diferenças</span>
                <b>{data.difference_fields?.length || 0}</b>
              </div>
            </div>
            <div className="u-badges">
              {data.providers?.map((p) => (
                <Badge key={p} tone={p === 'QRZ' ? 'truth' : 'ok'}>
                  {short(p)}
                </Badge>
              ))}
              {data.missing_in?.map((p) => (
                <Badge key={p} tone="warn">
                  − {short(p)}
                </Badge>
              ))}
            </div>
            {data.difference_fields?.length > 0 && (
              <>
                <Notice tone="warn">
                  Campos divergentes: {data.difference_fields.join(', ')}
                </Notice>
                <div className="u-diff-table">
                  {data.difference_fields.map((field) => (
                    <section key={field}>
                      <b>{field}</b>
                      <div>
                        {Object.entries(data.source_records || {}).map(
                          ([provider, payload]) => (
                            <p key={provider}>
                              <Badge
                                tone={provider === 'QRZ' ? 'truth' : 'neutral'}
                              >
                                {provider}
                              </Badge>
                              <code>
                                {String(payload.record?.[field] ?? '—')}
                              </code>
                            </p>
                          ),
                        )}
                      </div>
                    </section>
                  ))}
                </div>
              </>
            )}
            <details className="u-raw-details">
              <summary>Ver todos os campos brutos por fonte</summary>
              <div className="u-records">
                {Object.entries(data.source_records || {}).map(
                  ([provider, payload]) => (
                    <section key={provider}>
                      <header>
                        <Badge tone={provider === 'QRZ' ? 'truth' : 'neutral'}>
                          {provider}
                        </Badge>
                        <span>
                          {Object.keys(payload.record || {}).length} campos
                        </span>
                      </header>
                      <div>
                        {Object.entries(payload.record || {})
                          .sort(([a], [b]) => a.localeCompare(b))
                          .map(([k, v]) => (
                            <p key={k}>
                              <span>{k}</span>
                              <code>{String(v)}</code>
                            </p>
                          ))}
                      </div>
                    </section>
                  ),
                )}
              </div>
            </details>
          </>
        )}
      </aside>
    </div>
  )
}
