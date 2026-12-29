import React from 'react'
import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { EqslQrzResult } from '../EqslQrzResult.jsx'

const qso = { call: 'K1ABC', logid: '1', qso_date: '20260913', band: '15M' }

describe('EqslQrzResult', () => {
  it('separates a lost star from a lost confirmation', () => {
    render(
      <EqslQrzResult
        result={{
          confirmation_lost: [
            { ...qso, lotw: true },
            { ...qso, call: 'F4XYZ', lotw: false },
          ],
        }}
      />,
    )
    expect(screen.getByText(/LoTW continua marcada/)).toHaveTextContent('K1ABC')
    expect(screen.getByText(/só pelo QRZ, sem LoTW/)).toHaveTextContent('F4XYZ')
  })

  it('shows nothing when the run had no problem', () => {
    const { container } = render(
      <EqslQrzResult
        result={{ updated: 3, errors: [], confirmation_lost: [] }}
      />,
    )
    expect(container).toBeEmptyDOMElement()
  })

  it('names the copy to delete, and does not repeat it as an error', () => {
    const copy = { ...qso, copy_logid: '99' }
    render(
      <EqslQrzResult
        result={{ duplicates: [copy], errors: [{ ...copy, error: 'copied' }] }}
      />,
    )
    expect(screen.getByText(/cópia 99, original 1/)).toBeInTheDocument()
    expect(screen.queryByText(/copied/)).toBeNull()
  })

  it('lists failures, lost confirmations and the reason for stopping', () => {
    render(
      <EqslQrzResult
        result={{
          errors: [{ ...qso, error: 'record locked' }],
          confirmation_lost: [{ ...qso, call: 'F4XYZ', logid: '2' }],
          stopped: 'Três falhas seguidas.',
        }}
      />,
    )
    expect(screen.getByText(/K1ABC.*record locked/)).toBeInTheDocument()
    expect(screen.getByText(/F4XYZ/)).toBeInTheDocument()
    expect(screen.getByText(/Três falhas seguidas/)).toBeInTheDocument()
  })
})
