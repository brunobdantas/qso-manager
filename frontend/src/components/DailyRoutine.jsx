import React, { useEffect, useRef, useState } from 'react'
import { useQuery, useQueryClient } from '@tanstack/react-query'
import { Check } from 'lucide-react'
import { Button, Notice } from './ui.jsx'
import { api } from '../lib/api.ts'
import { fmt, providerName } from '../lib/format.ts'
import { downloadMasterAndAudit } from '../lib/master.ts'
import { openRoute } from '../lib/route.ts'
import { relativeTime, toast } from '../lib/toast.ts'

// Sources older than this ask for a new download in the routine.
export const FRESH_HOURS = 12

const loadRoutine = () => api('/api/product/routine')

function joinNames(names) {
  if (names.length < 2) return names.join('')
  return names.slice(0, -1).join(', ') + ' e ' + names[names.length - 1]
}

export function sourcesStep(providers = [], now = Date.now()) {
  const remote = providers.filter(
    (p) =>
      p.configured &&
      p.participates !== false &&
      p.source_kind !== 'local_adif',
  )
  const stamp = (p) => Date.parse(p.snapshot?.downloaded_at || '')
  const old = remote.filter((p) => !(now - stamp(p) < FRESH_HOURS * 3600000))
  if (!remote.length)
    return { done: false, text: 'Nenhuma fonte online configurada.' }
  if (old.length)
    return {
      done: false,
      text:
        joinNames(old.map((p) => providerName(p.provider))) +
        (old.length === 1 ? ' precisa' : ' precisam') +
        ' de uma leitura nova.',
    }
  const oldest = remote.reduce((a, b) => (stamp(a) < stamp(b) ? a : b))
  return {
    done: true,
    text: `${joinNames(remote.map((p) => providerName(p.provider)))}. A leitura mais antiga foi ${relativeTime(oldest.snapshot.downloaded_at, now)}.`,
  }
}

export function eqslStep(eqsl) {
  if (!eqsl) return { done: false, text: 'Conferindo…' }
  if (!eqsl.ready)
    return { done: false, blocked: true, text: 'Falta ler o QRZ ou o eQSL.' }
  const n = eqsl.safe_updates
  // Pairs waiting for approval are optional: they do not hold the routine.
  const review = eqsl.review ? ` ${fmt(eqsl.review)} para aprovar.` : ''
  if (!n)
    return {
      done: true,
      text: 'Nenhuma confirmação nova para gravar.' + review,
    }
  return {
    done: false,
    text:
      (n === 1
        ? '1 confirmação pronta para gravar.'
        : `${fmt(n)} confirmações prontas para gravar.`) + review,
  }
}

export function masterStep(master, now = Date.now()) {
  if (!master) return { done: false, text: 'Conferindo…' }
  if (!master.ready)
    return {
      done: false,
      blocked: true,
      text: 'Falta ler o QRZ ou o log completo do LoTW.',
    }
  const last = master.last_export
  if (!last)
    return {
      done: false,
      text: 'Junta QRZ, LoTW e Club Log em um ADIF para importar.',
    }
  const made = `${fmt(last.records)} QSOs, baixado ${relativeTime(last.generated_at, now)}`
  return master.up_to_date
    ? { done: true, text: `${made}, com as fontes atuais.` }
    : { done: false, text: `As fontes mudaram. O último tinha ${made}.` }
}

function Step({ number, title, step, children, extra }) {
  return (
    <li className={step.done ? 'done' : ''}>
      <span className="u-routine-mark">
        {step.done ? (
          <Check size={18} role="img" aria-label="Feito" />
        ) : (
          <span aria-label={`Passo ${number}, pendente`}>{number}</span>
        )}
      </span>
      <div>
        <h2>{title}</h2>
        <p>
          {step.text} {extra}
        </p>
      </div>
      {children}
    </li>
  )
}

