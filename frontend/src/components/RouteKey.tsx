import { BUSY_ROAD, CANNOT_USE, crossingHTML, GRADE_ORDER, GRADES, ORDINARY, STEEPNESS, STEEPNESS_ORDER } from '../grades'
import { BENCHES_WITHIN_M, TOILETS_WITHIN_M, type Layer, type MapView } from '../mapLayers'
import type { Plan } from '../services/plan/types'

// The key under the plan map, in words as well as colour: the route's colours for the chosen view, then a
// line for each layer that's on, including our route against the ordinary shortest way.
export function RouteKey({ view, layers, plan }: { view: MapView; layers: Layer[]; plan: Plan }) {
  const on = (layer: Layer) => layers.includes(layer)
  const ordinary = plan.ordinary_route
  return (
    <section className="route-key" aria-labelledby="route-key-heading">
      <h3 id="route-key-heading">{view === 'sure' ? 'How sure we are about each part of the route' : 'How steep each part is'}</h3>
      <ul>
        {view === 'sure'
          ? GRADE_ORDER.map((grade) => {
              const { icon, label, meaning, color, dash } = GRADES[grade]
              return (
                <LineRow key={grade} color={color} width={5} dash={dash}>
                  <strong>
                    {icon} {label}:
                  </strong>{' '}
                  {meaning}
                </LineRow>
              )
            })
          : STEEPNESS_ORDER.map((level) => {
              const { label, meaning, color, weight, dash } = STEEPNESS[level]
              return (
                <LineRow key={level} color={color} width={weight - 1} dash={dash}>
                  <strong>{label}:</strong> {meaning}
                  {level === 'level' && ' (paler: a slope we are not sure of, e.g. a short piece or a bridge)'}
                </LineRow>
              )
            })}
        {on('warnings') && plan.warnings.length > 0 && (
          <li>
            <span className="key-symbols" aria-hidden="true">
              <span className="warning-pin">
                <b>⚠ 1</b>
              </span>
            </span>
            <span>
              <strong>{CANNOT_USE.label}</strong> (red edge on the route): the best route we found still has it, e.g. a
              slope over your limit. Numbered in walking order, as in "Along the route" below.
            </span>
          </li>
        )}
        {on('ordinary') && (
          <LineRow color={ORDINARY.color} width={ORDINARY.weight} dash={ORDINARY.dash} edge="transparent">
            <strong>Ordinary shortest way</strong> (what a normal map app would take): {ordinary.length_m.toLocaleString()} m,{' '}
            {steps(ordinary.flights_of_steps)}. <strong>Ours:</strong> {plan.length_m.toLocaleString()} m, {steps(plan.flights_of_steps)}.
          </LineRow>
        )}
        {on('points') && (
          <li>
            <span className="key-symbols" aria-hidden="true">
              {(['ok', 'care', 'unknown'] as const).map((level) => (
                <span key={level} dangerouslySetInnerHTML={{ __html: crossingHTML(level) }} />
              ))}
            </span>
            <span>
              <strong>Crossings and kerbs on the route:</strong> green ring fine (e.g. beeps or vibrates), amber ring take
              care (e.g. no lights, raised kerb), grey ring with ? nothing mapped. Tap one for details.
            </span>
          </li>
        )}
        {on('benches') && (
          <li>
            <span className="key-symbols" aria-hidden="true">
              <span className="bench-dot" />
            </span>
            <span>
              <strong>Benches</strong> within {BENCHES_WITHIN_M} m of the route
            </span>
          </li>
        )}
        {on('toilets') && (
          <li>
            <span className="key-symbols" aria-hidden="true">
              <span className="toilet-pin accessible">🚻</span>
            </span>
            <span>
              <strong>Toilets</strong> within {TOILETS_WITHIN_M} m of the route (green edge: wheelchair accessible; tap
              one for details)
            </span>
          </li>
        )}
        {on('busy') && (
          <LineRow color={BUSY_ROAD.color} width={12} edge="transparent" opacity={0.35}>
            <strong>Near a busy road:</strong> a wide glow under 100 m away, wider under 25 m (an estimate from
            distance to main roads, not measured noise)
          </LineRow>
        )}
      </ul>
      <p className="route-key-tip">Tap a part of the route for the street, its slope, surface and why.</p>
    </section>
  )
}

function steps(n: number) {
  return n === 0 ? 'no steps' : `${n} flight${n === 1 ? '' : 's'} of steps`
}

function LineRow({ color, width, dash, edge = '#ffffff', opacity = 1, children }: {
  color: string
  width: number
  dash?: string
  edge?: string
  opacity?: number
  children: React.ReactNode
}) {
  return (
    <li>
      <svg className="route-key-line" viewBox="0 0 48 16" aria-hidden="true">
        <line x1="3" y1="8" x2="45" y2="8" stroke={edge} strokeWidth={width + (edge === '#ffffff' ? 4 : 6)} strokeLinecap="round" />
        <line x1="3" y1="8" x2="45" y2="8" stroke={color} strokeWidth={width} strokeDasharray={dash} strokeLinecap="round" opacity={opacity} />
      </svg>
      <span>{children}</span>
    </li>
  )
}
