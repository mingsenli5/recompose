import { crossingHTML, POINT_LEVEL } from '../grades'
import type { MapPiece, Plan } from '../services/plan/types'

type Note = { key: string; icon: React.ReactNode; text: string; at: [number, number] }

// Under the plan map: what's worth knowing on the route, in words, each with a Show button that flies the
// map there. The same things as on the map (numbered ⚠ the same), so nothing is only findable by looking.
export function RouteNotes({ plan, onShow }: { plan: Plan; onShow: (at: [number, number]) => void }) {
  const cantUse: Note[] = plan.warnings.map((w, i) => ({
    key: `w${i}`,
    icon: <span className="warning-pin"><b>⚠ {i + 1}</b></span>,
    text: w.label,
    at: [w.lat, w.lon],
  }))
  const steps: Note[] = stepsOnRoute(plan.route_pieces).map((p, i) => ({
    key: `s${i}`,
    icon: <span aria-hidden="true">🪜</span>,
    text: `Steps on ${p.name} (leg ${p.leg})${p.details[0] ? `: ${p.details[0]}` : ''}`,
    at: middle(p),
  }))
  const crossings: Note[] = plan.points
    .filter((p) => p.level !== 'ok')
    .map((p, i) => ({
      key: `c${i}`,
      icon: <span dangerouslySetInnerHTML={{ __html: crossingHTML(p.level) }} />,
      text: `${p.label} (${POINT_LEVEL[p.level].words})`,
      at: [p.lat, p.lon],
    }))
  const groups: [string, Note[]][] = [
    ["Parts you can't use", cantUse],
    ['Steps', steps],
    ['Crossings and kerbs to take care at, or with nothing mapped', crossings],
  ]
  return (
    <section className="route-notes" aria-labelledby="route-notes-heading">
      <h3 id="route-notes-heading">Along the route</h3>
      {groups.every(([, notes]) => notes.length === 0) && <p>Nothing to flag on this route.</p>}
      {groups
        .filter(([, notes]) => notes.length > 0)
        .map(([heading, notes]) => (
          <div key={heading}>
            <h4>
              {heading} ({notes.length})
            </h4>
            <ol>
              {notes.map((note) => (
                <li key={note.key}>
                  <span>{note.icon}</span>
                  <span>{note.text}</span>
                  <button type="button" onClick={() => onShow(note.at)}>
                    Show<span className="visually-hidden"> on the map</span>
                  </button>
                </li>
              ))}
            </ol>
          </div>
        ))}
    </section>
  )
}

// Each flight of steps once: the first piece of each run of steps on the same street.
function stepsOnRoute(pieces: MapPiece[]) {
  return pieces.filter((p, i) => p.steepness === 'steps' && !(i > 0 && pieces[i - 1].steepness === 'steps' && pieces[i - 1].name === p.name))
}

const middle = (p: MapPiece): [number, number] => p.line[Math.floor(p.line.length / 2)]
