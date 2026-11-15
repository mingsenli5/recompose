import type { Stop } from '../services/plan/types'

// The stops in order, numbered to match the pins on the map, each with a button for its details
// (the way in without the map, e.g. with a screen reader).
export function Timeline({ stops, onOpenVenue }: { stops: Stop[]; onOpenVenue: (venueId: string) => void }) {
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
            <button type="button" className="timeline-details" onClick={() => onOpenVenue(stop.venue_id)}>
              Details<span className="visually-hidden"> about {stop.name}</span>
            </button>
          </li>
        ))}
      </ol>
    </section>
  )
}
