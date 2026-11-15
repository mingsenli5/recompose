import { useMutation } from '@tanstack/react-query'
import { useCallback, useState } from 'react'
import './App.css'
import { AnswerMessage, BetterPlans, DontKnowCard, GeminiTrace, Notes } from './components/AnswerExtras'
import { BlockBar } from './components/BlockBar'
import { ClickNotice, type Notice } from './components/ClickNotice'
import { Composing } from './components/Composing'
import { EasierOptions } from './components/EasierOptions'
import { Hero } from './components/Hero'
import { PlanTabs, type PlanTab } from './components/PlanTabs'
import { MapHelp } from './components/MapHelp'
import { PlacesPage } from './components/PlacesPage'
import { PlanMap } from './components/PlanMap'
import { ProfilePicker } from './components/ProfilePicker'
import { ScoreBreakdown } from './components/ScoreBreakdown'
import { RequestBox } from './components/RequestBox'
import { ScoreCard } from './components/ScoreCard'
import { StartPicker } from './components/StartPicker'
import { Step } from './components/Step'
import { Timeline } from './components/Timeline'
import { VenueDetails } from './components/VenueDetails'
import { loadProfile, profileLabel, saveProfile } from './profiles'
import { planAPI } from './services/plan/api'
import type { Plan, PlanAnswer, Profile } from './services/plan/types'
import { useBlocks } from './useBlocks'

