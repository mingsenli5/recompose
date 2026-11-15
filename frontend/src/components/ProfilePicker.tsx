import { PROFILES } from '../profiles'
import type { Profile } from '../services/plan/types'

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
      {PROFILES.map((p) => (
        <label key={p.id} className="profile-option">
          <input
            type="radio"
            name="profile"
            value={p.id}
            checked={value === p.id}
            onChange={() => onChange(p.id)}
          />
          {p.label}
        </label>
      ))}
    </fieldset>
  )
}
