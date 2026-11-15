// The shape of a plan request and a plan. Must match backend/src/backend/schemas.py.

export type Profile = 'wheelchair' | 'walking_limited_energy' | 'blind_low_vision' | 'sensory'

export type PlanRequest = {
  profile: Profile
  text: string
  start: [number, number] // [lat, lon]: the user's location or a tap on the map
  demo?: boolean // feature 11: use the answers saved for the demo (no Gemini, works with the network off)
}

export type Stop = {
  venue_id: string // which venue, so the page can open its details
  name: string
  kind: string
  lat: number
  lon: number
  arrive: string | null // "HH:MM", an estimate worked out in code (timing.py); null = not worked out
  leave?: string | null // "HH:MM", after the stay
  stay_minutes?: number | null
  walk_minutes?: number | null // the walk from the last place (or the start), rests not included
  rest_minutes?: number // rests on that walk (walking aid / limited energy)
}

// Feature 22: something wrong with the day's times, found by code, with a fix where there is one.
export type TimeProblem = {
  kind: 'deadline' | 'closed' | 'hours_unknown'
  venue_id: string
  message: string
  fix: string | null
}

export type DayTiming = {
  start: string // "HH:MM"
  day: string // e.g. "Monday"
  start_asked: boolean // true: the time the user asked for; false: now
  problems: TimeProblem[]
  arrive_by?: Record<string, string> // venue id -> "HH:MM", sent back when re-routing
  end_arrive?: string | null // "HH:MM" at the plain end point, if the trip has one
  end_walk_minutes?: number | null
  end_rest_minutes?: number
  walk_m_per_min?: number // the profile's walking speed on the flat, for the demo walk's clock
}

// Straight there from the first map (Gemini isn't asked): to a place, or to a plain end point.
export type DirectRequest = {
  profile: Profile
  start: [number, number]
  venue_id?: string
  end?: [number, number]
}

// Feature 13: the same day, re-routed round parts the user has blocked (Gemini isn't asked again).
export type RerouteRequest = {
  profile: Profile
  text: string
  start: [number, number]
  venue_ids: string[]
  end: [number, number] | null // a plain end point after the venues, if the trip has one
  blocked: string[] // edge ids from the plan's route pieces
  start_time: string
  start_asked: boolean
  stays: Record<string, number>
  arrive_by: Record<string, string>
}

export type RerouteAnswer = {
  plan: Plan
  detour_m: number // how much longer than with nothing blocked
  detour_minutes: number
  blocked: string[] // street names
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
  edge?: string // which bit of path it is ("u|v"), so the user can block it (feature 13)
  length_m?: number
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
  timing?: DayTiming | null // feature 22; null = times not worked out
  end_point?: [number, number] | null // a plain end point after the stops ("Go" on the first map)
  verdict?: Verdict | null // can you manage this day on your own? (decided by the back end, expect.py)
  expect?: Fact[] // what to expect on the way, in plain facts (expect.py)
}

// Can you manage this day on your own? Decided only by the back end.
export type Verdict = {
  level: 'alone' | 'with_help'
  headline: string // "Manageable on your own" / "Manageable with help"
  why: string[]
}

// One line of "What to expect", e.g. { label: "Steepest part", value: "Station Approach, 11.1%" }.
export type Fact = { label: string; value: string }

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
  message_by: 'gemini' | 'gemini_saved' | 'code' // who wrote it: Gemini now, Gemini earlier (saved for the demo), or our code
  plan: Plan | null
  alternatives: Plan[] // better plans, each scored higher by code
  dont_know: DontKnow | null
  offered: string[] // with dont_know: checked venues offered instead, or asked about
  notes: string[] // added by code, e.g. a phone number from our data
  trace: string[] // what Gemini did
}

// Easier options (POST /api/plan/easier): for each stop, an easier place of the same kind, or an honest "none".
export type EasierSwap = {
  venue_id: string
  name: string
  metres: number
  further: boolean
  gains: string[]
  note: string | null // e.g. why the whole day's score doesn't change
  plan: Plan
}
export type EasierStop = {
  venue_id: string
  name: string
  kind: 'swap' | 'none' | 'fine' | 'kept'
  message: string
  why_hard: string[]
  why: string | null
  closest: string | null
  swap: EasierSwap | null
}
export type EasierAnswer = { stops: EasierStop[] }
