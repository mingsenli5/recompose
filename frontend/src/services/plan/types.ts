// The shape of a plan request and a plan. Must match backend/src/backend/schemas.py.

export type Profile = 'wheelchair' | 'walking_limited_energy' | 'blind_low_vision' | 'sensory'

export type PlanRequest = {
  profile: Profile
  text: string
}

export type Stop = {
  name: string
  kind: string
  lat: number
  lon: number
  arrive: string // "HH:MM"
}

export type Score = {
  percent: number
  sure_percent: number
  reasons: string[]
}

export type Plan = {
  profile: Profile
  request_text: string
  stops: Stop[]
  route: [number, number][] // [lat, lon] points of the route line, in order
  score: Score
}
