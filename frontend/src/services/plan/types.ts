// The shape of a plan request and a plan. Must match backend/src/backend/schemas.py.

export type Profile = 'wheelchair' | 'walking_limited_energy' | 'blind_low_vision' | 'sensory'

export type PlanRequest = {
  profile: Profile
  text: string
  start: [number, number] // [lat, lon]: the user's location or a tap on the map
}

export type Stop = {
  name: string
  kind: string
  lat: number
  lon: number
  arrive: string // "HH:MM"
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
}

export type Score = {
  percent: number | null // null = not known (e.g. one stop we have no photo of)
  sure_percent: number
  reasons: string[]
  band: Band | null
  parts: ScorePart[] // the breakdown, in the order of the day
}

export type Plan = {
  profile: Profile
  request_text: string
  start: [number, number] // [lat, lon] where the day starts
  stops: Stop[]
  route: [number, number][] // [lat, lon] points of the route line, in order
  score: Score
}
