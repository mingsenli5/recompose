# Project Brief: Recompose

> Claude: read this at the start of every session. It's the plan. After each feature works and is committed, update the feature's status and the Status section at the bottom. Ask before changing anything else.

## The idea
The user (a disabled person) picks their **access profile** once: Wheelchair user, Walking aid / limited energy, Blind / low vision, or Sensory / noise sensitive. A profile fills in detailed settings (slope limit, steps, cobbles, how far between rests, accessible toilet needed, crossings with sound signals and tactile paving, distance from busy roads), which the user can adjust or combine; the profile stays on their phone. Then they say what they want to do in Durham in plain words, e.g. "Coffee near the cathedral, then the library, station by 4".

Gemini (with tool calling) composes a day plan from **venues the team has added by hand** (20–30 well-known Durham places, at least 3 of each type) and **Recompose's own step-free, low-gradient router** (OSMnx path network for Durham centre, elevation data with a bridge fix, steps/surface/kerb tags, per-profile cost rules), plus accessible toilets and benches from OpenStreetMap. Code then gives the plan an **accessibility score** for this person's profile, with the reasons and how sure it is. **If the score is low, the app suggests better plans**: more accessible venues of the same type, a better route, or a different order.

Each venue is judged from photos: **the team's own** where we have them (the TLC: 13 photos, with location and time removed), otherwise **openly licensed photos** from Wikimedia Commons (which includes many Geograph photos), shown with their credit and date. Gemini fills in a fixed accessibility checklist for each venue and **highlights exactly what's wrong in the photo** (e.g. a box round the step at the entrance); the team checks every result. The map shows the route graded ✅ confirmed / 🟡 likely / ⚪ unknown, a side-by-side with the ordinary shortest route, the detour cost of a barrier, and an evidence pack for the council.

