import React, { useState } from 'react'
import { Button, Notice } from './ui.jsx'
import { api } from '../lib/api.ts'
import { PROVIDER_FIELDS } from '../lib/constants.ts'
import { fmt } from '../lib/format.ts'
import { confirmAction } from '../lib/confirm.ts'
import { useDialog } from '../lib/useDialog.js'

export function ConnectionModal({ source, onClose, onChanged }) {
  const key = source.provider === 'EQSL_INBOX' ? 'EQSL' : source.provider
  const [values, setValues] = useState(source.credentials || {}),
    [busy, setBusy] = useState(false),
    [msg, setMsg] = useState('')
  const dialog = useDialog(onClose, { locked: busy })
  async function save(test) {
    setBusy(true)
    setMsg('')
    try {
      await api('/api/product/connections/' + key, {
        method: 'PUT',
        body: JSON.stringify({ values }),
      })
      if (test) {
        const r = await api(
          '/api/product/connections/' + source.provider + '/test',
          { method: 'POST', body: '{}' },
        )
        setMsg(
          r.message ||
            r.status ||
            `Conexão validada${r.records != null ? ` · ${fmt(r.records)} registros` : ''}.`,
        )
      } else setMsg('Configuração salva.')
      await onChanged()
    } catch (e) {
      setMsg('Erro: ' + e.message)
    } finally {
      setBusy(false)
    }
  }
  async function disconnect() {
    if (
      !(await confirmAction({
        title: 'Desconectar fonte',
        confirmLabel: 'Desconectar',
        message: `Desconectar ${source.label}? O snapshot local será preservado.`,
      }))
    )
      return
    setBusy(true)
    try {
      await api('/api/product/connections/' + key, { method: 'DELETE' })
      await onChanged()
      onClose()
    } catch (e) {
      setMsg('Erro: ' + e.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div
      className="u-modal-bg"
      onMouseDown={(e) => e.target === e.currentTarget && onClose()}
    >
      <div className="u-modal" aria-label="Conexão" {...dialog}>
        <div className="u-modal-title">
          <div>
            <small>CONEXÃO SEGURA</small>
            <h2>{source.label}</h2>
          </div>
          <button onClick={onClose} aria-label="Fechar">
            ×
          </button>
        </div>
        {source.provider === 'EQSL_INBOX' && (
          <Notice>
            O Inbox compartilha a conta configurada no eQSL OutBox.
          </Notice>
        )}
        <div className="u-fields">
          {(PROVIDER_FIELDS[key] || []).map(([name, label, type, help]) => (
            <label key={name}>
              <span>{label}</span>
              <input
                type={type}
                value={values[name] || ''}
                placeholder={source.credentials?.[name] || ''}
                onChange={(e) =>
                  setValues((v) => ({ ...v, [name]: e.target.value }))
                }
              />
              <small>{help}</small>
            </label>
          ))}
        </div>
        {msg && (
          <Notice tone={msg.startsWith('Erro') ? 'error' : 'ok'}>{msg}</Notice>
        )}
        <div className="u-modal-actions">
          <div>
            {source.configured && (
              <Button kind="danger" disabled={busy} onClick={disconnect}>
                Desconectar
              </Button>
            )}
          </div>
          <div>
            <Button
              kind="secondary"
              disabled={busy}
              onClick={() => save(false)}
            >
              Salvar
            </Button>
            <Button disabled={busy} onClick={() => save(true)}>
              {busy ? 'Validando…' : 'Salvar e testar'}
            </Button>
          </div>
        </div>
      </div>
    </div>
  )
}
