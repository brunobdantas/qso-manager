import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { useDialog } from '../useDialog.js'

function Box({ onClose, locked }) {
  const dialog = useDialog(onClose, { locked })
  return (
    <div aria-label="Caixa" {...dialog}>
      <button>Primeiro</button>
      <button>Último</button>
    </div>
  )
}

describe('useDialog', () => {
  it('closes with Esc, unless an operation is running', async () => {
    const onClose = vi.fn()
    const { rerender } = render(<Box onClose={onClose} locked />)
    await userEvent.keyboard('{Escape}')
    expect(onClose).not.toHaveBeenCalled()
    rerender(<Box onClose={onClose} />)
    await userEvent.keyboard('{Escape}')
    expect(onClose).toHaveBeenCalledOnce()
  })

  it('leaves Esc to a confirmation on top of it', async () => {
    const onClose = vi.fn()
    render(
      <>
        <Box onClose={onClose} />
        <div role="alertdialog" />
      </>,
    )
    await userEvent.keyboard('{Escape}')
    expect(onClose).not.toHaveBeenCalled()
  })

  it('keeps Tab inside and gives focus back when it closes', async () => {
    render(<button>Fora</button>)
    screen.getByText('Fora').focus()
    const box = render(<Box onClose={() => {}} />)
    expect(screen.getByRole('dialog')).toHaveFocus()
    await userEvent.tab({ shift: true })
    expect(screen.getByText('Último')).toHaveFocus()
    await userEvent.tab()
    expect(screen.getByText('Primeiro')).toHaveFocus()
    box.unmount()
    expect(screen.getByText('Fora')).toHaveFocus()
  })
})
