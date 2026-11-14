import type { Score } from '../services/plan/types'

// The score's band is shown in words as well as colour, so it doesn't rely on colour alone.
function band(percent: number): { label: string; className: string } {
  if (percent >= 75) return { label: 'Good', className: 'band-good' }
  if (percent >= 50) return { label: 'Some problems', className: 'band-some' }
  return { label: 'Likely problems', className: 'band-poor' }
}

export function ScoreCard({ score }: { score: Score }) {
  const { label, className } = band(score.percent)
  return (
    <section className={`score-card ${className}`} aria-labelledby="score-heading">
      <h2 id="score-heading">
        This plan scores <span className="score-number">{score.percent}%</span> for you
      </h2>
      <p className="score-band">{label}</p>
      <p className="score-sure">How sure we are: {score.sure_percent}%</p>
      <ul className="score-reasons">
        {score.reasons.map((reason) => (
          <li key={reason}>{reason}</li>
        ))}
      </ul>
    </section>
  )
}
