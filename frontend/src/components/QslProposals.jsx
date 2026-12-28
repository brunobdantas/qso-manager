import React, { useState } from 'react'
import { useInfiniteQuery } from '@tanstack/react-query'
import { Badge, Button, Empty, Notice } from './ui.jsx'
import { SkeletonRows } from './Skeleton.tsx'
import { api } from '../lib/api.ts'
import { fmt } from '../lib/format.ts'

const PAGE = 50
const SERVICES = [
  ['', 'Todas'],
  ['EQSL', 'eQSL'],
  ['LOTW', 'LoTW'],
]

// Confirmations found in LoTW or eQSL that QRZ does not show yet, one page at
// a time: a full log can have more than ten thousand of them.
export function QslProposals() {
  const [service, setService] = useState('')
  const list = useInfiniteQuery({
    queryKey: ['qsl-proposals', service],
    queryFn: ({ pageParam }) =>
      api(
        `/api/product/qsl?limit=${PAGE}&offset=${pageParam}` +
          (service ? `&service=${service}` : ''),
      ),
    initialPageParam: 0,
    getNextPageParam: (last) => {
      const next = (last?.offset || 0) + (last?.proposals?.length || 0)
      return last?.proposals?.length && next < last.proposals_total
        ? next
        : undefined
    },
  })
  const items = (list.data?.pages || []).flatMap((p) => p?.proposals || [])
  const total = list.data?.pages?.[0]?.proposals_total || 0
  return (
    <section className="u-qsl-pending" aria-labelledby="u-qsl-pending-title">
      <header>
        <h2 id="u-qsl-pending-title">
          Confirmações que o QRZ ainda não mostra
        </h2>
        <div className="u-chips" role="group" aria-label="Serviço">
          {SERVICES.map(([id, label]) => (
            <button
              key={label}
              aria-pressed={service === id}
              className={service === id ? 'active' : ''}
              onClick={() => setService(id)}
            >
              {label}
            </button>
          ))}
        </div>
      </header>
      {list.isError && <Notice tone="error">{list.error.message}</Notice>}
      {list.isPending && (
        <SkeletonRows rows={5} label="Carregando confirmações" />
      )}
      {list.isSuccess && !items.length && (
        <Empty title="Nenhuma confirmação pendente" />
      )}
      <div className="u-qsl-list">
        {items.map((p, i) => (
          <article key={i}>
            <div>
              <h3>{p.qso?.call}</h3>
              <p>
                {p.qso?.date} · {p.qso?.band} · {p.qso?.mode}
              </p>
            </div>
            <Badge tone="ok">{p.service}</Badge>
            <div>
              <b>
                {Object.entries(p.changes || {})
                  .map(([k, v]) => k + '=' + v)
                  .join(' · ')}
              </b>
              <small>{p.reason}</small>
            </div>
          </article>
        ))}
      </div>
      {items.length > 0 && (
        <div className="u-more">
          <span>
            {fmt(items.length)} de {fmt(total)}
          </span>
          {list.hasNextPage && (
            <Button
              kind="secondary"
              small
              disabled={list.isFetchingNextPage}
              onClick={() => list.fetchNextPage()}
            >
              {list.isFetchingNextPage ? 'Carregando…' : 'Mostrar mais'}
            </Button>
          )}
        </div>
      )}
    </section>
  )
}
