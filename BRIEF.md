# Project Brief: Recompose

> Claude: read this at the start of every session. It's the plan. After each feature works and is committed, update the feature's status and the Status section at the bottom. Ask before changing anything else.

## The idea
The user (a disabled person: wheelchair or walking-aid user, low vision, needing accessible toilets or rest stops) sets their needs once, then says what they want to do in Durham in plain words, e.g. "Coffee near the cathedral, then the library, station by 4". The app composes a day plan using the Gemini API with tool calling: it finds places (OpenStreetMap plus places the team has photographed and rated, in MongoDB Atlas), plans each leg with Recompose's own step-free, low-gradient router (OSMnx path network for Durham centre, elevation data with a bridge fix, steps/surface/kerb tags, per-user cost rules), and adds accessible toilets and benches. It shows a timeline and a map route with each section graded ✅ confirmed / 🟡 likely / ⚪ unknown, the team's photos and per-need ratings at each stop, a side-by-side with the ordinary shortest route, the detour cost of a barrier, and an evidence pack for the council.

**Problem, and who has it:** for many disabled people a simple day out takes hours of research or phone calls (is there a step, is the street too steep, where's an accessible toilet?), or trial and error. Ordinary map apps send you the shortest way, steps and all. Durham's steep, cobbled centre makes it a sharp local example.

## Challenge and judging
- **Main challenge:** Accenture: redesign a frustrating process people accept as "just the way things work" using modern AI and LLMs.
- **Its criteria:** Problem & user pain · Innovation & reimagination · Effective use of AI & LLMs · Impact & value · Prototype & technical execution · Responsible AI & feasibility.
- **Also entering:** overall prizes (theme: Composition); Marshall Wace (New Worlds); MLH Best Use of Gemini API, MongoDB Atlas, ElevenLabs, Vultr, Entire; DEV Writing Challenge after the event.
- **How we meet each judging criterion:**
  - Creativity / Innovation: the AI composes your day; the same streets give a different route for each person's needs; barriers turned into detour costs as evidence.
  - Technical execution: our own slope-aware router (OSMnx + elevation + bridge fix + per-user rules), Gemini tool calling with every answer checked against tool results, MongoDB location search, photo ratings.
  - Research / Learning: bridges and elevation resolution, missing map tags, Equality Act 2010 and Approved Document M gradient limits, comparison with Wheelmap / Google Maps / OpenRouteService, feedback from a disabled person at the event.
  - Polish / Completion: needs → plan → graded route → stop details, end to end on a phone, with demo mode.

## The demo (2 minutes)
1. Problem in one sentence, with one real figure.
2. A judge picks needs: wheelchair, max slope.
3. Type: "Coffee near the cathedral, then the library, station by 4". Gemini composes the plan.
4. Side by side: the ordinary shortest route (steps, steep streets) vs Recompose's route, coloured ✅/🟡/⚪.
5. Tap a stop: our photo, its rating per need, accessible toilet nearby; Read aloud (if built).
6. Switch on a photographed step: the route changes, "+600 m detour for wheelchair users".
7. Open the evidence pack: barriers, detour costs, photos, UK rules, draft letter.

**The "watch this" moments:** steps 4 and 6.

## How it's built
- **Day 0 starting point:** B (FastAPI + React/Vite front end), plus OSMnx and NetworkX in the back end and Leaflet + OpenStreetMap tiles in the front end.
- **Folders:** `backend/router/` (build_graph.py, route.py), `backend/places.py`, `backend/planner.py` (Gemini tool calling), `backend/photos_seed.py`, `backend/evidence.py`, `backend/voice.py`, `backend/data/` (saved paths, elevation, places), `frontend/` (needs, map, timeline, demo walk, evidence pack), `experiments/` (risk tests), `test-data/photos/`, `deploy/`.
- **Services and keys** (names only; the values are in `.env`): `GEMINI_API_KEY`, `MONGODB_URI`, `ELEVENLABS_API_KEY`. Vultr for hosting; Entire for the repo mirror. OpenStreetMap, Overpass and elevation data need no keys (credit OpenStreetMap on the map).
- **Faked for the demo** (labelled in the code): saved day out and saved routes in demo mode; slopes from 30 m elevation unless upgraded; ⚪ sections have no data. Photos are the team's own, with faces and number plates blurred.

## Features, in build order
| # | Feature | Where | Done when | Owner | Status |
|---|---|---|---|---|---|
| 1 | **Router risk test:** OSMnx paths for Durham centre + 30 m elevation + bridge fix; remove steps; route TLC → station (Must) | `experiments/` | The route uses no path tagged as steps; slopes look sensible, including on bridges | | done |
| 2 | **Planner risk test:** Gemini picks a plan from a fixed list of 10 real places, calling a dummy route tool (Must) | `experiments/` | Over 5 requests it never names a place not in the list | | to do |
| 3 | Walking skeleton: needs form + text box → hard-coded plan → map with a route line and a timeline (Must) | `backend/`, `frontend/` | Runs end to end on a phone with fake data | | to do |
| 4 | Network build script: paths, tags, elevation, slopes, bridge fix → saved graph (Must) | `backend/router/build_graph.py`, `backend/data/` | Graph file loads in under a few seconds; slopes stored on every path | | to do |
| 5 | Router: per-user cost rules + ✅/🟡/⚪ grading, as `/api/route` (Must) | `backend/router/route.py` | Tests: a wheelchair route never uses steps or paths over the slope limit (tests use a small fake network) | | to do |
| 6 | Places and facilities: OpenStreetMap places, accessible toilets, benches (saved Overpass answers) + MongoDB with location search (Must) | `backend/places.py` | "Toilets within 200 m of this route" returns real results | | to do |
| 7 | Team photo loader: photos + locations → Gemini rating per need → faces blurred → MongoDB; feeds router grading (Must) | `backend/photos_seed.py`, `test-data/photos/` | 15–20 places and paths loaded; photographed sections show ✅ | | to do |
| 8 | Gemini planner with tool calling (`find_places`, `plan_route`, `find_facilities`), answers checked (Must) | `backend/planner.py` | Rejects anything not returned by a tool; a test with a fake Gemini passes without a key | | to do |
| 9 | Map + timeline: route coloured by grading, place pins with photos and ratings (Must) | `frontend/` | Plan from feature 8 shows correctly on a phone | | to do |
| 10 | Demo mode: saved day out and a demo walk (Must) | both | Works with the network off | | to do |
| 11 | Side-by-side ordinary route (same network, no rules) (Should) | `backend/router/route.py`, `frontend/` | Both routes on the map with distance and number of steps | | to do |
| 12 | Barrier switch + detour cost (Should) | `backend/router/route.py`, `frontend/` | Switching a barrier on changes the route and shows the extra metres | | to do |
| 13 | Evidence pack + councillor letter (Gemini), stored in MongoDB, shareable link (Should) | `backend/evidence.py`, `frontend/evidence` | Opens from a link on another phone; labels AI-written parts | | to do |
| 14 | Read the plan aloud (ElevenLabs) (Should) | `backend/voice.py`, `frontend/` | A play button reads the plan in a natural voice | | to do |
| 15 | Deploy to Vultr with a public link and QR code (Should) | `deploy/` | Opens on a judge's phone over mobile data | | to do |
| 16 | 1 m LIDAR upgrade; "what it could be" pictures; live lenses; AR (Stretch) | various | — | | stretch |

## Risks and fallbacks
| Risk | How we test it early | Fallback |
|---|---|---|
| **Router: missing tags, bad slopes, bridges** | Feature 1: route TLC → station with steps removed; look at the slope of every path on the route, especially bridges | Use OpenRouteService's wheelchair option for the route itself; keep our grading and photos on top |
| **30 m elevation too coarse for short steep streets** | Compare the router's slope for 3 streets you know are steep with how they feel on foot | Mark slope as 🟡 unless confirmed by our photos; LIDAR upgrade if time |
| **Gemini invents places or times** | Feature 2: 5 requests against a fixed list of 10 places | Gemini chooses from a numbered list only; times are calculated in code |
| **Gemini rates photos badly** | Rate 5 team photos and compare with your own judgement | Team sets ratings by hand; Gemini only writes the descriptions |
| **Overpass or OSMnx downloads fail on the venue Wi-Fi** | Download Durham centre once tonight and save the files | Work from the saved files only |

## Out of scope
- Public photo uploads, accounts, confirmations and moderation (pitch "what's next" only).
- Google Maps or Google photos (their terms forbid storing them or showing them on a non-Google map).
- Routing outside Durham centre; indoor routing; a native phone app.
- Legal advice or certifying compliance.

## Pivot triggers
- Router test fails badly → OpenRouteService wheelchair routing for the route itself, with our grading and photos on top.
- Gemini invents places in the planner test → numbered-list choice only; times calculated in code.
- Core path (needs → plan → graded route on the map → stop details) not end to end by 21:00 Saturday → cut the evidence pack, read-aloud and Vultr; polish the core.

## Status
- **Last updated:** Sat 14 Nov, 19:15
- **Working now:** feature 1 (router risk test) passes. Durham centre paths and SRTM 30 m heights are saved in `backend/data/`, so they work offline. The step-free route from TLC to the station is 2,047 m with 0 steps (the ordinary route is 1,857 m with 7 step pieces). Slopes look sensible street by street (steepest: Neville Street, about 10%). The bridge fix has a test that passes.
- **Next:** feature 2, the planner risk test
- **Known problems:** heights come in whole metres, so slopes on pieces of path under about 10 m are noise (622 pieces show over 30%). Measure slope over longer stretches in the router. Bridge ends are blurred by the 30 m data (Prebends Bridge shows 7.7%, though it's nearly flat). Part of the route follows a main road that may have no pavement. Still to do: compare 3 steep streets with how they feel on foot.
