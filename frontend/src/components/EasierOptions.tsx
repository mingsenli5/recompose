import { useQuery } from '@tanstack/react-query'
import { useMemo, useState } from 'react'
import { EASIER_OTHER, ORDINARY } from '../grades'
import { planAPI } from '../services/plan/api'
import { dayRequest } from '../services/plan/dayRequest'
import type { EasierStop, Plan } from '../services/plan/types'
import { lengthOf, useWalk } from '../walk'
import { EasierMap, type MapOption } from './EasierMap'
import { WalkControls, type WalkLine } from './WalkDots'
import { WalkStatus } from './WalkStatus'

// The "Easier options" tab by the plan map: for each stop that makes the day hard, a place of the same kind that
// makes that part of the day easier (worked out and scored by the back end, easier.py), or an honest "no easier
// one" with why and the closest thing. Every easier option is on the map; the chosen one (at first, the easiest)
// is coloured by steepness, and its details are on the right. Tap another option on the map, or in the list on
// the right, to choose it.
export function EasierOptions({ plan, blocked, onOpenVenue }: {
  plan: Plan
  blocked: string[]
  onOpenVenue: (venueId: string) => void
}) {
  const good = plan.score.band === 'good'
  const answer = useQuery({
    queryKey: ['easier', plan.route, blocked],
    queryFn: () => planAPI.easier(dayRequest(plan, blocked)),
    enabled: !good,
    retry: false,
  })
  const [picked, setPicked] = useState<string | null>(null)
  const stops = useMemo(() => answer.data?.stops ?? [], [answer.data])
  const options = useMemo(() => mapOptions(stops, plan), [stops, plan])
  // The easiest option: the one whose whole day scores highest (the first, if they're equal).
  const easiest = options.reduce<MapOption | null>(
    (best, o) => (best === null || (o.plan.score.percent ?? 0) > (best.plan.score.percent ?? 0) ? o : best),
    null,
  )
  const chosen = options.find((o) => o.id === picked) ?? easiest
  const chosenStop = stops.find((s) => s.venue_id === chosen?.id)
  // The demo walk: your plan and every easier option, side by side at the same speed.
  const walkLines = useMemo((): WalkLine[] => [
    { id: 'current', label: 'Your plan', line: plan.route, colour: '#57606a', profile: plan.profile },
    ...options.map((o) => ({ id: o.id, label: `With ${o.name}`, line: o.plan.route, colour: o === chosen ? '#0b57d0' : EASIER_OTHER })),
  ], [plan, options, chosen])
  const walk = useWalk(Math.max(0, ...walkLines.map((l) => lengthOf(l.line))), JSON.stringify(plan.route) + options.length)
  return (
    <section className="easier big-map" aria-labelledby="easier-heading">
      <h3 id="easier-heading" className="visually-hidden">
        Easier options
      </h3>
      {good && <p className="easier-intro">Your day is already good for you, so there's nothing easier to suggest.</p>}
      {!good && (
        <p className="easier-intro">
          If a stop makes your day hard, here's a place of the same kind that makes it easier, or why there isn't one.
          Each is worked out and scored the same way as your plan.
        </p>
      )}
      {answer.isPending && !good && <p className="hint">Looking for easier places… (a few seconds)</p>}
      {answer.isError && (
        <p className="error" role="alert">
          {answer.error.message}
        </p>
      )}
      {answer.data && (
        <div className="easier-layout">
          <div className="easier-map-block">
            <WalkControls lines={walkLines} walk={walk} mPerMin={plan.timing?.walk_m_per_min || undefined} />
            <div className="map-frame">
              {walk.started && (
                <WalkStatus pieces={(chosen?.plan ?? plan).route_pieces} walked={walk.walked}
                  who={chosen ? `With ${chosen.name}` : 'Your plan'} />
              )}
              <EasierMap current={plan} options={options} chosen={chosen} onChoose={setPicked} onOpenVenue={onOpenVenue}
                walk={walk.started ? { lines: walkLines, walked: walk.walked } : null} />
            </div>
            <MapKey chosen={chosen} others={options.length - 1} />
          </div>
          <div className="easier-side">
            {options.length === 0 && (
              <div className="easier-card easier-none">
                <p className="easier-head">
                  <strong>No easier options for this day.</strong>
                </p>
                <p>
                  {stops.length === 0
                    ? "This trip goes straight to a point on the map, with no places on the way. Easier options suggest another place of the same kind instead of one on your day, so there's nothing to swap here."
                    : 'None of the places on your day has an easier one of the same kind that we know. Each stop below says why.'}
                </p>
              </div>
            )}
            {chosenStop && (
              <>
                <p className="easier-side-label">{chosen === easiest ? 'The easiest option' : 'The option you chose'}</p>
                <StopDetails stop={chosenStop} />
              </>
            )}
            {options.length > 1 && (
              <>
                <p className="easier-side-label">Other easier options (or tap one on the map)</p>
                <ul className="easier-others">
                  {options
                    .filter((o) => o !== chosen)
                    .map((o) => (
                      <li key={o.id}>
                        <button type="button" onClick={() => setPicked(o.id)}>
                          <span className="easier-dot" aria-hidden="true" />
                          <span>
                            Instead of {o.replaced.name}: <strong>{o.name}</strong>
                          </span>
                        </button>
                      </li>
                    ))}
                </ul>
              </>
            )}
            {stops.some((s) => s.kind !== 'swap') && (
              <>
                <p className="easier-side-label">{options.length ? 'The other stops' : 'Each stop'}</p>
                <ul className="easier-stops">
                  {stops
                    .filter((s) => s.kind !== 'swap')
                    .map((s) => (
                      <li key={s.venue_id}>
                        <StopDetails stop={s} />
                      </li>
                    ))}
                </ul>
              </>
            )}
          </div>
        </div>
      )}
    </section>
  )
}

// The easier options, ready for the map: each with where its easier place is and the place it replaces.
function mapOptions(stops: EasierStop[], plan: Plan): MapOption[] {
  return stops.flatMap((s) => {
    const swap = s.swap
    const original = plan.stops.find((p) => p.venue_id === s.venue_id)
    const place = swap?.plan.stops.find((p) => p.venue_id === swap.venue_id)
    if (!swap || !original || !place) return []
    return [{ id: s.venue_id, name: swap.name, plan: swap.plan, at: [place.lat, place.lon] as [number, number],
      replaced: { name: original.name, lat: original.lat, lon: original.lon } }]
  })
}

function MapKey({ chosen, others }: { chosen: MapOption | null; others: number }) {
  return (
    <p className="easier-key">
      {chosen ? (
        <>
          <strong>Coloured line:</strong> the day with {chosen.name} ·{' '}
          <span className="easier-key-dash" style={{ borderColor: ORDINARY.color }} aria-hidden="true" />{' '}
          <strong>dashed line:</strong> your route now · <strong>hollow pin:</strong> the place it replaces
          {others > 0 && (
            <>
              {' '}
              · <span className="easier-dot" style={{ background: EASIER_OTHER }} aria-hidden="true" />{' '}
              <strong>purple:</strong> other easier options (tap one to see it)
            </>
          )}
        </>
      ) : (
        <>
          <strong>Coloured line:</strong> your day now
        </>
      )}{' '}
      · <strong>red edge and ⚠:</strong> parts you can't do on your own. Coloured by steepness, as on Your route.
    </p>
  )
}

function StopDetails({ stop }: { stop: EasierStop }) {
  if (stop.kind === 'fine' || stop.kind === 'kept') {
    return (
      <p className="easier-quiet">
        <strong>{stop.name}</strong>: {stop.message}
      </p>
    )
  }
  return (
    <div className={`easier-card easier-${stop.kind}`}>
      <p className="easier-head">
        <strong>{stop.name}</strong>
      </p>
      {stop.why_hard.length > 0 && <p className="easier-why-hard">Hard because: {stop.why_hard[0]}</p>}
      <p className="easier-message">
        <strong>{stop.message}</strong>
      </p>
      {stop.swap && (
        <>
          <ul className="easier-gains">
            {stop.swap.gains.map((g) => (
              <li key={g}>{g}</li>
            ))}
          </ul>
          {stop.swap.note && <p className="easier-note">{stop.swap.note}</p>}
        </>
      )}
      {stop.why && <p>{stop.why}</p>}
      {stop.closest && (
        <p>
          <strong>Closest:</strong> {stop.closest}
        </p>
      )}
    </div>
  )
}