export function DailyRoutine({ status, syncAll, busy }) {
  const client = useQueryClient()
  const [running, setRunning] = useState('')
  const [error, setError] = useState('')
  const mounted = useRef(true)
  useEffect(() => {
    mounted.current = true
    return () => {
      mounted.current = false
    }
  }, [])
  const routine = useQuery({
    queryKey: ['routine'],
    queryFn: loadRoutine,
    refetchOnMount: 'always',
  })
  const sources = sourcesStep(status?.providers)
  const eqsl = eqslStep(routine.data?.eqsl_qrz)
  const master = masterStep(routine.data?.master)
  const excluded = routine.data?.master?.last_export?.excluded
  const left = [sources, eqsl, master].filter((s) => !s.done).length
  const locked = !!running || busy

  async function getMaster() {
    setError('')
    setRunning('master')
    try {
      const name = await downloadMasterAndAudit()
      toast(`Master e auditoria baixados: ${name}`)
      client.invalidateQueries({ queryKey: ['routine'] })
    } catch (e) {
      if (mounted.current) setError(e.message)
    } finally {
      if (mounted.current) setRunning('')
    }
  }

  // Runs what needs no decision and stops where the user has to review:
  // eQSL → QRZ always shows its preview before writing.
  async function runRest() {
    setError('')
    setRunning('all')
    try {
      if (!sources.done) {
        const job = await syncAll()
        if (!mounted.current) return
        if (!job || job.failed) {
          setError(
            'Nem todas as fontes foram atualizadas. Confira em Fontes antes de seguir.',
          )
          return
        }
      }
      const now = await client.fetchQuery({
        queryKey: ['routine'],
        queryFn: loadRoutine,
        staleTime: 0,
      })
      if (!mounted.current) return
      if (now.eqsl_qrz?.safe_updates) {
        openRoute('qsl/revisar')
        return
      }
      if (now.master?.ready && !now.master.up_to_date) await getMaster()
    } catch (e) {
      if (mounted.current) setError(e.message)
    } finally {
      if (mounted.current) setRunning('')
    }
  }

  return (
    <section className="u-routine" aria-label="Rotina de hoje">
      <div className="u-routine-bar">
        <p role="status">
          {!routine.data && !routine.isError
            ? 'Conferindo o que falta…'
            : left === 0
              ? 'Tudo feito por hoje.'
              : left === 1
                ? 'Falta 1 passo.'
                : `Faltam ${left} passos.`}
        </p>
        {left > 0 && (
          <Button disabled={locked || !routine.data} onClick={runRest}>
            {running === 'all' ? 'Fazendo…' : 'Fazer os passos restantes'}
          </Button>
        )}
      </div>
      {(error || routine.isError) && (
        <Notice tone="error">{error || routine.error.message}</Notice>
      )}
      <ol>
        <Step number={1} title="Atualizar as fontes" step={sources}>
          <Button kind="secondary" disabled={locked} onClick={syncAll}>
            {busy
              ? 'Atualizando…'
              : sources.done
                ? 'Atualizar de novo'
                : 'Atualizar'}
          </Button>
        </Step>
        <Step number={2} title="Levar o eQSL para o QRZ" step={eqsl}>
          <Button
            kind="secondary"
            disabled={locked || eqsl.blocked}
            onClick={() => openRoute('qsl/revisar')}
          >
            {eqsl.done ? 'Abrir' : 'Revisar e gravar'}
          </Button>
        </Step>
        <Step
          number={3}
          title="Gerar o Master para o UltimateAAC"
          step={master}
          extra={
            routine.data?.master?.ready && (
              <button
                className="u-link"
                onClick={() => openRoute('tools/award/excluded')}
              >
                {excluded
                  ? `${fmt(excluded)} ficaram de fora`
                  : 'Ver o que fica de fora'}
              </button>
            )
          }
        >
          <Button
            kind="secondary"
            disabled={locked || master.blocked}
            onClick={getMaster}
          >
            {running === 'master' ? 'Montando…' : 'Baixar Master e auditoria'}
          </Button>
        </Step>
      </ol>
    </section>
  )
}
