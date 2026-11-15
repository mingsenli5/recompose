import { lazy, Suspense, type ReactNode } from 'react'
import { PROFILES } from '../profiles'
import type { Profile } from '../services/plan/types'

// The 3D figurines (and three.js, which draws them) load after the page, so the page itself opens fast.
const ProfileAvatar = lazy(() => import('./ProfileAvatar'))

// Each profile's flat icon (shown until its 3D figurine loads, or if the device can't do 3D) and one line on
// what the route does for it (the rules are in the back end's router/profiles.py; these words only describe them).
const LOOK: Record<Profile, { icon: ReactNode; does: string }> = {
  wheelchair: {
    does: 'No steps, and the gentlest slopes',
    icon: (
      <>
        <circle cx="16" cy="4" r="1" />
        <path d="m18 19 1-7-6 1M5 8l3-3 5.5 3-2.36 3.5M4.24 14.5a5 5 0 0 0 6.88 6M13.76 17.5a5 5 0 0 0-6.88-6" />
      </>
    ),
  },
  walking_limited_energy: {
    does: 'Benches and rests along the way',
    icon: (
      <>
        <circle cx="10" cy="4" r="1.6" />
        <path d="M10 8v6l-3 7M10 14l3 7M10 9.5l4 3M17.5 11v10" />
      </>
    ),
  },
  blind_low_vision: {
    does: 'Crossings with sound and tactile paving',
    icon: (
      <path d="M9.88 9.88a3 3 0 1 0 4.24 4.24M10.73 5.08A10.43 10.43 0 0 1 12 5c7 0 10 7 10 7a13.16 13.16 0 0 1-1.67 2.68M6.61 6.61A13.526 13.526 0 0 0 2 12s3 7 10 7a9.74 9.74 0 0 0 5.39-1.61M2 2l20 20" />
    ),
  },
  sensory: {
    does: 'Keeps away from busy roads',
    icon: <path d="M6 8.5a6.5 6.5 0 1 1 13 0c0 6-6 6-6 10a3.5 3.5 0 1 1-7 0M15 8.5a2.5 2.5 0 0 0-5 0v1a2 2 0 1 1 0 4" />,
  },
}

// Real radio buttons (styled as big tiles), so screen readers and keyboards work as expected.
export function ProfilePicker({
  value,
  onChange,
}: {
  value: Profile | null
  onChange: (profile: Profile) => void
}) {
  return (
    <fieldset className="profile-picker">
      <legend className="visually-hidden">Who is this plan for?</legend>
      {PROFILES.map((p) => {
        const icon = (
          <svg className="profile-icon" viewBox="0 0 24 24" aria-hidden="true">
            {LOOK[p.id].icon}
          </svg>
        )
        return (
        <label key={p.id} className="profile-option">
          <input
            type="radio"
            name="profile"
            value={p.id}
            checked={value === p.id}
            onChange={() => onChange(p.id)}
          />
          <span className="profile-figure">
            <Suspense fallback={icon}>
              <ProfileAvatar profile={p.id} fallback={icon} />
            </Suspense>
          </span>
          <span className="profile-words">
            <span className="profile-name">{p.label}</span>
            <span className="profile-does">{LOOK[p.id].does}</span>
          </span>
        </label>
        )
      })}
    </fieldset>
  )
}
