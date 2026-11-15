import type { Answer, ChecklistItem, FilledBy } from './services/venues/types'

// The checklist in plain words. The items and answers are decided by the back end (schemas.py); this file
// only gives them words. Record<...> makes TypeScript complain if an item is missing.
export const ITEM_WORDS: Record<ChecklistItem, string> = {
  step_free_entrance: 'Step-free entrance',
  wide_doorway: 'Wide doorway',
  easy_door: "Door that's easy to open",
  ramp_or_lift: 'Ramp or lift',
  level_floor: 'Level floor',
  handrails: 'Handrails',
  accessible_toilet: 'Accessible toilet',
  seating: 'Seating',
  seats_with_armrests: 'Seats with armrests',
  lowered_counter: 'Lowered counter',
  good_lighting: 'Good lighting',
  good_contrast: 'Good contrast',
  clear_signs: 'Clear signs',
  tactile_or_braille_signs: 'Tactile or Braille signs',
  tactile_paving: 'Tactile paving',
  quiet: 'Quiet',
}

// The same groups as the checklist in schemas.py.
export const ITEM_GROUPS: { heading: string; items: ChecklistItem[] }[] = [
  { heading: 'Getting in and around', items: ['step_free_entrance', 'wide_doorway', 'easy_door', 'ramp_or_lift', 'level_floor', 'handrails'] },
  { heading: 'Inside', items: ['accessible_toilet', 'seating', 'seats_with_armrests', 'lowered_counter'] },
  { heading: 'Seeing', items: ['good_lighting', 'good_contrast', 'clear_signs', 'tactile_or_braille_signs', 'tactile_paving'] },
  { heading: 'Noise', items: ['quiet'] },
]

export const ANSWER_WORDS: Record<Answer, { icon: string; words: string }> = {
  yes: { icon: '✓', words: 'Yes' },
  no: { icon: '✗', words: 'No' },
  cant_tell: { icon: '?', words: "Can't tell from the photos" },
  not_shown: { icon: '–', words: 'Not shown in any photo' },
}

export const FILLED_BY_WORDS: Record<FilledBy, string> = {
  ai: 'Gemini (AI)',
  ai_review: 'changed by an AI review',
  team: 'checked by the team',
}

// Must match AI_REVIEWER in backend/src/backend/schemas.py: checked_by when the check was an AI, not a person.
export const AI_REVIEWER = 'Claude Code (AI review)'
