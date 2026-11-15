import { useState } from 'react'

export function RequestBox({
  hint,
  isPending,
  onSubmit,
}: {
  hint: string | null // what to do first (e.g. pick a profile); null when ready
  isPending: boolean // true while waiting for the back end
  onSubmit: (text: string) => void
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
      <label htmlFor="request">3. What would you like to do in Durham?</label>
      <textarea
        id="request"
        rows={3}
        value={text}
        onChange={(e) => setText(e.target.value)}
        placeholder="Starting at 10: an hour for coffee near the cathedral, then the library, station by 4"
      />
      <button type="submit" disabled={!canSend}>
        {isPending ? 'Planning…' : 'Plan my day'}
      </button>
      {hint && <p className="hint">{hint}</p>}
    </form>
  )
}
