import { AI_REVIEWER, ANSWER_WORDS, FILLED_BY_WORDS, ITEM_GROUPS, ITEM_WORDS } from '../checklistWords'
import type { Checklist } from '../services/venues/types'

// The fixed accessibility checklist in plain words, with who filled and who checked it.
export function VenueChecklist({ checklist }: { checklist: Checklist }) {
  return (
    <section aria-labelledby="checklist-heading">
      <h3 id="checklist-heading">Checklist from the photos</h3>
      <p className="checklist-who">
        Filled in by Gemini (AI) from the photos.{' '}
        {checklist.checked_by === null
          ? 'Not checked yet.'
          : checklist.checked_by === AI_REVIEWER
            ? 'Checked by an AI review (Claude Code), not a person.'
            : `Checked by ${checklist.checked_by} (team).`}
      </p>
      {ITEM_GROUPS.map((group) => (
        <div key={group.heading}>
          <h4>{group.heading}</h4>
          <ul className="checklist">
            {group.items.map((item) => {
              const answer = checklist.answers[item]
              const { icon, words } = ANSWER_WORDS[answer.answer]
              return (
                <li key={item} className={`answer-${answer.answer}`}>
                  <span className="answer-icon" aria-hidden="true">{icon}</span>
                  <div>
                    <strong>{ITEM_WORDS[item]}:</strong> {words}
                    <p className="answer-reason">
                      {answer.reason} <span className="ai-label">({FILLED_BY_WORDS[answer.by]})</span>
                    </p>
                  </div>
                </li>
              )
            })}
          </ul>
        </div>
      ))}
    </section>
  )
}
