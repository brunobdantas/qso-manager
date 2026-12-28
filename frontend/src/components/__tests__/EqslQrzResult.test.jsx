import React from 'react'
import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { EqslQrzResult } from '../EqslQrzResult.jsx'

const qso = { call: 'K1ABC', logid: '1', qso_date: '20260913', band: '15M' }

describe('EqslQrzResult', () => {
  it('shows nothing when the run had no problem', () => {
    const { container } = render(
      <EqslQrzResult
        result={{ updated: 3, errors: [], confirmation_lost: [] }}
      />,
    )
    expect(container).toBeEmptyDOMElement()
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
