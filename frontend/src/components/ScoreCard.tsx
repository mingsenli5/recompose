import { BAND_LABELS } from '../bands'
import type { Score } from '../services/plan/types'

export function ScoreCard({ score }: { score: Score }) {
  return (
    <section className={`score-card band-${score.band ?? 'unknown'}`} aria-labelledby="score-heading">
      {score.percent === null || score.band === null ? (
        <h2 id="score-heading">We can't score this plan yet</h2>
      ) : (
        <>
          <h2 id="score-heading">
            This plan scores <span className="score-number">{score.percent}%</span> for you
          </h2>
          <p className="score-band">{BAND_LABELS[score.band]}</p>
        </>
      )}
      <p className="score-sure">How sure we are: {score.sure_percent}%</p>
      <ul className="score-reasons">
        {score.reasons.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>
    </section>
  )
}
