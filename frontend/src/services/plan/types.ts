// The shape of a plan request and a plan. Must match backend/src/backend/schemas.py.

export type Profile = 'wheelchair' | 'walking_limited_energy' | 'blind_low_vision' | 'sensory'

export type PlanRequest = {
  profile: Profile
  text: string
  start: [number, number] // [lat, lon]: the user's location or a tap on the map
}

export type Stop = {
  venue_id: string // which venue, so the page can open its details
  name: string
  kind: string
  lat: number
  lon: number
  arrive: string | null // "HH:MM"; null = not worked out yet (day timing is feature 22)
}

// The score in words, decided only by the back end (scoring.py); the page never has cut-offs of its own.
export type Band = 'good' | 'some' | 'poor'

export type ScorePart = {
  kind: 'leg' | 'venue' | 'day'
  name: string
  percent: number | null // null = not known (no data)
  sure_percent: number
  reasons: string[]
  band: Band | null
  venue_id: string | null // the venue, for a venue part; null for a leg or the whole day
}

export type Score = {
  percent: number | null // null = not known (e.g. one stop we have no photo of)
  sure_percent: number
  reasons: string[]
  band: Band | null
  parts: ScorePart[] // the breakdown, in the order of the day
}

// How sure we are about a piece of the route: ✅ / 🟡 / ⚪, decided only in router/grading.py.
export type Grade = 'confirmed' | 'likely' | 'unknown'

// For the map, all decided only in the back end (router/map_details.py).
export type Steepness = 'level' | 'gentle' | 'steep' | 'very_steep' | 'steps'
export type SurfaceKind = 'paved' | 'cobbles' | 'soft' | 'not_mapped'

// A crossing, kerb or barrier on the route, in words.
export type MapPoint = {
  kind: 'crossing' | 'kerb' | 'barrier'
  lat: number
  lon: number
  label: string
  level: 'ok' | 'care' | 'unknown'
}

// A place on the route this profile can't use (one per street).
export type MapWarning = {
  lat: number
  lon: number
  label: string // e.g. "Saddler Street: slope over 1 in 12 (10%)"
  slope_percent: number
}

// The ordinary shortest way between the same points, rules ignored (what a normal map app would take).
export type OrdinaryRoute = {
  line: [number, number][]
  length_m: number
  flights_of_steps: number
}

// One piece of a plan's route, for colouring the map by grade.
export type MapPiece = {
  leg: number // which leg of the day (1 = from the start to the first stop), as in the score's "Leg 1"
  line: [number, number][] // [lat, lon] points, in walking order
  name: string
  grade: Grade
  notes: string[] // why it isn't confirmed (empty if it is)
  cannot_use: string[] // what this profile can't use here (only on the least-steep fallback route)
  slope_percent: number // + is uphill in the walking direction
  steepness: Steepness
  slope_sure: boolean
  surface_kind: SurfaceKind
  busy_road: 'very_close' | 'close' | null
  details: string[] // plain words for the tap box, e.g. "Cobbles", "Nearest bench 40 m away"
}

export type Plan = {
  profile: Profile
  request_text: string
  start: [number, number] // [lat, lon] where the day starts
  stops: Stop[]
  route: [number, number][] // [lat, lon] points of the route line, in order
  route_pieces: MapPiece[] // the same route, piece by piece
  points: MapPoint[] // crossings, kerbs and barriers on the route
  warnings: MapWarning[] // one per street this profile can't use
  ordinary_route: OrdinaryRoute
  length_m: number // this route's whole length
  flights_of_steps: number
  score: Score
}

// The fixed shape of "I don't know": what we can't do, why, and the closest thing we can offer.
export type DontKnow = {
  case: 'not_on_our_list' | 'outside_area' | 'live_information' | 'legal_or_medical'
  cant: string
  why: string
  closest: string
}

// What POST /api/plan answers.
export type PlanAnswer = {
  kind: 'plan' | 'dont_know' | 'question' | 'failed'
  message: string
  message_by: 'gemini' | 'code' // who wrote the message: Gemini (AI) or our code
  plan: Plan | null
  alternatives: Plan[] // better plans, each scored higher by code
  dont_know: DontKnow | null
  offered: string[] // with dont_know: checked venues offered instead, or asked about
  notes: string[] // added by code, e.g. a phone number from our data
  trace: string[] // what Gemini did
}
