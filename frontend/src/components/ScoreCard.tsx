import { BAND_LABELS } from '../bands'
import type { Fact, Score, Verdict } from '../services/plan/types'
import { ScoreDial } from './ScoreDial'

// The plan in words first: can you manage it on your own, and what to expect on the way. Then the score,
// which is for comparing plans (it can't say whether there's a part you can't do). Everything here is
// decided by the back end (expect.py, scoring.py); this only shows it.
export function ScoreCard({ score, verdict, expect = [] }: { score: Score; verdict?: Verdict | null; expect?: Fact[] }) {
  return (
    <section className={`score-card verdict-${verdict?.level ?? 'none'}`} aria-labelledby="score-heading">
      {verdict ? (
        <>
          <h2 id="score-heading" className="verdict-headline">
            <span className="verdict-icon" aria-hidden="true">{verdict.level === 'alone' ? '✅' : '🟡'}</span> {verdict.headline}
          </h2>
          <ul className="verdict-why">
            {verdict.why.map((line) => (
              <li key={line}>{line}</li>
            ))}
          </ul>
        </>
      ) : (
        <h2 id="score-heading">Your plan</h2>
      )}
      {expect.length > 0 && (
        <>
          <h3 className="expect-heading">What to expect</h3>
          <dl className="expect">
            {expect.map((fact) => (
              <div key={fact.label}>
                <dt>{fact.label}</dt>
                <dd>{fact.value}</dd>
              </div>
            ))}
          </dl>
        </>
      )}
      <div className={`score-line band-${score.band ?? 'unknown'}`}>
        {score.percent !== null && score.band !== null && <ScoreDial percent={score.percent} band={score.band} />}
        <div className="score-words">
          {score.percent === null || score.band === null ? (
            <p>We can't score this plan yet.</p>
          ) : (
            <p>
              Score for comparing plans: <strong className="score-number">{score.percent}%</strong>
              <span className="score-band">{BAND_LABELS[score.band]}</span>
            </p>
          )}
          <p className="score-sure">How sure we are: {score.sure_percent}%</p>
          {/* The same figure as a bar (decoration: the words above say it). */}
          <span className="sure-bar" aria-hidden="true">
            <span style={{ width: `${score.sure_percent}%` }} />
          </span>
        </div>
      </div>
      <details className="score-why">
        <summary>Why this score</summary>
        <ul className="score-reasons">
          {score.reasons.map((reason) => (
            <li key={reason}>{reason}</li>
          ))}
        </ul>
      </details>
    </section>
  )
}
