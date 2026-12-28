import React, { useState } from 'react'
import { Badge, Button, Empty } from './ui.jsx'
import { cls, fmt } from '../lib/format.ts'
import { confirmAction } from '../lib/confirm.ts'
import './eqsl.css'

const CONFIDENCE = {
  UNIQUE: ['ok', 'único par'],
  NEAREST: ['warn', 'mais próximo'],
  MODE: ['warn', 'modo genérico'],
  TIE: ['bad', 'empate: escolha um'],
}

const day = (value) => {
  const v = String(value || '').replace(/-/g, '')
  return /^\d{8}$/.test(v)
    ? v.slice(6, 8) + '/' + v.slice(4, 6) + '/' + v.slice(0, 4)
    : value || '—'
}

const gap = (seconds) => {
  const s = Number(seconds || 0)
  if (s < 60) return s ? s + ' s' : 'igual'
  const minutes = Math.round(s / 60)
  return minutes < 120 ? minutes + ' min' : Math.round(minutes / 60) + ' h'
}

/** Pairs outside the automatic rule: the operator approves or ignores each. */
export function EqslReview({ plan, busy, onApprove, onIgnore }) {
  const rows = plan.review || []
  const ignored = plan.ignored || []
  const [picked, setPicked] = useState(() => new Set())
  const selected = rows.filter((r) => picked.has(r.pair_id))
  const unique = rows.filter((r) => r.confidence === 'UNIQUE')

  function toggle(row) {
    const next = new Set(picked)
    if (!next.delete(row.pair_id)) {
      // One card confirms one QSO: picking an option drops its rivals.
      rows
        .filter((r) => r.logid === row.logid || r.eqsl_index === row.eqsl_index)
        .forEach((r) => next.delete(r.pair_id))
      next.add(row.pair_id)
    }
    setPicked(next)
  }

  async function ignore() {
    const ok = await confirmAction({
      title: 'Ignorar para sempre',
      confirmLabel: 'Ignorar',
      message:
        fmt(selected.length) +
        ' par(es) deixarão de aparecer nesta lista. Nada muda no QRZ nem no eQSL, e você pode trazê-los de volta quando quiser.',
    })
    if (ok)
      onIgnore(
        selected.map((r) => r.pair_id),
        true,
      )
  }

  return (
    <div className="eqsl-block">
      <h4>Para aprovar ({fmt(rows.length)})</h4>
      <p>
        O cartão mais próximo de cada QSO, com até 5 minutos de diferença. Nada
        desta lista é gravado sem a sua aprovação.
      </p>
      {rows.length ? (
        <>
          <div className="eqsl-toolbar">
            <Button
              disabled={busy || !selected.length}
              onClick={() => onApprove(selected)}
            >
              Aprovar {fmt(selected.length)} e gravar no QRZ
            </Button>
            <Button
              kind="secondary"
              disabled={busy || !selected.length}
              onClick={ignore}
            >
              Ignorar selecionados
            </Button>
            <Button
              kind="secondary"
              disabled={busy || !unique.length}
              onClick={() => setPicked(new Set(unique.map((r) => r.pair_id)))}
            >
              Marcar os {fmt(unique.length)} de par único
            </Button>
            {!!selected.length && (
              <Button
                kind="secondary"
                disabled={busy}
                onClick={() => setPicked(new Set())}
              >
                Limpar seleção
              </Button>
            )}
          </div>
          <div className="eqsl-scroll">
            <table className="eqsl-table">
              <thead>
                <tr>
                  <th>Aprovar</th>
                  <th>Indicativo</th>
                  <th>Data</th>
                  <th>Hora QRZ</th>
                  <th>Hora eQSL</th>
                  <th>Diferença</th>
                  <th>Banda</th>
                  <th>Modo</th>
                  <th>Pareamento</th>
                  <th>No QRZ</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r) => {
                  const [tone, label] = CONFIDENCE[r.confidence] || [
                    'neutral',
                    r.confidence,
                  ]
                  return (
                    <tr
                      key={r.pair_id}
                      className={cls(picked.has(r.pair_id) && 'selected')}
                    >
                      <td>
                        <input
                          type="checkbox"
                          aria-label={
                            'Aprovar ' +
                            r.call +
                            ' ' +
                            day(r.qso_date) +
                            ' ' +
                            r.time_qrz
                          }
                          checked={picked.has(r.pair_id)}
                          disabled={busy}
                          onChange={() => toggle(r)}
                        />
                      </td>
                      <td>
                        <b>{r.call}</b>
                      </td>
                      <td className="num">{day(r.qso_date)}</td>
                      <td className="num">{r.time_qrz}</td>
                      <td className="num">{r.time_eqsl}</td>
                      <td>{gap(r.delta_seconds)}</td>
                      <td>{r.band}</td>
                      <td>
                        {r.mode_qrz === r.mode_eqsl
                          ? r.mode_qrz
                          : r.mode_qrz + ' / ' + r.mode_eqsl}
                      </td>
                      <td>
                        <Badge tone={tone}>{label}</Badge>
                      </td>
                      <td>
                        {r.lotw_received === 'Y'
                          ? 'LoTW confirmado'
                          : r.qrz_status === 'C'
                            ? 'confirmado'
                            : 'sem confirmação'}
                      </td>
                    </tr>
                  )
                })}
              </tbody>
            </table>
          </div>
        </>
      ) : (
        <Empty title="Nenhum par esperando aprovação" />
      )}
      {!!ignored.length && (
        <details className="eqsl-group">
          <summary>Ignorados por você ({fmt(ignored.length)})</summary>
          <div className="eqsl-scroll">
            <table className="eqsl-table">
              <tbody>
                {ignored.map((r) => (
                  <tr key={r.pair_id}>
                    <td>
                      <b>{r.call}</b>
                    </td>
                    <td className="num">{day(r.qso_date)}</td>
                    <td className="num">{r.time_qrz}</td>
                    <td>{r.band}</td>
                    <td>{r.mode_qrz}</td>
                    <td>
                      <Button
                        small
                        kind="secondary"
                        disabled={busy}
                        onClick={() => onIgnore([r.pair_id], false)}
                      >
                        Trazer de volta
                      </Button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
      )}
    </div>
  )
}

const HINTS = {
  SWL: 'Relatório de quem só escutou. Não confirma contato.',
  OTHER_CARD:
    'Cartões repetidos ou de um segundo contato que não está no seu log.',
  MODE: 'O modo do cartão não combina com o do QRZ.',
  BAND: 'A banda do cartão não combina com a do QRZ.',
  TIME: 'Mesma estação, banda e modo, com mais de 5 minutos de diferença.',
  ABSENT: 'Nenhum contato parecido com essa estação no QRZ.',
}

/** Cards that confirm nothing, separated by the reason. Read only. */
export function EqslUnmatched({ groups }) {
  const shown = (groups || []).filter((g) => g.count)
  if (!shown.length) return null
  return (
    <div className="eqsl-block">
      <h4>Cartões sem par</h4>
      <p>Só para consulta. Abra um motivo para ver os cartões.</p>
      {shown.map((g) => (
        <details className="eqsl-group" key={g.reason}>
          <summary>
            {g.label} (<b>{fmt(g.count)}</b>)
          </summary>
          <p style={{ padding: '0 12px' }}>{HINTS[g.reason]}</p>
          <div className="eqsl-scroll">
            <table className="eqsl-table">
              <thead>
                <tr>
                  <th>Cartão</th>
                  <th>Data</th>
                  <th>Hora</th>
                  <th>Banda</th>
                  <th>Modo</th>
                  <th>QSO mais próximo no QRZ</th>
                </tr>
              </thead>
              <tbody>
                {g.items.map((c, i) => (
                  <tr key={i}>
                    <td>
                      <b>{c.call}</b>
                    </td>
                    <td className="num">{day(c.qso_date)}</td>
                    <td className="num">{c.time}</td>
                    <td>{c.band}</td>
                    <td>{c.mode}</td>
                    <td>
                      {c.nearest
                        ? [
                            day(c.nearest.qso_date),
                            c.nearest.time,
                            c.nearest.band,
                            c.nearest.mode,
                            gap(c.nearest.delta_seconds),
                          ].join(' · ')
                        : '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {g.count > g.items.length && (
            <p style={{ padding: '8px 12px 0' }}>
              Mostrando os {fmt(g.items.length)} mais recentes.
            </p>
          )}
        </details>
      ))}
    </div>
  )
}
