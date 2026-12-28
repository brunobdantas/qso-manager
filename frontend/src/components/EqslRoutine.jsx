import React, { useEffect, useState } from 'react'
import { Button, Notice } from './ui.jsx'
import { api } from '../lib/api.ts'
import { dt, fmt } from '../lib/format.ts'
import { confirmAction } from '../lib/confirm.ts'
import './eqsl.css'

const URL = '/api/product/qsl/eqsl-qrz/auto'

/** Turns the automatic list into a routine. Off until the operator asks. */
export function EqslRoutine({ onError }) {
  const [routine, setRoutine] = useState(null)
  const [hours, setHours] = useState(24)
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    let live = true
    api(URL)
      .then((r) => {
        if (!live) return
        setRoutine(r)
        setHours(r.interval_hours)
      })
      .catch((e) => live && onError(e.message))
    return () => {
      live = false
    }
    // Read once, when the page opens.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  async function save(enabled, interval = hours) {
    if (
      enabled &&
      !routine.enabled &&
      !(await confirmAction({
        title: 'Ligar a rotina eQSL → QRZ',
        confirmLabel: 'Ligar rotina',
        message:
          'A cada ' +
          interval +
          ' horas, com o aplicativo aberto, ele baixa o QRZ e o eQSL e grava no QRZ as atualizações automáticas, sem perguntar.\n\nA lista para aprovar nunca é gravada pela rotina. Qualquer problema na gravação desliga a rotina.',
      }))
    )
      return
    setBusy(true)
    try {
      const saved = await api(URL, {
        method: 'POST',
        body: JSON.stringify({ enabled, interval_hours: interval }),
      })
      setRoutine(saved)
      setHours(saved.interval_hours)
    } catch (e) {
      onError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (!routine) return null
  const last = routine.last_result
  return (
    <div className="eqsl-block">
      <h4>Rotina automática: {routine.enabled ? 'ligada' : 'desligada'}</h4>
      <p>
        Grava sozinha só as atualizações automáticas, enquanto o aplicativo
        estiver aberto.
      </p>
      <div className="eqsl-toolbar">
        <label>
          Repetir a cada
          <select
            value={hours}
            disabled={busy}
            onChange={(e) => {
              const value = Number(e.target.value)
              setHours(value)
              if (routine.enabled) save(true, value)
            }}
          >
            {[...new Set([6, 12, 24, 48, 168, hours])]
              .sort((a, b) => a - b)
              .map((n) => (
                <option key={n} value={n}>
                  {n} horas
                </option>
              ))}
          </select>
        </label>
        <Button
          kind="secondary"
          disabled={busy}
          onClick={() => save(!routine.enabled)}
        >
          {routine.enabled ? 'Desligar rotina' : 'Ligar rotina'}
        </Button>
        {last && !last.turned_off && !last.will_retry && (
          <span>
            Última vez: {dt(last.at)}, {fmt(last.updated)} atualizado(s).
            {!!last.stars_lost &&
              ' ' +
                fmt(last.stars_lost) +
                ' perderam a estrela do QRZ; a confirmação do LoTW continua.'}
          </span>
        )}
      </div>
      {last?.will_retry && routine.enabled && (
        <Notice>
          Não foi possível baixar os dados em {dt(last.at)}. A rotina tenta de
          novo em uma hora. {last.will_retry}
        </Notice>
      )}
      {last?.turned_off && !routine.enabled && (
        <Notice tone="warn">
          A rotina se desligou em {dt(last.at)}, depois de {fmt(last.updated)}{' '}
          atualização(ões). {last.turned_off}
        </Notice>
      )}
    </div>
  )
}
