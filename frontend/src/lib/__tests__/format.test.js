import { describe, expect, it } from 'vitest'
import { cls, dt, fmt, short, sourceCountLabel } from '../format.js'

describe('format helpers', () => {
  it('abbreviates long provider names and keeps the rest', () => {
    expect(short('CLUBLOG')).toBe('CL')
    expect(short('EQSL_INBOX')).toBe('eQ+')
    expect(short('QRZ')).toBe('QRZ')
  })

  it('formats counts in Brazilian Portuguese and treats empty as zero', () => {
    expect(fmt(12345)).toBe('12.345')
    expect(fmt(undefined)).toBe('0')
  })

  it('shows "Nunca" when there is no timestamp', () => {
    expect(dt(null)).toBe('Nunca')
  })

  it('joins only truthy class names', () => {
    expect(cls('a', false, null, 'b')).toBe('a b')
  })
})

describe('sourceCountLabel', () => {
  it('falls back to raw snapshot records when counts are missing', () => {
    expect(sourceCountLabel({ snapshot: { records: 1500 } })).toBe(
      '1.500 registros brutos',
    )
  })

  it('reports comparable QSOs with SWL and unclassified notes', () => {
    expect(
      sourceCountLabel(
        {},
        { comparable_records: 980, excluded_swl: 12, unclassified_records: 3 },
      ),
    ).toBe(
      '980 QSOs comparáveis · 12 SWL fora da comparação · 3 não classificáveis',
    )
  })
})
