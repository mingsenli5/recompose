import type { ReactNode } from 'react'

// One numbered step at the top of the page (1. who, 2. where, 3. what), as a card: its number, title, and once
// it's done, a short ✓ summary of what was chosen, so you can see your choices at a glance.
// wide: as wide as the big maps (for step 2, whose map is wider than the page's column on a big screen).
export function Step({ n, title, done, wide, children }: {
  n: number
  title: string
  done?: string | null
  wide?: boolean
  children: ReactNode
}) {
  return (
    <section className={`step${done ? ' step-done' : ''}${wide ? ' step-wide' : ''}`} aria-labelledby={`step-${n}`}>
      <header className="step-head">
        <span className="step-number" aria-hidden="true">
          {done ? '✓' : n}
        </span>
        <h2 id={`step-${n}`}>
          <span className="visually-hidden">Step {n}: </span>
          {title}
        </h2>
        {done && <span className="step-summary">{done}</span>}
      </header>
      {children}
    </section>
  )
}
