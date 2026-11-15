import type { Band } from './services/plan/types'

// The band comes from the back end (scoring.py decides the cut-offs); here it only gets its words.
// It's shown in words as well as colour, so it doesn't rely on colour alone.
export const BAND_LABELS: Record<Band, string> = {
  good: 'Good',
  some: 'Some problems',
  poor: 'Likely problems',
}
