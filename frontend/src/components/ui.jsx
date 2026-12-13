import React from 'react'
import { cls } from '../lib/format.ts'

export const Button = React.forwardRef(function Button(
  { children, kind = 'primary', small = false, ...props },
  ref,
) {
  return (
    <button
      ref={ref}
      className={cls('u-btn', 'u-' + kind, small && 'small')}
      {...props}
    >
      {children}
    </button>
  )
})

export function Badge({ children, tone = 'neutral' }) {
  return <span className={'u-badge ' + tone}>{children}</span>
}

export function Empty({ title = 'Nada por aqui', children }) {
  return (
    <div className="u-empty">
      <b>{title}</b>
      {children && <p>{children}</p>}
    </div>
  )
}

export function Notice({ children, tone = 'info' }) {
  return <div className={'u-notice ' + tone}>{children}</div>
}

export function PageHead({ eyebrow, title, subtitle, action }) {
  return (
    <div className="u-pagehead">
      <div>
        <small>{eyebrow}</small>
        <h1>{title}</h1>
        {subtitle && <p>{subtitle}</p>}
      </div>
      {action}
    </div>
  )
}

export function Card({ title, subtitle, action, children, className = '' }) {
  return (
    <section className={'u-card ' + className}>
      <header>
        <div>
          <h3>{title}</h3>
          {subtitle && <p>{subtitle}</p>}
        </div>
        {action}
      </header>
      {children}
    </section>
  )
}
