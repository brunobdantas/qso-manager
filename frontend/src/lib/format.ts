export const short = (p: string): string =>
  (
    ({ CLUBLOG: 'CL', EQSL_INBOX: 'eQ+', HRDLOG: 'HL', HRD: 'HRD' }) as Record<
      string,
      string
    >
  )[p] || p

// Display names for provider ids, for headings where space allows.
export const providerName = (p: string): string =>
  (
    ({
      CLUBLOG: 'Club Log',
      EQSL: 'eQSL',
      EQSL_INBOX: 'eQSL Inbox',
      LOTW: 'LoTW',
      HRDLOG: 'HRDLog',
    }) as Record<string, string>
  )[p] || p

export const fmt = (n: unknown): string =>
  Number(n || 0).toLocaleString('pt-BR')

export const dt = (v?: string | number | Date | null): string =>
  v ? new Date(v).toLocaleString('pt-BR') : 'Nunca'

export const cls = (...x: unknown[]): string => x.filter(Boolean).join(' ')

// The raw snapshot count includes listener reports and unindexable rows.
// Operational counts come from the exact consolidated workspace, never
// from subtracting the number of SWL flags.
export function sourceCountLabel(
  p: { snapshot?: { records?: number } },
  counts?: {
    comparable_records?: number
    excluded_swl?: number
    unclassified_records?: number
  } | null,
): string {
  if (!counts) return `${fmt(p.snapshot?.records)} registros brutos`
  const excluded = counts.excluded_swl
    ? ` · ${fmt(counts.excluded_swl)} SWL fora da comparação`
    : ''
  const other = counts.unclassified_records
    ? ` · ${fmt(counts.unclassified_records)} não classificáveis`
    : ''
  return `${fmt(counts.comparable_records)} QSOs comparáveis${excluded}${other}`
}
