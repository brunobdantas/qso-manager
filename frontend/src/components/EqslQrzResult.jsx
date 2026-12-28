import React from 'react'
import { Notice } from './ui.jsx'
import { fmt } from '../lib/format.ts'

const describe = (q) =>
  [q.call, q.qso_date, q.time_qrz, q.band, q.mode_qrz]
    .filter(Boolean)
    .join(' · ')

function QsoList({ items, detail }) {
  return (
    <ul>
      {items.slice(0, 50).map((q, i) => (
        <li key={(q.logid || '') + '-' + i}>
          {describe(q)}
          {detail && q[detail] ? ': ' + q[detail] : ''}
        </li>
      ))}
      {items.length > 50 && <li>e mais {fmt(items.length - 50)}</li>}
    </ul>
  )
}

/** What needs attention after an eQSL → QRZ run; nothing when all went well. */
export function EqslQrzResult({ result }) {
  const errors = result?.errors || []
  const lost = result?.confirmation_lost || []
  const starless = lost.filter((q) => q.lotw)
  const unconfirmed = lost.filter((q) => !q.lotw)
  const held = result?.held_confirmed || []
  if (!errors.length && !lost.length && !held.length && !result?.stopped)
    return null
  return (
    <>
      {result.stopped && (
        <Notice tone="error">
          A gravação parou antes do fim. {result.stopped}
        </Notice>
      )}
      {!!starless.length && (
        <Notice>
          {fmt(starless.length)} QSO(s) perderam a estrela de confirmado no QRZ.
          A confirmação do LoTW continua marcada. Para tentar recuperar a
          estrela, atualize o LoTW por data no site do QRZ.
          <QsoList items={starless} />
        </Notice>
      )}
      {!!unconfirmed.length && (
        <Notice tone="warn">
          {fmt(unconfirmed.length)} QSO(s) confirmados só pelo QRZ, sem LoTW,
          deixaram de aparecer como confirmados depois da gravação.
          <QsoList items={unconfirmed} />
        </Notice>
      )}
      {!!held.length && (
        <Notice tone="warn">
          {fmt(held.length)} QSO(s) confirmados só pelo QRZ, sem LoTW, não foram
          alterados, porque outros perderam essa confirmação nesta rodada.
          <QsoList items={held} />
        </Notice>
      )}
      {!!errors.length && (
        <Notice tone="warn">
          {fmt(errors.length)} QSO(s) não foram atualizados ou não puderam ser
          conferidos. Os demais seguiram.
          <QsoList items={errors} detail="error" />
        </Notice>
      )}
    </>
  )
}