**Problem, and who has it:** for many disabled people a simple day out takes hours of research or phone calls (is there a step, is the street too steep, where's an accessible toilet?), or trial and error. Ordinary map apps send you the shortest way, steps and all, and nothing tells you that your plan won't work or what would work better. Durham's steep, cobbled centre makes it a sharp local example.

## Challenge and judging
- **Main challenge:** Accenture: redesign a frustrating process people accept as "just the way things work" using modern AI and LLMs.
- **Its criteria:** Problem & user pain · Innovation & reimagination · Effective use of AI & LLMs · Impact & value · Prototype & technical execution · Responsible AI & feasibility.
- **Also entering:** overall prizes (theme: Composition); Marshall Wace (New Worlds); MLH Best Use of Gemini API, MongoDB Atlas, ElevenLabs, Vultr, Entire; DEV Writing Challenge after the event.
- **How we meet each judging criterion:**
  - Creativity / Innovation: the AI composes your day, scores it for your profile, and recomposes it when it doesn't work; the same request gives a different plan for each profile; photos show exactly what's wrong; barriers turned into detour costs as evidence.
  - Technical execution: our own slope-aware router (OSMnx + elevation + bridge fix + per-profile rules), Gemini tool calling with every answer checked against tool results, scoring in code with tests, MongoDB location search, photo checklists and highlights.
  - Research / Learning: bridges and elevation resolution, missing map tags, photo licences (why Google Street View can't be used), Equality Act 2010 and Approved Document M gradient limits, comparison with Wheelmap / Google Maps / OpenRouteService, feedback from a disabled person at the event.
  - Polish / Completion: profile → plan → score → better plan → venue details, end to end on a phone, with demo mode.

## The demo (2 minutes)
1. Problem in one sentence, with one real figure.
2. A judge picks a profile: Wheelchair user.
3. Type: "Coffee near the cathedral, then the library, station by 4". Gemini composes the plan.
4. The score: "This plan scores 45% for you", with the reasons (a step at the café, a steep street). Then the better plan: "88%": a step-free café of the same kind and a flatter route, side by side with the ordinary shortest route, coloured ✅/🟡/⚪.
5. Tap a venue: its photo with the problem highlighted, the checklist, the photo's credit and date, accessible toilet nearby; Read aloud (if built).
6. Switch the profile to Blind / low vision: the same request takes the shortest route, steps and all, chooses its crossings carefully, and shows what's unknown as ⚪.
7. Open the evidence pack (if built): highlighted barriers, detour costs, UK rules, draft letter.

**The "watch this" moments:** steps 4 and 6.

## How it's built
- **Day 0 starting point:** B (FastAPI + React/Vite front end), plus OSMnx and NetworkX in the back end and Leaflet + OpenStreetMap tiles in the front end.
- **Folders:** `backend/router/` (build_graph.py, route.py), `backend/venues.py` (venues + facilities), `backend/venues_seed.py` (venue photos → checklist + highlights), `backend/scoring.py`, `backend/planner.py` (Gemini tool calling), `backend/evidence.py`, `backend/voice.py`, `backend/data/` (saved paths, elevation, facilities), `frontend/` (profiles, map, timeline, score, venue details, demo walk, evidence pack), `experiments/` (risk tests), `test-data/venues/` (venue list and photos), `deploy/`.
- **Profiles:** presets over detailed settings, saved only in the user's browser (it's health information); no accounts.
- **Scoring:** code, not Gemini, scores a plan: route + each venue's checklist + facilities, weighted for the user's settings. Unknown counts as unknown, not as bad, and is shown as a separate "how sure we are" figure.
- **Services and keys** (names only; the values are in `.env`): `GEMINI_API_KEY`, `MONGODB_URI`, `ELEVENLABS_API_KEY`. Vultr for hosting; Entire for the repo mirror. OpenStreetMap, Overpass, Open Topo Data (elevation) and Wikimedia Commons need no keys (credit OpenStreetMap on the map, and each photo's author and licence under the photo).
- **Faked for the demo** (labelled in the code): saved day out and saved routes in demo mode; slopes from 30 m elevation unless upgraded; ⚪ sections have no data; Sensory: "quiet" means away from busy roads (trunk, primary, secondary), standing in for noise data, shown 🟡; venue checklists are AI-filled then checked by the team (each says which). The TLC's photos are the team's own (location and time removed; any faces blurred); other venues' photos are openly licensed from Wikimedia Commons and may be years old (date shown).

## Features, in build order
| # | Feature | Where | Done when | Owner | Status |
|---|---|---|---|---|---|
| 1 | **Router risk test:** OSMnx paths for Durham centre + 30 m elevation + bridge fix; remove steps; route TLC → station (Must) | `experiments/` | The route uses no path tagged as steps; slopes look sensible, including on bridges | | done |
| 2 | **Planner risk test:** Gemini picks a plan from a fixed list of 10 real Durham venues (with types, e.g. 3 cafés), calling a dummy route tool (Must) | `experiments/` | Over 5 requests it never names a venue not in the list | | done |
| 3 | Walking skeleton: profile picker + text box → hard-coded plan with a score → map with a route line, a timeline and the score (Must) | `backend/`, `frontend/` | Runs end to end on a phone with fake data | | done |
| 4 | Network build script: paths, tags (adding tactile paving and sound signals at crossings), elevation, slopes, bridge fix → saved graph (Must) | `backend/router/build_graph.py`, `backend/data/` | Graph file loads in under a few seconds; slopes stored on every path | | to do |
| 5 | Router: cost rules for the 4 profiles + ✅/🟡/⚪ grading, as `/api/route` (Must) | `backend/router/route.py` | Tests: a wheelchair route never uses steps or paths over its slope limit; a walking aid / limited energy route passes a bench at least every set distance where one exists; a blind / low vision route prefers crossings with sound signals where there's a choice; a sensory route stays further from busy roads than the ordinary route (tests use a small fake network) | | to do |
| 6 | Venues and facilities: 20–30 hand-picked Durham venues (at least 3 per type) in MongoDB with location search; accessible toilets and benches from OpenStreetMap (saved Overpass answers) (Must) | `backend/venues.py`, `test-data/venues/` | "Cafés within 300 m of the cathedral" and "toilets within 200 m of this route" return real results | | to do |
| 7 | Venue photo loader: the team's own TLC photos (`test-data/venues/tlc/`) plus Wikimedia Commons photos for other venues (with author, licence, date) → Gemini fills each venue's checklist (including vision items: contrast, signs, Braille, answering "can't tell" when a photo can't show it; and noise) and draws boxes round problems → team checks → MongoDB (Must) | `backend/venues_seed.py`, `test-data/venues/` | Every venue has at least one credited photo and a checked checklist; at least 10 photos have problems highlighted | | to do |
| 8 | Accessibility score: code scores a plan for a profile (route + venues + facilities), with reasons and a "how sure we are" figure (Must) | `backend/scoring.py` | Tests: a venue with a step lowers the score for a wheelchair user but not for a blind / low vision user; a venue with no data lowers "how sure", not the score | | to do |
| 9 | Gemini planner with tool calling (`find_venues`, `plan_route`, `find_facilities`, `score_plan`), answers checked; when the score is low it proposes up to 2 better plans (Must) | `backend/planner.py` | Rejects anything not returned by a tool; each suggested plan scores higher than the original; a test with a fake Gemini passes without a key | | to do |
| 10 | Map + timeline + score: route coloured by grading, venue pins, venue details with highlighted photo, checklist and photo credit (Must) | `frontend/` | Plan and alternatives from feature 9 show correctly on a phone | | to do |
| 11 | Demo mode: saved day out and a demo walk (Must) | both | Works with the network off | | to do |
| 12 | Side-by-side ordinary route (same network, no rules) (Should) | `backend/router/route.py`, `frontend/` | Both routes on the map with distance and number of steps | | to do |
| 13 | Barrier switch + detour cost (Should) | `backend/router/route.py`, `frontend/` | Switching a barrier on changes the route and shows the extra metres | | to do |
| 14 | Evidence pack + councillor letter (Gemini): highlighted photos, detour costs, UK rules; stored in MongoDB, shareable link (Should) | `backend/evidence.py`, `frontend/evidence` | Opens from a link on another phone; labels AI-written parts | | to do |
| 15 | Read the plan aloud (ElevenLabs) (Should) | `backend/voice.py`, `frontend/` | A play button reads the plan in a natural voice | | to do |
| 16 | Deploy to Vultr with a public link and QR code (Should) | `deploy/` | Opens on a judge's phone over mobile data | | to do |
| 17 | Profiles 5–6: merged into features 4, 5, 7 and 8 (now 4 profiles in all) | — | — | | merged |
| 18 | Team page to add a photo to a venue on the map (Should) | `backend/venues.py`, `frontend/` | A photo added on the page appears on that venue with its checklist | | to do |
| 19 | Mapillary street-level photos for paths; 1 m LIDAR upgrade; AR (Stretch) | various | — | | stretch |

## Risks and fallbacks
| Risk | How we test it early | Fallback |
|---|---|---|
| **Router: missing tags, bad slopes, bridges** | Feature 1 (passed): route TLC → station with steps removed; look at the slope of every path on the route, especially bridges | Use OpenRouteService's wheelchair option for the route itself; keep our grading and scoring on top |
| **30 m elevation too coarse for short steep streets** | Compare the router's slope for 3 streets you know are steep with how they feel on foot | Measure slope over longer stretches; mark slope as 🟡; LIDAR upgrade if time |
| **Gemini invents places or times** | Feature 2: 5 requests against a fixed list of 10 venues | Gemini chooses from a numbered list only; times are calculated in code |
| **Not enough open photos show venue entrances** | Search Wikimedia Commons for 10 candidate venues; count how many have a clear entrance photo | Choose venues that have one; try Mapillary; otherwise the venue's checklist shows ⚪ |
| **Gemini fills checklists badly or puts boxes in the wrong place** | Run 5 venue photos and compare with your own judgement (passed: 13 TLC photos, all 6 boxes in the right place) | Team draws the boxes and sets the checklist by hand; Gemini only writes the descriptions |
| **No open noise data, and crossing tags are patchy** | Feature 4: count crossings with sound-signal and tactile-paving tags in Durham centre | Use distance from busy roads for noise (🟡); show untagged crossings as ⚪ |
| **Overpass or OSMnx downloads fail on the venue Wi-Fi** | Download Durham centre once and save the files (done) | Work from the saved files only |

## Out of scope
- Public photo uploads, accounts, confirmations and moderation (pitch "what's next" only). Only the team adds venues and photos.
- Google Maps, Street View or Google's place photos: Google Maps Platform Terms 3.2.3 forbid storing them, creating content from them (their own example: indexing things from Street View) and showing them with a non-Google map. Photos are the team's own (the TLC) or from Wikimedia Commons (openly licensed).
- Measuring sizes (e.g. step height in cm) from photos; highlights say what's wrong, not by how much.
- Routing outside Durham centre; indoor routing; a native phone app.
- Legal advice or certifying compliance.

## Pivot triggers
- Router test fails badly → OpenRouteService wheelchair routing for the route itself, with our grading and scoring on top. (Feature 1 passed.)
- Gemini invents places in the planner test → numbered-list choice only; times calculated in code.
- Too few venues have a usable entrance photo → pick venues that do; Mapillary; show ⚪ honestly.
- Core path (profile → plan → score → better plan → venue details) not end to end by 21:00 Saturday → cut the evidence pack, read-aloud and Vultr; keep Sensory's route rule to "away from busy roads" only; polish the core.

## Status
- **Last updated:** Sat 14 Nov, night (feature 3 done; switched to 4 access profiles)
- **Working now:** feature 3 (walking skeleton) works end to end: pick one of the 4 profiles (saved only in the browser) → type a request → `POST /api/plan` returns a hard-coded plan (labelled FAKE in `backend/src/backend/fake_plan.py`) → score card (45%, reasons, "how sure"), Leaflet map with the route line and numbered stops, and a timeline. The back end follows the flaskr layout (`create_app`, `routers/`, the planner passed in with `Depends(get_planner)` so tests can swap it); 5 pytest tests pass (`cd backend && uv run python -m pytest`). The front end follows the TanStack Query layout (`src/services/plan/`, `useMutation`). Photo risk test passes (team agreed it's good enough with the team checking each result): on 13 of the team's own TLC photos (location and time removed, in `test-data/venues/tlc/`), all 6 of Gemini's problem boxes were in the right place, and it answered "can't tell" for the dark room with the lights off; results in `experiments/photo_test_output/results.md`. Feature 2 (planner risk test) passes: with `gemini-3.5-flash`, `find_venues` and a fake `plan_route`, 5 of 5 requests used only listed venues, including two trick requests (it refused Starbucks and the Oriental Museum; for "a drink by the river" it swapped in listed cafés and said so). Feature 1 (router risk test) passes. Durham centre paths and SRTM 30 m heights are saved in `backend/data/`, so they work offline. The step-free route from TLC to the station is 2,047 m with 0 steps (the ordinary route is 1,857 m with 7 step pieces). Slopes look sensible street by street (steepest: Neville Street, about 10%). The bridge fix has a test that passes.
- **Next:** feature 4, the network build script
- **Known problems:** Feature 3 was tested at phone size in the browser, not on a real phone: this Wi-Fi blocks device-to-device connections and Cloudflare tunnels (api.trycloudflare.com doesn't answer). Real-phone check moves to feature 16 (Vultr); a phone hotspot also works for testing. Gemini: `gemini-3.8-flash` returned "503 high demand", and the free tier allows only 5 requests a minute and 20 a day per model (each tool call is one request), so a paid key is now in use; demo mode matters. Gemini makes up arrival times, so times must be calculated in code. Decide in feature 9 whether swapping in a different venue type is allowed (if so, always show it). Photos (for feature 7): Gemini missed chairs without armrests (add a checklist item); it was overconfident about Braille on a sign (tell it to answer "can't tell" for things a photo can't show); it judges one photo at a time, so it called the stairs a barrier although the TLC has a lift (judge each venue from all its photos together). Router: heights come in whole metres, so slopes on pieces of path under about 10 m are noise (622 pieces show over 30%). Measure slope over longer stretches in the router. Bridge ends are blurred by the 30 m data (Prebends Bridge shows 7.7%, though it's nearly flat). Part of the route follows a main road that may have no pavement. The saved paths don't yet include tactile paving or sound signals at crossings (needed for Blind / low vision; added in feature 4). Still to do: compare 3 steep streets with how they feel on foot.
