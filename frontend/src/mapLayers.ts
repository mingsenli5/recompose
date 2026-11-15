import type { Profile } from './services/plan/types'

// What the plan map can show on top of the route. Each profile starts with the layers that matter to it;
// anyone can switch the others on.
export type Layer = 'warnings' | 'ordinary' | 'points' | 'benches' | 'toilets' | 'busy'
export type MapView = 'sure' | 'steep'

export const LAYER_WORDS: Record<Layer, string> = {
  warnings: "Parts you can't use",
  ordinary: 'Ordinary shortest way',
  points: 'Crossings and kerbs',
  benches: 'Benches',
  toilets: 'Toilets',
  busy: 'Near busy roads',
}
export const LAYER_ORDER: Layer[] = ['warnings', 'ordinary', 'points', 'benches', 'toilets', 'busy']

export const PROFILE_MAP: Record<Profile, { view: MapView; layers: Layer[] }> = {
  wheelchair: { view: 'steep', layers: ['warnings', 'ordinary', 'points', 'toilets'] },
  walking_limited_energy: { view: 'steep', layers: ['warnings', 'ordinary', 'benches', 'toilets'] },
  blind_low_vision: { view: 'sure', layers: ['warnings', 'ordinary', 'points'] },
  sensory: { view: 'sure', layers: ['warnings', 'ordinary', 'busy'] },
}

// Zoomed in this far or more, the map shows labels, crossings, benches and toilets; further out, only the
// route, numbered stops and numbered warnings, so nothing overlaps.
export const DETAIL_ZOOM = 16

// Benches and toilets near the route: how far from it to look.
export const BENCHES_WITHIN_M = 50
export const TOILETS_WITHIN_M = 200
