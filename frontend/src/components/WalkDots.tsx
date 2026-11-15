import { Fragment, lazy, Suspense } from 'react'
import { CircleMarker, Tooltip } from 'react-leaflet'
import type { Profile } from '../services/plan/types'
import { lengthOf, pointAlong, WALK_SECONDS, walkingTime } from '../walk'

// The 3D figurine (and three.js, which draws it) loads only when a walk starts.
const WalkFigure = lazy(() => import('./WalkFigure'))

// profile: given for your own route, which then gets that profile's 3D figurine walking on a smaller dot.
export type WalkLine = { id: string; label: string; line: [number, number][]; colour: string; profile?: Profile }

// Inside a map: one dot per route, each `walked` metres along its own route (stopping at its end), labelled with
// its name and how far it has come, so you can see which arrives first.
export function WalkDots({ lines, walked }: { lines: WalkLine[]; walked: number }) {
  return lines.map((l) => {
    const total = lengthOf(l.line)
    const at = Math.min(walked, total)
    const here = pointAlong(l.line, walked)
    return (
      <Fragment key={l.id}>
        <CircleMarker
          center={here}
          radius={l.profile ? 6 : 11}
          pathOptions={{ color: '#ffffff', weight: 3, fillColor: l.colour, fillOpacity: 1 }}
          interactive={false}
        >
          <Tooltip direction="right" offset={[l.profile ? 22 : 10, 0]} permanent className="walk-label">
            {l.label} · {Math.round(at).toLocaleString()} m{walked >= total ? ' · arrived' : ''}
          </Tooltip>
        </CircleMarker>
        {l.profile && (
          <Suspense fallback={null}>
            <WalkFigure profile={l.profile} at={here} heading={headingAt(l.line, at, total)} />
          </Suspense>
        )}
      </Fragment>
    )
  })
}

// The way the route is heading at this point, for the figurine to face: radians, 0 is down the screen (south),
// a quarter turn is to the right (east). Measured over a few metres either side, so it turns smoothly.
function headingAt(line: [number, number][], at: number, total: number) {
  const [lat1, lon1] = pointAlong(line, Math.max(0, at - 3))
  const [lat2, lon2] = pointAlong(line, Math.min(total, at + 3))
  const east = (lon2 - lon1) * Math.cos((lat1 * Math.PI) / 180)
  return Math.atan2(east, lat1 - lat2)
}

// Above a map: the walk's buttons, the time walked (at the profile's walking speed, from the back end), and how
// far each dot has got, with when it arrived. mPerMin: the profile's speed on the flat (no clock without it).
export function WalkControls({ lines, walk, mPerMin }: {
  lines: WalkLine[]
  walk: { walked: number; playing: boolean; started: boolean; done: boolean; play: () => void; pause: () => void; stop: () => void }
  mPerMin?: number
}) {
  const longest = Math.max(0, ...lines.map((l) => lengthOf(l.line)))
  const faster = mPerMin ? Math.round((longest / mPerMin) * 60 / WALK_SECONDS) : null
  return (
    <div className="walk-controls">
      <button type="button" className="walk-play" onClick={walk.playing ? walk.pause : walk.play}>
        {walk.playing ? '❚❚ Pause' : walk.done ? '↻ Watch again' : walk.started ? '▶ Resume' : '▶ Watch the walk'}
      </button>
      {walk.started && (
        <button type="button" onClick={walk.stop}>
          Stop
        </button>
      )}
      {mPerMin && (
        <span className="walk-clock" aria-live="off">
          <span aria-hidden="true">⏱</span> {walkingTime(walk.walked, mPerMin)} walked
        </span>
      )}
      <ul className="walk-progress" aria-live="off">
        {lines.map((l) => {
          const total = lengthOf(l.line)
          const at = Math.min(walk.walked, total)
          const arrived = walk.started && at >= total
          return (
            <li key={l.id}>
              <span className="walk-dot" style={{ background: l.colour }} aria-hidden="true" />
              {l.label}: <strong>{Math.round(at).toLocaleString()} m</strong> of {Math.round(total).toLocaleString()} m
              {arrived && (mPerMin ? ` · arrived after ${walkingTime(total, mPerMin)}` : ' · arrived')}
            </li>
          )
        })}
      </ul>
      <span className="walk-note">
        All walk at the same speed{mPerMin ? ` (${mPerMin} m a minute, your profile's speed on the flat; slopes and steps take longer)` : ''},
        greatly sped up{faster ? `: about ${faster.toLocaleString()} times faster` : ''}. The longest takes {WALK_SECONDS} seconds.
      </span>
    </div>
  )
}
