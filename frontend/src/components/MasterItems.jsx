import React, { useEffect, useState } from 'react'
import { useInfiniteQuery } from '@tanstack/react-query'
import { Button, Empty, Notice } from './ui.jsx'
import { SkeletonRows } from './Skeleton.tsx'
import { api } from '../lib/api.ts'
import { fmt } from '../lib/format.ts'

const PAGE = 100

export function excludedReason(item) {
  return item.reason_code === 'repeated'
    ? `Repete o QSO das ${item.repeats_time} que já está no QRZ`
    : 'Só existe no LoTW e não está confirmado'
}

const day = (v) => {
  const d = String(v || '').replace(/-/g, '')
  return /^\d{8}$/.test(d)
    ? `${d.slice(6)}/${d.slice(4, 6)}/${d.slice(0, 4)}`
    : v || '—'
}
const clock = (v) => {
  const t = String(v || '').replace(/:/g, '')
  return t.length >= 4 ? `${t.slice(0, 2)}:${t.slice(2, 4)}` : '—'
}

const VIEWS = {
  excluded: {
    head: ['Indicativo', 'Data', 'Hora UTC', 'Banda', 'Modo', 'Motivo'],
    row: (x) => [
      x.call,
      day(x.date),
      clock(x.time),
      String(x.band || '').toUpperCase(),
      x.mode,
      excludedReason(x),
    ],
    empty: 'Nenhum QSO ficou de fora',
  },
  conflicts: {
    head: [
      'Indicativo',
      'Data',
      'Banda',
      'Campo',
      'QRZ',
      'LoTW',
      'No Master',
      'Motivo',
    ],
    row: (x) => [
      x.call,
      day(x.date),
      String(x.band || '').toUpperCase(),
      x.field,
      x.qrz || '—',
      x.lotw || '—',
      x.resolution || '—',
      x.reason,
    ],
    empty: 'Nenhum ajuste foi necessário',
  },
}

// What the Master left out or changed, searchable, straight from the build
// that is downloaded.
export function MasterItems({ kind }) {
  const view = VIEWS[kind]
  const [text, setText] = useState('')
  const [q, setQ] = useState('')
  const [band, setBand] = useState('')
  const [mode, setMode] = useState('')
  const [reason, setReason] = useState('')
  useEffect(() => {
    const t = setTimeout(() => setQ(text.trim()), 250)
    return () => clearTimeout(t)
  }, [text])
  const list = useInfiniteQuery({
    queryKey: ['master-items', kind, q, band, mode, reason],
    queryFn: ({ pageParam }) =>
      api(
        '/api/product/award-master/snapshot/items?' +
          new URLSearchParams({
            kind,
            q,
            band,
            mode,
            reason,
            limit: String(PAGE),
            offset: String(pageParam),
          }),
      ),
    initialPageParam: 0,
    placeholderData: (previous) => previous,
    getNextPageParam: (last) => {
      const next = last.offset + last.items.length
      return last.items.length && next < last.filtered_total ? next : undefined
    },
  })
  const first = list.data?.pages[0]
  const items = (list.data?.pages || []).flatMap((p) => p.items)
  const filtered = !!(q || band || mode || reason)
  return (
    <div className="u-master-items">
      <div className="u-master-filters">
        <input
          type="search"
          placeholder="Buscar indicativo"
          aria-label="Buscar indicativo"
          value={text}
          onChange={(e) => setText(e.target.value)}
        />
        <select
          aria-label="Banda"
          value={band}
          onChange={(e) => setBand(e.target.value)}
        >
          <option value="">Todas as bandas</option>
          {(first?.bands || []).map((b) => (
            <option key={b}>{b}</option>
          ))}
        </select>
        <select
          aria-label="Modo"
          value={mode}
          onChange={(e) => setMode(e.target.value)}
        >
          <option value="">Todos os modos</option>
          {(first?.modes || []).map((m) => (
            <option key={m}>{m}</option>
          ))}
        </select>
        {kind === 'excluded' && (
          <select
            aria-label="Motivo"
            value={reason}
            onChange={(e) => setReason(e.target.value)}
          >
            <option value="">Todos os motivos</option>
            <option value="repeated">Repete um QSO do QRZ</option>
            <option value="lotw_only">Só existe no LoTW</option>
          </select>
        )}
      </div>
      {list.isError && <Notice tone="error">{list.error.message}</Notice>}
      {list.isPending && (
        <>
          <p className="u-muted">
            Montando o Master para listar. Leva alguns segundos.
          </p>
          <SkeletonRows rows={6} label="Montando a lista" />
        </>
      )}
      {list.isSuccess && !items.length && (
        <Empty title={filtered ? 'Nenhum QSO com esses filtros' : view.empty} />
      )}
      {items.length > 0 && (
        <>
          <div className="u-master-table" tabIndex={0}>
            <table>
              <thead>
                <tr>
                  {view.head.map((h) => (
                    <th key={h} scope="col">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {items.map((x, i) => (
                  <tr key={i}>
                    {view.row(x).map((v, c) => (
                      <td key={c}>{v}</td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="u-more">
            <span>
              {fmt(items.length)} de {fmt(first.filtered_total)}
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
        </>
      )}
    </div>
  )
}
