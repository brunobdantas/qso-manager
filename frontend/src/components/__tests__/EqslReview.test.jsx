import React from 'react'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { EqslReview, EqslUnmatched } from '../EqslReview.jsx'

const row = (call, logid, card, confidence = 'UNIQUE') => ({
  pair_id: logid + '-' + card,
  call,
  logid,
  eqsl_index: card,
  qso_date: '20260913',
  time_qrz: '12:00',
  time_eqsl: '12:04',
  delta_seconds: 240,
  band: '15M',
  mode_qrz: 'FT8',
  mode_eqsl: 'FT8',
  confidence,
})

function setup(review, extra = {}) {
  const props = { onApprove: vi.fn(), onIgnore: vi.fn() }
  render(<EqslReview plan={{ review, ignored: [], ...extra }} {...props} />)
  return props
}

describe('EqslReview', () => {
  it('starts with nothing selected and approves only what was picked', async () => {
    const rows = [row('K1AA', '1', 10), row('K1BB', '2', 11, 'NEAREST')]
    const { onApprove } = setup(rows)
    const approve = screen.getByRole('button', { name: /^Aprovar/ })
    expect(approve).toBeDisabled()
    await userEvent.click(screen.getByRole('checkbox', { name: /K1BB/ }))
    await userEvent.click(approve)
    expect(onApprove).toHaveBeenCalledWith([rows[1]])
  })

  it('selects all the unique pairs, leaving the doubtful ones out', async () => {
    const rows = [row('K1AA', '1', 10), row('K1BB', '2', 11, 'NEAREST')]
    const { onApprove } = setup(rows)
    await userEvent.click(screen.getByRole('button', { name: /par único/ }))
    await userEvent.click(screen.getByRole('button', { name: /^Aprovar/ }))
    expect(onApprove).toHaveBeenCalledWith([rows[0]])
  })

  it('keeps a single option of a tie', async () => {
    const rows = [row('K1AA', '1', 10, 'TIE'), row('K1AA', '2', 10, 'TIE')]
    const { onApprove } = setup(rows)
    const [first, second] = screen.getAllByRole('checkbox')
    await userEvent.click(first)
    await userEvent.click(second)
    expect(first).not.toBeChecked()
    await userEvent.click(screen.getByRole('button', { name: /^Aprovar/ }))
    expect(onApprove).toHaveBeenCalledWith([rows[1]])
  })

  it('brings an ignored pair back', async () => {
    const { onIgnore } = setup([], { ignored: [row('K1ZZ', '9', 1)] })
    await userEvent.click(screen.getByText(/Ignorados por você/))
    await userEvent.click(
      screen.getByRole('button', { name: 'Trazer de volta' }),
    )
    expect(onIgnore).toHaveBeenCalledWith(['9-1'], false)
  })
})

describe('EqslUnmatched', () => {
  it('lists only the reasons that have cards', () => {
    render(
      <EqslUnmatched
        groups={[
          { reason: 'SWL', label: 'Radioescuta', count: 0, items: [] },
          {
            reason: 'ABSENT',
            label: 'QSO não encontrado',
            count: 1,
            items: [{ call: 'V51CO', qso_date: '20261227' }],
          },
        ]}
      />,
    )
    expect(screen.queryByText(/Radioescuta/)).toBeNull()
    expect(screen.getByText('V51CO')).toBeInTheDocument()
  })
})
