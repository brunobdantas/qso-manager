import React, { useState } from 'react'
import { Badge, Button, Notice } from '../../components/ui.jsx'
import { api } from '../../lib/api.js'
import { fmt } from '../../lib/format.js'

export function AdvancedCompare() {
  const seed = (name) => ({
    id: crypto.randomUUID?.() || Math.random().toString(36),
    name,
    file: null,
    coverage: 'FULL_EXPORT',
  })
  const [sources, setSources] = useState([seed('QRZ'), seed('HRD')]),
    [reference, setReference] = useState(0),
    [result, setResult] = useState(null),
    [busy, setBusy] = useState(false),
    [msg, setMsg] = useState('')
  function patch(i, changes) {
    setSources((v) => v.map((x, j) => (j === i ? { ...x, ...changes } : x)))
  }
  async function compare() {
    setMsg('')
    if (sources.length < 2 || sources.some((x) => !x.file))
      return setMsg('Selecione ao menos dois arquivos ADIF.')
    setBusy(true)
    try {
      const payload = await Promise.all(
        sources.map(async (x) => ({
          source: x.name.trim().toUpperCase(),
          coverage: x.coverage,
          filename: x.file.name,
          content: await x.file.text(),
        })),
      )
      setResult(
        await api('/api/advanced/compare', {
          method: 'POST',
          body: JSON.stringify({
            sources: payload,
            reference_index: reference,
          }),
        }),
      )
    } catch (e) {
      setMsg('Erro: ' + e.message)
    } finally {
      setBusy(false)
    }
  }
  return (
    <div className="u-tool">
      <div className="u-tool-intro">
        <div>
          <h2>Comparação avançada de ADIF</h2>
          <p>
            Compare exports atuais, históricos ou de qualquer plataforma com a
            mesma lógica de pareamento usada pelo produto.
          </p>
        </div>
        <Button onClick={compare} disabled={busy}>
          {busy ? 'Comparando…' : 'Comparar fontes'}
        </Button>
      </div>
      {msg && (
        <Notice tone={msg.startsWith('Erro') ? 'error' : 'warn'}>{msg}</Notice>
      )}
      <div className="u-adif-sources">
        {sources.map((x, i) => (
          <article key={x.id} className={reference === i ? 'reference' : ''}>
            <label className="u-radio">
              <input
                type="radio"
                checked={reference === i}
                onChange={() => setReference(i)}
              />{' '}
              referência
            </label>
            <label>
              <span>Nome</span>
              <input
                value={x.name}
                onChange={(e) => patch(i, { name: e.target.value })}
              />
            </label>
            <label>
              <span>Cobertura</span>
              <select
                value={x.coverage}
                onChange={(e) => patch(i, { coverage: e.target.value })}
              >
                <option value="FULL_EXPORT">Export completo</option>
                <option value="PARTIAL_EXPORT">Parcial</option>
                <option value="FILTERED_EXPORT">Filtrado</option>
              </select>
            </label>
            <label className="u-file wide">
              {x.file?.name || 'Selecionar ADIF'}
              <input
                type="file"
                accept=".adi,.adif,.txt"
                onChange={(e) =>
                  patch(i, { file: e.target.files?.[0] || null })
                }
              />
            </label>
            {sources.length > 2 && (
              <button
                className="u-text-danger"
                onClick={() => setSources((v) => v.filter((_, j) => j !== i))}
              >
                remover
              </button>
            )}
          </article>
        ))}
      </div>
      <Button
        kind="secondary"
        small
        onClick={() =>
          setSources((v) => [...v, seed('FONTE_' + (v.length + 1))])
        }
      >
        + Adicionar fonte
      </Button>
      {result && (
        <>
          <div className="u-metrics static">
            <div>
              <span>Pareamentos</span>
              <b>{fmt(result.summary?.matched_pairs)}</b>
            </div>
            <div>
              <span>Ausências</span>
              <b>{fmt(result.summary?.presence_differences)}</b>
            </div>
            <div>
              <span>Campos</span>
              <b>{fmt(result.summary?.field_differences)}</b>
            </div>
            <div>
              <span>Revisar</span>
              <b>{fmt(result.summary?.review_candidates)}</b>
            </div>
          </div>
          <div className="u-compare-results">
            {(result.presence_differences || []).slice(0, 500).map((x, i) => (
              <article key={'p' + i}>
                <Badge tone={x.confidence === 'HIGH' ? 'warn' : 'neutral'}>
                  {x.confidence}
                </Badge>
                <div>
                  <b>
                    {x.call} · {x.date} {x.time}
                  </b>
                  <p>
                    Presente em {x.present_in}; ausente em {x.missing_in}.{' '}
                    {x.reason}
                  </p>
                </div>
              </article>
            ))}
            {(result.field_differences || []).slice(0, 500).map((x, i) => (
              <article key={'f' + i}>
                <Badge tone="warn">{x.field}</Badge>
                <div>
                  <b>
                    {x.call} · {x.date}
                  </b>
                  <p>
                    {String(x.value_a ?? '∅')} → {String(x.value_b ?? '∅')} em{' '}
                    {x.compared_source}
                  </p>
                </div>
              </article>
            ))}
          </div>
        </>
      )}
    </div>
  )
}
