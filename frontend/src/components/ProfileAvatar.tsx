import { useEffect, useRef, useState, type ReactNode } from 'react'
import { canDo3D, showFigure } from '../avatars/stage'
import type { Profile } from '../services/plan/types'

// A profile's 3D figurine, turning slowly on the spot for ever (drawn with three.js: see avatars/stage.ts).
// Decoration: the tile's name says who it is. It stands still for people whose device asks for less motion,
// and shows `fallback` (the flat icon) if the device can't do 3D.
export default function ProfileAvatar({ profile, fallback }: { profile: Profile; fallback: ReactNode }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const [works] = useState(canDo3D)

  useEffect(() => {
    if (canvas.current) return showFigure(canvas.current, profile)
  }, [profile])

  if (!works) return fallback
  return <canvas ref={canvas} className="profile-avatar" aria-hidden="true" />
}
