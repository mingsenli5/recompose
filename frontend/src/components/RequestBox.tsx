import { useState, type ReactNode } from 'react'

export function RequestBox({
  hint,
  isPending,
  onSubmit,
  children,
}: {
  hint: string | null // what to do first (e.g. pick a profile); null when ready
  isPending: boolean // true while waiting for the back end
  onSubmit: (text: string) => void
  children?: ReactNode // shown beside the button (the demo mode switch)
}) {
  const [text, setText] = useState('')
  const canSend = hint === null && !isPending && text.trim() !== ''

  return (
    <form
      className="request-box"
      onSubmit={(e) => {
        e.preventDefault()
        if (canSend) onSubmit(text.trim())
      }}
    >
      <label htmlFor="request" className="visually-hidden">
        What would you like to do in Durham?
      </label>
      <p className="hint">Say where you'd like to go, and any times. Gemini (AI) picks the places; our code works out the route.</p>
      <textarea
        id="request"
        rows={3}
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Starting at 10: an hour for coffee near the cathedral, then the library, station by 4"
      />
      <div className="request-actions">
        <button type="submit" disabled={!canSend}>
          {isPending ? 'Planning…' : 'Plan my day'}
        </button>
        {children}
      </div>
      {hint && <p className="hint">{hint}</p>}
    </form>
  )
}
