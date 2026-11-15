import { BUSY_ROAD, CANNOT_USE, crossingHTML, GRADE_ORDER, GRADES, ORDINARY, POINT_LEVEL, STEEPNESS, STEEPNESS_ORDER } from '../grades'
import { BENCHES_WITHIN_M, TOILETS_WITHIN_M, type Layer, type MapView } from '../mapLayers'
import type { Plan } from '../services/plan/types'

// The key under the plan map, in words as well as colour, in groups: what the route line's colours mean
// in the chosen view, other lines, crossings and kerbs, and what's near the route. Only layers that are on.
export function RouteKey({ view, layers, plan }: { view: MapView; layers: Layer[]; plan: Plan }) {
  const on = (layer: Layer) => layers.includes(layer)
  const ordinary = plan.ordinary_route
  const showCantUse = on('warnings') && plan.warnings.length > 0
  return (
    <section className="route-key" aria-labelledby="route-key-heading">
      <h3 id="route-key-heading">Map key</h3>
      <div className="route-key-groups">
        <KeyGroup
          title={view === 'sure' ? 'The route line: how sure we are' : 'The route line: how steep'}
          note={view === 'sure' ? undefined : 'Wider means steeper. Paler means we are not sure of the slope (e.g. a short piece or a bridge).'}
        >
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
                  </LineRow>
                )
              })}
          {showCantUse && (
            <li>
              <span className="key-symbols" aria-hidden="true">
                <span className="warning-pin">
                  <b>⚠ 1</b>
                </span>
              </span>
              <span>
                <strong>{CANNOT_USE.label}</strong> (red edge): the best route we found still has it, e.g. a slope over
                your limit. Numbered in walking order, as in "Along the route".
              </span>
            </li>
          )}
        </KeyGroup>
        {(on('ordinary') || on('busy')) && (
          <KeyGroup title="Other lines">
            {on('ordinary') && (
              <LineRow color={ORDINARY.color} width={ORDINARY.weight} dash={ORDINARY.dash} edge="transparent">
                <strong>Ordinary shortest way</strong> (what a normal map app would take): {ordinary.length_m.toLocaleString()} m,{' '}
                {steps(ordinary.flights_of_steps)}. <strong>Ours:</strong> {plan.length_m.toLocaleString()} m, {steps(plan.flights_of_steps)}.
              </LineRow>
            )}
            {on('busy') && (
              <LineRow color={BUSY_ROAD.color} width={12} edge="transparent" opacity={0.35}>
                <strong>Near a busy road:</strong> a wide glow under 100 m away, wider under 25 m (an estimate from
                distance to main roads, not measured noise)
              </LineRow>
            )}
          </KeyGroup>
        )}
        {on('points') && (
          <KeyGroup title="Crossings and kerbs" note="Tap one on the map for details.">
            {CROSSING_KEY.map(({ level, example }) => (
              <li key={level}>
                <span className="key-symbols" aria-hidden="true">
                  <span dangerouslySetInnerHTML={{ __html: crossingHTML(level) }} />
                </span>
                <span>
                  <strong>{capitalise(POINT_LEVEL[level].words)}:</strong> {example}
                </span>
              </li>
            ))}
          </KeyGroup>
        )}
        {(on('benches') || on('toilets')) && (
          <KeyGroup title="Near the route">
            {on('benches') && (
              <li>
                <span className="key-symbols" aria-hidden="true">
                  <span className="bench-dot" />
                </span>
                <span>
                  <strong>Benches</strong> within {BENCHES_WITHIN_M} m
                </span>
              </li>
            )}
            {on('toilets') && (
              <li>
                <span className="key-symbols" aria-hidden="true">
                  <span className="toilet-pin accessible">🚻</span>
                </span>
                <span>
                  <strong>Toilets</strong> within {TOILETS_WITHIN_M} m (green edge: wheelchair accessible; tap one for
                  details)
                </span>
              </li>
            )}
          </KeyGroup>
        )}
      </div>
      <p className="route-key-tip">Tap a part of the route for the street, its slope, surface and why.</p>
    </section>
  )
}

// The three crossing rings, each on its own line, with an example of what puts a crossing in it.
const CROSSING_KEY = [
  { level: 'ok', example: 'e.g. it beeps or vibrates' },
  { level: 'care', example: 'e.g. no lights, or a raised kerb' },
  { level: 'unknown', example: 'the map has no details about it (grey ring with ?)' },
] as const

const capitalise = (text: string) => text.charAt(0).toUpperCase() + text.slice(1)

// One group of the key: a small heading, an optional note under it, and its lines.
function KeyGroup({ title, note, children }: { title: string; note?: string; children: React.ReactNode }) {
  return (
    <div className="key-group">
      <h4>{title}</h4>
      {note && <p className="key-group-note">{note}</p>}
      <ul>{children}</ul>
    </div>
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
