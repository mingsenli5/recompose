import type { Profile } from './services/plan/types'

// Profiles 1-4 from BRIEF.md. Profiles 5-6 come in feature 17.
export const PROFILES: { id: Profile; label: string }[] = [
  { id: 'powerchair', label: 'Powerchair / scooter user' },
  { id: 'manual_wheelchair', label: 'Manual wheelchair user' },
  { id: 'walking_aid', label: 'Walking aid user' },
  { id: 'limited_energy', label: 'Limited energy / chronic pain' },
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
