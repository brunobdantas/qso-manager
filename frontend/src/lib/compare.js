import { FIELD_LABELS, fieldLabel } from './causes.ts'

const BASE_FIELDS = [
  'CALL',
  'QSO_DATE',
  'TIME_ON',
  'BAND',
  'MODE',
  'FREQ',
  'GRIDSQUARE',
  'RST_SENT',
  'RST_RCVD',
].map((key) => [key, FIELD_LABELS[key]])

// ADIF dates and times are compact (20261212, 205130); show them readable.
export function displayValue(key, value) {
  const v = String(value ?? '')
  if (key === 'QSO_DATE' && /^\d{8}$/.test(v))
    return `${v.slice(0, 4)}-${v.slice(4, 6)}-${v.slice(6)}`
  if (key === 'TIME_ON' && /^\d{4}(\d{2})?$/.test(v))
    return v.match(/\d{2}/g).join(':')
  return v || '—'
}

// Rows for the side-by-side comparison: the identity fields plus every field
// the reconciler flagged, one column per provider (missing ones included).
export function comparisonRows(detail, item) {
  const records = detail?.source_records || {}
  const providers = [
    ...Object.keys(records).sort((a, b) =>
      a === 'QRZ' ? -1 : b === 'QRZ' ? 1 : a.localeCompare(b),
    ),
    ...(item?.missing_in || []).filter((p) => !(p in records)),
  ]
  const flagged = detail?.difference_fields || item?.difference_fields || []
  const fields = [
    ...BASE_FIELDS,
    ...flagged
      .filter((f) => !BASE_FIELDS.some(([k]) => k === f))
      .map((f) => [f, fieldLabel(f)]),
  ]
  const rows = fields
    .map(([key, label]) => {
      const values = providers.map((p) =>
        p in records ? (records[p]?.record?.[key] ?? '') : null,
      )
      if (values.every((v) => !v)) return null
      return {
        key,
        label,
        values,
        // Highlight only what the reconciler counts as a difference: a few
        // seconds in TIME_ON or "15m" against "15M" is the same QSO.
        differs: flagged.includes(key),
      }
    })
    .filter(Boolean)
  return { providers, rows }
}
