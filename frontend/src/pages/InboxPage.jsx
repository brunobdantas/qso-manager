import React, { useState } from 'react'
import { Badge, Button, Empty, Notice, PageHead } from '../components/ui.jsx'
import { fmt, short } from '../lib/format.js'

export function InboxPage({ issues, onRefresh }) {
  const [filter, setFilter] = useState('ALL')
  const items = issues?.items || []
  const visible =
    filter === 'ALL'
      ? items
      : items.filter((x) => (x.types || [x.type]).includes(filter))
  const counts = issues?.counts || {}
  const labels = {
    MISSING: 'Ausência',
    DIFFERENCE: 'Divergência',
    DUPLICATE: 'Duplicidade',
  }
  return (
    <>
      <PageHead
        eyebrow="CAIXA DE ENTRADA"
        title="Só o que exige atenção."
        subtitle="Cada QSO aparece uma vez, mesmo quando tem mais de um problema. Confirmações QSL ficam na Central de QSL."
        action={
          <Button kind="secondary" onClick={onRefresh}>
            Recalcular
          </Button>
        }
      />
      <div className="u-chips">
        {[
          ['ALL', 'Tudo', issues?.total],
          ['MISSING', 'Ausentes', counts.missing],
          ['DIFFERENCE', 'Divergências', counts.differences],
          ['DUPLICATE', 'Duplicidades', counts.duplicates],
        ].map((x) => (
          <button
            key={x[0]}
            className={filter === x[0] ? 'active' : ''}
            onClick={() => setFilter(x[0])}
          >
            {x[1]} <b>{fmt(x[2])}</b>
          </button>
        ))}
      </div>
      {counts.informational > 0 && (
        <Notice>
          {fmt(counts.informational)} diferença(s) somente informativa(s) de
          nome, QTH ou comentário foram retiradas da fila.
        </Notice>
      )}
      <div className="u-inbox">
        {visible.map((x) => (
          <article key={x.logical_id}>
            <i className={(x.types?.[0] || x.type).toLowerCase()}>
              {(x.types || [x.type]).includes('MISSING') ? '−' : '!'}
            </i>
            <div>
              <h3>
                {x.call}{' '}
                <span>
                  {x.band} · {x.mode}
                </span>{' '}
                <Badge tone={x.severity === 'HIGH' ? 'danger' : 'warn'}>
                  {x.severity === 'HIGH' ? 'alta' : 'revisar'}
                </Badge>
              </h3>
              <p>
                {x.date} {x.time?.slice(0, 5)} · {x.message}
              </p>
              <div className="u-badges">
                {(x.types || [x.type]).map((t) => (
                  <Badge key={t} tone={t === 'DUPLICATE' ? 'danger' : 'warn'}>
                    {labels[t] || t}
                  </Badge>
                ))}
                {(x.sources || []).map((p) => (
                  <Badge key={p}>{short(p)}</Badge>
                ))}
              </div>
            </div>
          </article>
        ))}
      </div>
      {!visible.length && (
        <Empty title="Fila limpa">Nenhuma ocorrência neste filtro.</Empty>
      )}
    </>
  )
}
