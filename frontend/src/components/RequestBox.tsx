import { useState } from 'react'

export function RequestBox({
  disabled,
  isPending,
  onSubmit,
}: {
  disabled: boolean // true until a profile is picked
  isPending: boolean // true while waiting for the back end
  onSubmit: (text: string) => void
}) {
  const [text, setText] = useState('')
  const canSend = !disabled && !isPending && text.trim() !== ''

  return (
    <form
      className="request-box"
      onSubmit={(e) => {
        e.preventDefault()
        if (canSend) onSubmit(text.trim())
      }}
    >
      <label htmlFor="request">2. What would you like to do in Durham?</label>
      <textarea
        id="request"
        rows={3}
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Coffee near the cathedral, then the library, station by 4"
      />
      <button type="submit" disabled={!canSend}>
        {isPending ? 'Planning…' : 'Plan my day'}
      </button>
      {disabled && <p className="hint">Pick who the plan is for first.</p>}
    </form>
  )
}
