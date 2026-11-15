import type { Grade, MapPoint, Steepness } from './services/plan/types'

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

// The steepness view: each level's words, colour and line width (wider = steeper, so not by colour alone).
// The levels are decided only by the back end (router/map_details.py).
export const STEEPNESS: Record<Steepness, { label: string; meaning: string; color: string; weight: number; dash?: string }> = {
  level: { label: 'Level', meaning: 'up to 2%', color: '#1a7f37', weight: 5 },
  gentle: { label: 'Gentle', meaning: 'under 1 in 20 (5%)', color: '#9a6700', weight: 7 },
  steep: { label: 'Steep', meaning: '1 in 20 (5%) up to 1 in 12 (8.3%)', color: '#d1242f', weight: 9 },
  very_steep: { label: 'Very steep', meaning: 'over 1 in 12 (8.3%)', color: '#6e0b1e', weight: 11 },
  steps: { label: 'Steps', meaning: 'a flight of steps', color: '#1f2328', weight: 7, dash: '2 6' },
}
export const STEEPNESS_ORDER: Steepness[] = ['level', 'gentle', 'steep', 'very_steep', 'steps']

// Easier options: the other easier days (not the chosen one), in plain purple.
export const EASIER_OTHER = '#8250df'

// The ordinary shortest way: grey dashes under our route.
export const ORDINARY = { color: '#57606a', weight: 4, dash: '8 8' }

// Near a busy road: a wide purple glow under the route.
export const BUSY_ROAD = { color: '#8250df', very_close: 22, close: 16 }

// Crossings, kerbs and barriers: a small square with a symbol, so not by colour alone.
export const POINT_LEVEL: Record<MapPoint['level'], { color: string; symbol: string; words: string }> = {
  ok: { color: '#1a7f37', symbol: '✓', words: 'fine' },
  care: { color: '#bf8700', symbol: '!', words: 'take care' },
  unknown: { color: '#8c959f', symbol: '?', words: 'nothing mapped' },
}

// The crossing icon, drawn the same on the map, in the key and in "Along the route": zebra stripes in a
// ring coloured by its level, never looking like a warning.
export const crossingHTML = (level: MapPoint['level']) =>
  `<span class="crossing-pin" style="border-color:${POINT_LEVEL[level].color}">` +
  '<svg viewBox="0 0 14 14" aria-hidden="true"><path d="M3 2v10M6 2v10M9 2v10M12 2v10" stroke="#1f2328" stroke-width="1.8"/></svg>' +
  (level === 'unknown' ? '<i>?</i>' : '') +
  '</span>'