function App() {
  const [profile, setProfile] = useState<Profile | null>(loadProfile)
  // Where the day starts: kept only while the page is open, never saved (see StartPicker).
  const [start, setStart] = useState<[number, number] | null>(null)
  // A plain end point chosen on the first map, for "Go" (kept only while the page is open).
  const [end, setEnd] = useState<[number, number] | null>(null)
  const [goProblem, setGoProblem] = useState<string | null>(null)
  // Feature 11: demo mode, kept only while the page is open. Requests saved for the demo replay Gemini's
  // saved answer (no Gemini, so it works with the network off).
  const [demo, setDemo] = useState(false)
  // The last answer that came back. Kept on screen if a later request fails.
  const [answer, setAnswer] = useState<PlanAnswer | null>(null)
  // The plan on the map: the answer's plan, or a better plan the user chose to see.
  const [shown, setShownPlan] = useState<Plan | null>(null)
  // A leg chosen in the score breakdown, shown on its own on the map (null = the whole day).
  const [shownLeg, setShownLeg] = useState<number | null>(null)
  // The place whose details are open (a venue id), or null.
  const [openVenue, setOpenVenue] = useState<string | null>(null)
  // Which tab is shown by the plan map: the route, or easier options.
  const [tab, setTab] = useState<PlanTab>('route')
  // A different plan on screen starts with the whole route and no place open.
  function setShown(plan: Plan | null) {
    setShownPlan(plan)
    setShownLeg(null)
    setOpenVenue(null)
    setTab('route')
  }
  // Feature 13: parts the user has blocked, and the plan re-routed round them (null = nothing blocked).
  const blocking = useBlocks(shown)
  const plan = blocking.plan ?? shown
  // "Go" / "Go here" on the first map: straight there, planned by code (no Gemini). Shown like any plan.
  // The message at the bottom of the screen that acknowledges Go, Go here and Plan my day (see ClickNotice).
  const [notice, setNotice] = useState<Notice | null>(null)
  const closeNotice = useCallback(() => setNotice(null), [])
  const failed = () => setNotice({ kind: 'failed', words: "That didn't work: see the message on the page" })
  const directMutation = useMutation({
    mutationFn: planAPI.direct,
    onError: failed,
    onSuccess: (a: PlanAnswer) => {
      setNotice({ kind: 'ready', words: 'Your route is ready' })
      setAnswer(a)
      setShown(a.plan)
      document.querySelector('.results')?.scrollIntoView({ behavior: 'smooth', block: 'start' })
    },
  })
  const planMutation = useMutation({
    mutationFn: planAPI.getPlan,
    onError: failed,
    onSuccess: (a: PlanAnswer) => {
      setNotice({ kind: 'ready', words: 'Your result is ready, under step 3' })
      setAnswer(a)
      setShown(a.plan)
    },
  })

  return (
    <>
    <Hero />
    <main className="page">
      <Step n={1} title="Who is this plan for?" done={profile && profileLabel(profile)}>
        <ProfilePicker
          value={profile}
          onChange={(p) => {
            setProfile(p)
            saveProfile(p)
          }}
        />
      </Step>
      <Step n={2} title="Where are you starting from?" wide done={start && (end ? 'Start and end chosen' : 'Start chosen')}>
        <StartPicker
          value={start}
          onChange={setStart}
          end={end}
          onEnd={setEnd}
          going={directMutation.isPending}
          onGo={(to) => {
            setGoProblem(null)
            if (!profile) return setGoProblem('Pick who the plan is for first (step 1).')
            if (!start) return setGoProblem('Choose where you start first: tap the map with Start selected.')
            setNotice({ kind: 'working', words: 'Finding the way…' })
            directMutation.mutate({ profile, start, ...('end' in to ? { end: to.end } : { venue_id: to.venueId }) })
          }}
        >
          {goProblem && (
            <p className="error" role="alert">
              {goProblem}
            </p>
          )}
          {directMutation.isError && (
            <p className="error" role="alert">
              {directMutation.error.message}
            </p>
          )}
        </StartPicker>
      </Step>
      <Step n={3} title="What would you like to do in Durham?">
        <RequestBox
          hint={profile === null ? 'Pick who the plan is for first.' : start === null ? 'Choose where you start first.' : null}
          isPending={planMutation.isPending}
          onSubmit={(text) => {
            if (!profile || !start) return
            setNotice({ kind: 'working', words: 'Composing your day…' })
            planMutation.mutate({ profile, text, start, demo })
          }}
        >
          <label className="demo-switch">
            <input type="checkbox" checked={demo} onChange={(e) => setDemo(e.target.checked)} />
            <span>
              <strong>Demo mode:</strong> use Gemini's answers saved earlier for the demo requests, so it works without
              internet. Each saved answer says so.
            </span>
          </label>
        </RequestBox>
        {planMutation.isError && (
          <p className="error" role="alert">
            {planMutation.error.message}
          </p>
        )}
      </Step>
      {planMutation.isPending && (
        <Composing words="Composing your day: Gemini (AI) picks the places, then our code works out the route, the times and the score. This takes 5 to 15 seconds." />
      )}
      {directMutation.isPending && <Composing words="Finding the way…" />}
      {answer && (
        <div className="results" aria-live="polite">
          <p className="results-title">Your result</p>
          <AnswerMessage answer={answer} />
          {answer.dont_know && <DontKnowCard dontKnow={answer.dont_know} offered={answer.offered} />}
          <Notes notes={answer.notes} />
          {shown && plan && (
            <>
              <p className="planned-for">
                Planned for: {profileLabel(plan.profile)}
                {shown !== answer.plan && ' (not your first plan: Back to the first plan is below)'}
                {blocking.blocks.length > 0 && ', re-routed round what you blocked'}
              </p>
              {/* The verdict and the day side by side on a big screen (one under the other on a phone). */}
              <div className="result-summary">
                <ScoreCard score={plan.score} verdict={plan.verdict} expect={plan.expect} />
                <Timeline stops={plan.stops} timing={plan.timing} onOpenVenue={setOpenVenue} />
              </div>
              {/* A new profile starts the map with that profile's own view and layers. */}
              <PlanTabs tab={tab} onTab={setTab} hard={plan.score.band !== 'good'} />
              {tab === 'easier' ? (
                <EasierOptions plan={plan} blocked={blocking.blocks.flatMap((b) => b.edges)} onOpenVenue={setOpenVenue} />
              ) : (
                <>
                <MapHelp />
                <BlockBar
                  blocks={blocking.blocks}
                  detour={blocking.detour}
                  problem={blocking.problem}
                  pending={blocking.pending}
                  onUnblock={blocking.unblock}
                  onClear={blocking.clear}
                />
                <PlanMap key={plan.profile} plan={plan} shownLeg={shownLeg} onOpenVenue={setOpenVenue} onBlock={blocking.block}
                  onBackToOriginal={blocking.blocks.length > 0 ? blocking.clear : undefined} />
                </>
              )}
              <ScoreBreakdown
                parts={plan.score.parts}
                shownLeg={shownLeg}
                onShowLeg={(leg) => {
                  setShownLeg(leg)
                  document.getElementById('plan-map')?.scrollIntoView({ behavior: 'smooth', block: 'center' })
                }}
                onOpenVenue={setOpenVenue}
              />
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
      <PlacesPage />
    </main>
    <ClickNotice notice={notice} onClose={closeNotice} />
    </>
  )
}

export default App
