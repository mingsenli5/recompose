import type { DontKnow, Plan, PlanAnswer } from '../services/plan/types'

// The parts of an answer around the plan itself: the message (labelled when Gemini wrote it), code's
// notes, "I don't know", better plans and what Gemini did. Small pieces, used by App.tsx.

export function AnswerMessage({ answer }: { answer: PlanAnswer }) {
  if (!answer.message) return null
  return (
    <p className={`answer-message by-${answer.message_by}`}>
      {answer.message_by === 'gemini' && <span className="ai-label">Written by Gemini (AI): </span>}
      {answer.message_by === 'gemini_saved' && (
        <span className="ai-label">Written by Gemini (AI) earlier, saved for the demo: </span>
      )}
      {answer.message}
    </p>
  )
}

export function Notes({ notes }: { notes: string[] }) {
  if (notes.length === 0) return null
  return (
    <ul className="notes">
      {notes.map((note) => (
        <li key={note}>{note}</li>
      ))}
    </ul>
  )
}

export function DontKnowCard({ dontKnow, offered }: { dontKnow: DontKnow; offered: string[] }) {
  return (
    <section className="dont-know" aria-labelledby="dont-know-heading">
      <h2 id="dont-know-heading">{dontKnow.cant}</h2>
      <p>
        <strong>Why: </strong>
        {dontKnow.why}
      </p>
      <p>
        <strong>What we can offer: </strong>
        {dontKnow.closest}
      </p>
      {offered.length > 0 && (
        <ul>
          {offered.map((name) => (
            <li key={name}>{name}</li>
          ))}
        </ul>
      )}
      <p className="ai-label">Written by Gemini (AI), in the fixed shape our code checks.</p>
    </section>
  )
}

export function BetterPlans({ plans, onShow }: { plans: Plan[]; onShow: (plan: Plan) => void }) {
  if (plans.length === 0) return null
  return (
    <section aria-labelledby="better-heading">
      <h2 id="better-heading">Better plans</h2>
      <ul className="better-plans">
        {plans.map((plan) => (
          <li key={plan.stops.map((s) => s.name).join('>')}>
            <span>
              {plan.score.percent === null ? 'Not known' : `${plan.score.percent}%`}:{' '}
              {plan.stops.map((s) => s.name).join(' → ')}
            </span>
            <button type="button" onClick={() => onShow(plan)}>
              Show this plan
            </button>
          </li>
        ))}
      </ul>
    </section>
  )
}

export function GeminiTrace({ trace }: { trace: string[] }) {
  if (trace.length === 0) return null
  return (
    <details className="trace">
      <summary>What Gemini did ({trace.length} steps)</summary>
      <ol>
        {trace.map((step, i) => (
          <li key={`${i}-${step}`}>{step}</li>
        ))}
      </ol>
    </details>
  )
}
