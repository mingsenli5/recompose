import { useEffect, useState } from 'react'
import type { Band } from '../services/plan/types'

// The score as a small dial that fills and counts up when a plan arrives. Decoration only: the same number
// and its band are in the words beside it, so screen readers skip the dial. The colour is the band's.
export function ScoreDial({ percent, band }: { percent: number; band: Band }) {
  const shown = useCountUp(percent)
  return (
    <svg className={`score-dial band-${band}`} viewBox="0 0 72 72" aria-hidden="true">
      <circle className="score-dial-track" cx="36" cy="36" r="30" />
      <circle className="score-dial-fill" cx="36" cy="36" r="30" pathLength={100} strokeDasharray={`${shown} 100`} />
      <text x="36" y="37" textAnchor="middle" dominantBaseline="middle">
        {Math.round(shown)}%
      </text>
    </svg>
  )
}

// Counts from 0 to the target in under a second, easing out; straight there if the device asks for less motion.
function useCountUp(target: number) {
  const [value, setValue] = useState(0)
  useEffect(() => {
    if (window.matchMedia('(prefers-reduced-motion: reduce)').matches) {
      const frame = requestAnimationFrame(() => setValue(target))
      return () => cancelAnimationFrame(frame)
    }
    const began = performance.now()
    let frame = requestAnimationFrame(function tick(now) {
      const t = Math.min(1, (now - began) / 900)
      setValue(target * (1 - (1 - t) ** 3))
      if (t < 1) frame = requestAnimationFrame(tick)
    })
    return () => cancelAnimationFrame(frame)
  }, [target])
  return value
}
