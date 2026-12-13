import React from 'react'
import { describe, expect, it, vi } from 'vitest'
import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { Badge, Button, Card, Empty, PageHead } from '../ui.jsx'

describe('ui primitives', () => {
  it('renders a clickable button with kind and size classes', async () => {
    const onClick = vi.fn()
    render(
      <Button kind="ghost" small onClick={onClick}>
        Atualizar
      </Button>,
    )
    const button = screen.getByRole('button', { name: 'Atualizar' })
    expect(button).toHaveClass('u-btn', 'u-ghost', 'small')
    await userEvent.click(button)
    expect(onClick).toHaveBeenCalledOnce()
  })

  it('renders a badge with its tone', () => {
    render(<Badge tone="good">OK</Badge>)
    expect(screen.getByText('OK')).toHaveClass('u-badge', 'good')
  })

  it('renders the default empty state title', () => {
    render(<Empty />)
    expect(screen.getByText('Nada por aqui')).toBeInTheDocument()
  })

  it('renders page and card headings', () => {
    render(
      <>
        <PageHead eyebrow="LOG" title="Contatos" subtitle="Todos os QSOs" />
        <Card title="Resumo">conteúdo</Card>
      </>,
    )
    expect(screen.getByRole('heading', { name: 'Contatos' })).toBeVisible()
    expect(screen.getByRole('heading', { name: 'Resumo' })).toBeVisible()
    expect(screen.getByText('conteúdo')).toBeVisible()
  })
})
