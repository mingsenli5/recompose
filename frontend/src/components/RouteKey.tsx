import { CANNOT_USE, GRADE_ORDER, GRADES } from '../grades'

// The key under the map: each grade's line pattern, in words as well as colour, and the red edge
// for parts this profile can't use (only shown when the plan has some).
export function RouteKey({ showCannotUse }: { showCannotUse: boolean }) {
  return (
    <section className="route-key" aria-labelledby="route-key-heading">
      <h3 id="route-key-heading">How sure we are about each part of the route</h3>
      <ul>
        {GRADE_ORDER.map((grade) => {
          const { icon, label, meaning, color, dash } = GRADES[grade]
          return (
            <li key={grade}>
              <svg className="route-key-line" viewBox="0 0 48 12" aria-hidden="true">
                <line x1="2" y1="6" x2="46" y2="6" stroke="#ffffff" strokeWidth="9" strokeLinecap="round" />
                <line x1="2" y1="6" x2="46" y2="6" stroke={color} strokeWidth="5" strokeDasharray={dash} strokeLinecap="round" />
              </svg>
              <span>
                <strong>
                  {icon} {label}:
                </strong>{' '}
                {meaning}
              </span>
            </li>
          )
        })}
        {showCannotUse && (
          <li>
            <svg className="route-key-line" viewBox="0 0 48 12" aria-hidden="true">
              <line x1="2" y1="6" x2="46" y2="6" stroke={CANNOT_USE.color} strokeWidth="11" strokeLinecap="round" />
              <line x1="2" y1="6" x2="46" y2="6" stroke={GRADES.confirmed.color} strokeWidth="5" strokeLinecap="round" />
            </svg>
            <span>
              <strong>
                {CANNOT_USE.icon} {CANNOT_USE.label}:
              </strong>{' '}
              {CANNOT_USE.meaning}
            </span>
          </li>
        )}
      </ul>
      <p className="route-key-tip">Tap a part of the route to see the street and why.</p>
    </section>
  )
}
