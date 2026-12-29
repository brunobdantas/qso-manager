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
  const allErrors = result?.errors || []
  const lost = result?.confirmation_lost || []
  const copies = (result?.duplicates || []).map((q) => ({
    ...q,
    copy: 'cópia ' + q.copy_logid + ', original ' + q.logid,
  }))
  const copied = new Set(copies.map((q) => q.logid))
  const starless = lost.filter((q) => q.lotw)
  const errors = allErrors.filter((q) => !copied.has(q.logid))
  const unconfirmed = lost.filter((q) => !q.lotw)
  const held = result?.held_confirmed || []
  if (!allErrors.length && !lost.length && !held.length && !result?.stopped)
    return null
  return (
    <>
      {result.stopped && (
        <Notice tone="error">
          A gravação parou antes do fim. {result.stopped}
        </Notice>
      )}
      {!!copies.length && (
        <Notice tone="error">
          O QRZ criou {fmt(copies.length)} cópia(s) em vez de atualizar o QSO. O
          original não mudou. Apague no site do QRZ só a cópia, pelo LOGID
          indicado.
          <QsoList items={copies} detail="copy" />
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
