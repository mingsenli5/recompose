import { CircleMarker, Tooltip } from 'react-leaflet'
import { lengthOf, pointAlong } from '../walk'

export type WalkLine = { id: string; label: string; line: [number, number][]; colour: string }

// Inside a map: one dot per route, each `walked` metres along its own route (stopping at its end), with its
// name next to it, so you can see which arrives first.
export function WalkDots({ lines, walked }: { lines: WalkLine[]; walked: number }) {
  return lines.map((l) => {
    const arrived = walked >= lengthOf(l.line)
    return (
      <CircleMarker
        key={l.id}
        center={pointAlong(l.line, walked)}
        radius={11}
        pathOptions={{ color: '#ffffff', weight: 3, fillColor: l.colour, fillOpacity: 1 }}
        interactive={false}
      >
        <Tooltip direction="right" offset={[10, 0]} permanent className="walk-label">
          {l.label}
          {arrived ? ' · arrived' : ''}
        </Tooltip>
      </CircleMarker>
    )
  })
}

// Under a map: the walk's buttons, and how far each dot has got.
export function WalkControls({ lines, walk }: {
  lines: WalkLine[]
  walk: { walked: number; playing: boolean; started: boolean; done: boolean; play: () => void; pause: () => void; stop: () => void }
}) {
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
      <ul className="walk-progress" aria-live="off">
        {lines.map((l) => {
          const total = lengthOf(l.line)
          const at = Math.min(walk.walked, total)
          return (
            <li key={l.id}>
              <span className="walk-dot" style={{ background: l.colour }} aria-hidden="true" />
              {l.label}: {Math.round(at).toLocaleString()} of {Math.round(total).toLocaleString()} m
              {walk.started && at >= total ? ' · arrived' : ''}
            </li>
          )
        })}
      </ul>
      <span className="walk-note">All walk at the same speed, sped up: the longest takes 30 seconds.</span>
    </div>
  )
}
