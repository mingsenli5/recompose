import { useMutation } from '@tanstack/react-query'
import { useState } from 'react'
import './App.css'
import { AnswerMessage, BetterPlans, DontKnowCard, GeminiTrace, Notes } from './components/AnswerExtras'
import { PlanMap } from './components/PlanMap'
import { ProfilePicker } from './components/ProfilePicker'
import { ScoreBreakdown } from './components/ScoreBreakdown'
import { RequestBox } from './components/RequestBox'
import { ScoreCard } from './components/ScoreCard'
import { StartPicker } from './components/StartPicker'
import { Timeline } from './components/Timeline'
import { VenueDetails } from './components/VenueDetails'
import { loadProfile, profileLabel, saveProfile } from './profiles'
import { planAPI } from './services/plan/api'
import type { Plan, PlanAnswer, Profile } from './services/plan/types'

function App() {
  const [profile, setProfile] = useState<Profile | null>(loadProfile)
  // Where the day starts: kept only while the page is open, never saved (see StartPicker).
  const [start, setStart] = useState<[number, number] | null>(null)
  // The last answer that came back. Kept on screen if a later request fails.
  const [answer, setAnswer] = useState<PlanAnswer | null>(null)
  // The plan on the map: the answer's plan, or a better plan the user chose to see.
  const [shown, setShownPlan] = useState<Plan | null>(null)
  // A leg chosen in the score breakdown, shown on its own on the map (null = the whole day).
  const [shownLeg, setShownLeg] = useState<number | null>(null)
  // The place whose details are open (a venue id), or null.
  const [openVenue, setOpenVenue] = useState<string | null>(null)
  // A different plan on screen starts with the whole route and no place open.
  function setShown(plan: Plan | null) {
    setShownPlan(plan)
    setShownLeg(null)
    setOpenVenue(null)
  }
  const planMutation = useMutation({
    mutationFn: planAPI.getPlan,
    onSuccess: (a: PlanAnswer) => {
      setAnswer(a)
      setShown(a.plan)
    },
  })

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
      <StartPicker value={start} onChange={setStart} />
      <RequestBox
        hint={profile === null ? 'Pick who the plan is for first.' : start === null ? 'Choose where you start first.' : null}
        isPending={planMutation.isPending}
        onSubmit={(text) => {
          if (profile && start) planMutation.mutate({ profile, text, start })
        }}
      />
      {planMutation.isError && (
        <p className="error" role="alert">
          {planMutation.error.message}
        </p>
      )}
      {answer && (
        <div className="results" aria-live="polite">
          <AnswerMessage answer={answer} />
          {answer.dont_know && <DontKnowCard dontKnow={answer.dont_know} offered={answer.offered} />}
          <Notes notes={answer.notes} />
          {shown && (
            <>
              <p className="planned-for">
                Planned for: {profileLabel(shown.profile)}
                {shown !== answer.plan && ' (a better plan)'}
              </p>
              <ScoreCard score={shown.score} verdict={shown.verdict} expect={shown.expect} />
              <ScoreBreakdown
                parts={shown.score.parts}
                shownLeg={shownLeg}
                onShowLeg={(leg) => {
                  setShownLeg(leg)
                  document.getElementById('plan-map')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
                }}
                onOpenVenue={setOpenVenue}
              />
              {/* A new profile starts the map with that profile's own view and layers. */}
              <PlanMap key={shown.profile} plan={shown} shownLeg={shownLeg} onOpenVenue={setOpenVenue} />
              <Timeline stops={shown.stops} timing={shown.timing} onOpenVenue={setOpenVenue} />
              {openVenue && <VenueDetails venueId={openVenue} onClose={() => setOpenVenue(null)} />}
            </>
          )}
          <BetterPlans plans={answer.alternatives.filter((p) => p !== shown)} onShow={setShown} />
          {shown !== answer.plan && answer.plan && (
            <button type="button" onClick={() => setShown(answer.plan)}>
              Back to the first plan
            </button>
          )}
          <GeminiTrace trace={answer.trace} />
        </div>
      )}
    </main>
  )
}

export default App
