import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import './App.css'
import { PlanMap } from './components/PlanMap'
import { ProfilePicker } from './components/ProfilePicker'
import { RequestBox } from './components/RequestBox'
import { ScoreCard } from './components/ScoreCard'
import { Timeline } from './components/Timeline'
import { loadProfile, profileLabel, saveProfile } from './profiles'
import { planAPI } from './services/plan/api'
import type { Plan, Profile } from './services/plan/types'

function App() {
  const [profile, setProfile] = useState<Profile | null>(loadProfile)
  // The last plan that worked. Kept on screen if a later request fails.
  const [plan, setPlan] = useState<Plan | null>(null)
  const planMutation = useMutation({ mutationFn: planAPI.getPlan, onSuccess: setPlan })

  return (
    <main>
      <h1>Recompose</h1>
      <ProfilePicker
        value={profile}
        onChange={(p) => {
          setProfile(p)
          saveProfile(p)
        }}
      />
      <RequestBox
        disabled={profile === null}
        isPending={planMutation.isPending}
        onSubmit={(text) => {
          if (profile) planMutation.mutate({ profile, text })
        }}
      />
      {planMutation.isError && (
        <p className="error" role="alert">
          {planMutation.error.message}
        </p>
      )}
      {plan && (
        <div className="results" aria-live="polite">
          <p className="planned-for">Planned for: {profileLabel(plan.profile)}</p>
          <ScoreCard score={plan.score} />
          <PlanMap plan={plan} />
          <Timeline stops={plan.stops} />
        </div>
      )}
    </main>
  )
}

export default App
