import type { Grade } from './services/plan/types'

// How each grade looks on the map and in the key. The grade itself is decided only by the back end
// (router/grading.py); this file only gives it words, a colour and a line pattern, so the map never
// relies on colour alone.
export const GRADES: Record<Grade, { icon: string; label: string; meaning: string; color: string; dash?: string }> = {
  confirmed: {
    icon: '✅',
    label: 'Confirmed',
    meaning: 'everything you need here is on the map',
    color: '#1a7f37',
  },
  likely: {
    icon: '🟡',
    label: 'Likely',
    meaning: "something is guessed, such as a slope we can't measure well",
    color: '#bf8700',
    dash: '10 7',
  },
  unknown: {
    icon: '⚪',
    label: 'Not known',
    meaning: 'the main fact is missing, such as a crossing with nothing mapped',
    color: '#57606a',
    dash: '2 9',
  },
}

export const GRADE_ORDER: Grade[] = ['confirmed', 'likely', 'unknown']

// A part of the route this profile can't use (e.g. over the wheelchair slope limit) gets a red edge,
// whatever its grade: a grade says how sure we are, not whether it's fine.
export const CANNOT_USE = {
  icon: '⛔',
  label: "You can't use this part",
  meaning: 'the best route we found still has it, e.g. a slope over your limit',
  color: '#cf222e',
}
