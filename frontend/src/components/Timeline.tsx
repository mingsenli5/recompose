import type { DayTiming, Stop } from '../services/plan/types'

// The day in order: when it starts, the walk to each stop, when you'd arrive and leave, numbered to match
// the pins on the map, each with a button for its details (the way in without the map, e.g. with a screen
// reader). Every time is worked out by the back end (timing.py); this only shows them. Problems with the
// times (a deadline missed, a place closed) come first, each with its fix.
export function Timeline({ stops, timing, onOpenVenue }: {
  stops: Stop[]
  timing?: DayTiming | null
  onOpenVenue: (venueId: string) => void
}) {
  const serious = timing?.problems.filter((p) => p.kind !== 'hours_unknown') ?? []
  const hoursUnknown = new Set(timing?.problems.filter((p) => p.kind === 'hours_unknown').map((p) => p.venue_id))
  return (
    <section aria-labelledby="timeline-heading">
      <h2 id="timeline-heading">Your day</h2>
      {timing && (
        <p className="timeline-intro">
          {timing.day}, starting at <strong>{timing.start}</strong> {timing.start_asked ? '(the time you asked for)' : '(now)'}.
          Times are estimates.
        </p>
      )}
      {serious.length > 0 && (
        <ul className="time-problems" role="status">
          {serious.map((problem) => (
            <li key={problem.kind + problem.venue_id}>
              <span aria-hidden="true">⚠</span>
              <span>
                {problem.message}
                {problem.fix && (
                  <>
                    {' '}
                    <strong>Try:</strong> {problem.fix}
                  </>
                )}
              </span>
            </li>
          ))}
        </ul>
      )}
      <ol className="timeline">
        {timing && (
          <li className="timeline-start">
            <span className="timeline-dot" aria-hidden="true" />
            <time className="timeline-time">{timing.start}</time>
            <span className="timeline-name">Start</span>
          </li>
        )}
        {stops.map((stop, i) => (
          <StopRow key={`${stop.venue_id}-${i}`} stop={stop} number={i + 1} hoursUnknown={hoursUnknown.has(stop.venue_id)}
            onOpenVenue={onOpenVenue} />
        ))}
        {timing?.end_arrive && (
          <>
            <li className="timeline-walk">
              <span>
                {timing.end_walk_minutes} min walk
                {timing.end_rest_minutes ? ` + ${timing.end_rest_minutes} min rests` : ''}
              </span>
            </li>
            <li className="timeline-start">
              <span className="timeline-dot timeline-dot-end" aria-hidden="true" />
              <time className="timeline-time">{timing.end_arrive}</time>
              <span className="timeline-name">End</span>
            </li>
          </>
        )}
      </ol>
    </section>
  )
}

function StopRow({ stop, number, hoursUnknown, onOpenVenue }: {
  stop: Stop
  number: number
  hoursUnknown: boolean
  onOpenVenue: (venueId: string) => void
}) {
  const stay = stop.stay_minutes ? `${stop.arrive}–${stop.leave}` : stop.arrive
  return (
    <>
      {stop.walk_minutes != null && (
        <li className="timeline-walk">
          <span>
            {stop.walk_minutes} min walk
            {stop.rest_minutes ? ` + ${stop.rest_minutes} min rests` : ''}
          </span>
        </li>
      )}
      <li className="timeline-stop">
        <span className="timeline-number" aria-hidden="true">
          {number}
        </span>
        <span className="timeline-main">
          <span className="timeline-line">
            {stay && <time className="timeline-time">{stay}</time>}
            <span className="timeline-name">{stop.name}</span>
          </span>
          {(stop.stay_minutes || hoursUnknown) && (
            <span className="timeline-sub">
              {stop.stay_minutes ? `${stop.stay_minutes} min here` : ''}
              {stop.stay_minutes && hoursUnknown ? ' · ' : ''}
              {hoursUnknown && 'opening hours not known: worth checking'}
            </span>
          )}
        </span>
        <button type="button" className="timeline-details" onClick={() => onOpenVenue(stop.venue_id)}>
          Details<span className="visually-hidden"> about {stop.name}</span>
        </button>
      </li>
    </>
  )
}
