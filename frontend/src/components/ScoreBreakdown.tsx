import { BAND_LABELS } from '../bands'
import type { ScorePart } from '../services/plan/types'

// The score part by part, in the order of the day: each leg, each venue and the whole-day checks, with
// the back end's own band words and reasons. The plan scores as its weakest part, so this shows which
// part pulls it down. Legs come in the order of the day, so the n-th leg here is leg n on the map.
export function ScoreBreakdown({
  parts,
  shownLeg,
  onShowLeg,
  onOpenVenue,
}: {
  parts: ScorePart[]
  shownLeg: number | null
  onShowLeg: (leg: number | null) => void
  onOpenVenue: (venueId: string) => void
}) {
  if (parts.length === 0) return null
  const legNumbers = parts.map((part, i) => (part.kind === 'leg' ? parts.slice(0, i + 1).filter((p) => p.kind === 'leg').length : null))
  return (
    <section aria-labelledby="breakdown-heading">
      <h2 id="breakdown-heading">Part by part</h2>
      <ol className="breakdown">
        {parts.map((part, i) => {
          const leg = legNumbers[i]
          return (
            <li key={`${part.kind}-${part.name}`} className={`breakdown-part band-${part.band ?? 'unknown'}`}>
              <h3>
                {part.kind === 'venue' ? `Stop: ${part.name}` : part.name}:{' '}
                {part.percent === null || part.band === null ? (
                  'not known'
                ) : (
                  <>
                    {part.percent}% · {BAND_LABELS[part.band]}
                  </>
                )}
              </h3>
              <p className="breakdown-sure">How sure we are: {part.sure_percent}%</p>
              {part.reasons.length > 0 && (
                <ul>
                  {part.reasons.map((reason) => (
                    <li key={reason}>{reason}</li>
                  ))}
                </ul>
              )}
              {leg !== null && (
                <button type="button" aria-pressed={shownLeg === leg} onClick={() => onShowLeg(shownLeg === leg ? null : leg)}>
                  {shownLeg === leg ? 'Show the whole route' : `Show leg ${leg} on the map`}
                </button>
              )}
              {part.venue_id !== null && (
                <button type="button" onClick={() => onOpenVenue(part.venue_id as string)}>
                  See details<span className="visually-hidden"> about {part.name}</span>
                </button>
              )}
            </li>
          )
        })}
      </ol>
    </section>
  )
}
