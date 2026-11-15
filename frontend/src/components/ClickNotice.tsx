import { useEffect } from 'react'

export type Notice = { kind: 'working' | 'ready' | 'failed'; words: string }

const SECONDS_SHOWN = 3 // how long "ready" or "failed" stays before it goes

// A message fixed to the bottom of the screen, so a press of Go, Go here or Plan my day is acknowledged
// wherever the page is scrolled: what's happening, then that it's ready (or didn't work).
// For the eyes only: the Composing box, the result and the error messages are already read out.
export function ClickNotice({ notice, onClose }: { notice: Notice | null; onClose: () => void }) {
  useEffect(() => {
    if (!notice || notice.kind === 'working') return
    const timer = setTimeout(onClose, SECONDS_SHOWN * 1000)
    return () => clearTimeout(timer)
  }, [notice, onClose])

  if (!notice) return null
  return (
    <div className={`click-notice click-notice-${notice.kind}`} aria-hidden="true">
      <span className="click-notice-mark">{notice.kind === 'ready' ? '✓' : notice.kind === 'failed' ? '!' : ''}</span>
      {notice.words}
    </div>
  )
}
