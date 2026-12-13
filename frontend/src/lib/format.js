export const short = (p) =>
  ({ CLUBLOG: 'CL', EQSL_INBOX: 'eQ+', HRDLOG: 'HL', HRD: 'HRD' })[p] || p

// Display names for provider ids, for headings where space allows.
export const providerName = (p) =>
  ({
    CLUBLOG: 'Club Log',
    EQSL: 'eQSL',
    EQSL_INBOX: 'eQSL Inbox',
    LOTW: 'LoTW',
    HRDLOG: 'HRDLog',
  })[p] || p

export const fmt = (n) => Number(n || 0).toLocaleString('pt-BR')

export const dt = (v) => (v ? new Date(v).toLocaleString('pt-BR') : 'Nunca')

export const cls = (...x) => x.filter(Boolean).join(' ')

// The raw snapshot count includes listener reports and unindexable rows.
// Operational counts come from the exact consolidated workspace, never
// from subtracting the number of SWL flags.
export function sourceCountLabel(p, counts) {
  if (!counts) return `${fmt(p.snapshot?.records)} registros brutos`
  const excluded = counts.excluded_swl
    ? ` · ${fmt(counts.excluded_swl)} SWL fora da comparação`
    : ''
  const other = counts.unclassified_records
    ? ` · ${fmt(counts.unclassified_records)} não classificáveis`
    : ''
  return `${fmt(counts.comparable_records)} QSOs comparáveis${excluded}${other}`
}
