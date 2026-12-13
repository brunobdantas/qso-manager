import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { act, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { ConfirmHost } from '../ConfirmHost.jsx'
import { confirmAction } from '../../lib/confirm.js'

describe('confirmAction', () => {
  it('falls back to the native dialog when no host is mounted', async () => {
    const native = vi.spyOn(window, 'confirm').mockReturnValue(false)
    await expect(confirmAction('Apagar?')).resolves.toBe(false)
    expect(native).toHaveBeenCalledWith('Apagar?')
  })

  it('shows an accessible dialog and resolves true on confirm', async () => {
    const native = vi.spyOn(window, 'confirm')
    render(<ConfirmHost />)
    let pending
    act(() => {
      pending = confirmAction({
        title: 'Desconectar fonte',
        message: 'Desconectar QRZ? O snapshot local será preservado.',
        confirmLabel: 'Desconectar',
      })
    })
    const dialog = await screen.findByRole('alertdialog', {
      name: 'Desconectar fonte',
    })
    expect(dialog).toHaveAccessibleDescription(
      'Desconectar QRZ? O snapshot local será preservado.',
    )
    const confirm = screen.getByRole('button', { name: 'Desconectar' })
    expect(confirm).toHaveFocus()
    await userEvent.click(confirm)
    await expect(pending).resolves.toBe(true)
    expect(screen.queryByRole('alertdialog')).not.toBeInTheDocument()
    expect(native).not.toHaveBeenCalled()
  })

  it('resolves false on cancel and on Escape', async () => {
    render(<ConfirmHost />)
    let first
    act(() => {
      first = confirmAction('Enviar 3 QSO(s)?')
    })
    await userEvent.click(
      await screen.findByRole('button', { name: 'Cancelar' }),
    )
    await expect(first).resolves.toBe(false)

    let second
    act(() => {
      second = confirmAction('Enviar 3 QSO(s)?')
    })
    await screen.findByRole('alertdialog')
    await userEvent.keyboard('{Escape}')
    await expect(second).resolves.toBe(false)
  })
})
