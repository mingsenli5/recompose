// One venue's details, as GET /api/venues/{id} sends them. Must match Venue in backend/src/backend/schemas.py
// (only the parts the page uses are listed here).
import type { Profile } from '../plan/types'

export type ChecklistItem =
  | 'step_free_entrance' | 'wide_doorway' | 'easy_door' | 'ramp_or_lift' | 'level_floor' | 'handrails'
  | 'accessible_toilet' | 'seating' | 'seats_with_armrests' | 'lowered_counter'
  | 'good_lighting' | 'good_contrast' | 'clear_signs' | 'tactile_or_braille_signs' | 'tactile_paving'
  | 'quiet'

// yes = clearly fine; no = clearly a problem; cant_tell = shown, but a photo can't prove it; not_shown = no photo shows it
export type Answer = 'yes' | 'no' | 'cant_tell' | 'not_shown'

// ai = Gemini filled it; ai_review = a second AI (Claude Code) changed it while checking; team = a person did
export type FilledBy = 'ai' | 'ai_review' | 'team'

export type ChecklistAnswer = {
  answer: Answer
  reason: string
  photos: string[]
  by: FilledBy
}

export type Problem = {
  photo: string
  label: string
  affects: Profile[]
  box: [number, number, number, number] // [top, left, bottom, right], each 0-1000 of the photo's height or width
  by: FilledBy
}

export type Checklist = {
  answers: Record<ChecklistItem, ChecklistAnswer>
  problems: Problem[]
  model: string
  checked_by: string | null // null = not checked yet
}

export type VenuePhoto = {
  file: string
  author: string
  licence: string
  licence_url: string | null
  date: string // "2014", "2014-05" or "2014-05-21"
  source_url: string | null // null for the team's own photos
}

export type Venue = {
  id: string
  name: string
  type: 'cafe' | 'food' | 'attraction' | 'library' | 'shop' | 'station'
  lat: number
  lon: number
  osm: string // "added on the Places page" for a venue the team added there (feature 18)
  photos: VenuePhoto[]
  checklist: Checklist | null // null = not filled yet
  no_photo_reason: string | null // why there's no photo (the venue stays not known)
}

// Feature 18: the Places page.
export const ADDED_ON_PAGE = 'added on the Places page' // must match place_changes.py
export type NewVenue = { name: string; type: Venue['type']; lat: number; lon: number }
// backup: Gemini failed on the TLC demo photos, so its earlier result for them loaded by itself (and says so)
export type PhotoCheck = { venue: Venue; gemini: 'done' | 'failed' | 'backup' | 'no_photos'; message: string }
