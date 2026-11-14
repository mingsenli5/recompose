import type { Profile } from './services/plan/types'

// The 4 access profiles from BRIEF.md.
export const PROFILES: { id: Profile; label: string }[] = [
  { id: 'wheelchair', label: 'Wheelchair user' },
  { id: 'walking_limited_energy', label: 'Walking aid / limited energy' },
  { id: 'blind_low_vision', label: 'Blind / low vision' },
  { id: 'sensory', label: 'Sensory / noise sensitive' },
]

// The chosen profile is health information, so it's saved only in this browser, never sent
// anywhere except with a plan request. Storage can be blocked (e.g. private browsing), so
// failures are ignored and the user just picks again.
const STORAGE_KEY = 'recompose.profile'

export function loadProfile(): Profile | null {
  try {
    const saved = localStorage.getItem(STORAGE_KEY)
    return PROFILES.find((p) => p.id === saved)?.id ?? null
  } catch {
    return null
  }
}

export function saveProfile(profile: Profile): void {
  try {
    localStorage.setItem(STORAGE_KEY, profile)
  } catch {
    // Not saved; the choice still works until the page is closed.
  }
}

export function profileLabel(profile: Profile): string {
  return PROFILES.find((p) => p.id === profile)?.label ?? profile
}
