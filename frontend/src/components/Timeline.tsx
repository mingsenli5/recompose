import type { Stop } from '../services/plan/types'

// The stops in order, numbered to match the pins on the map.
export function Timeline({ stops }: { stops: Stop[] }) {
  return (
    <section aria-labelledby="timeline-heading">
      <h2 id="timeline-heading">Your day</h2>
      <ol className="timeline">
        {stops.map((stop, i) => (
          <li key={`${stop.name}-${stop.arrive}`}>
            <span className="timeline-number" aria-hidden="true">
              {i + 1}
            </span>
            {stop.arrive && <time className="timeline-time">{stop.arrive}</time>}
            <span className="timeline-name">{stop.name}</span>
          </li>
        ))}
      </ol>
    </section>
  )
}
