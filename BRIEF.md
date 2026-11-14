# Project Brief: Recompose

> Claude: read this at the start of every session. It's the plan. After each feature works and is committed, update the feature's status and the Status section at the bottom. Ask before changing anything else.

## The idea
The user (a disabled person, a citizen or a business owner) photographs an accessibility barrier, such as a step at a shop entrance, with an A4 sheet or bank card held against it. The app measures the step and designs the fix, using OpenCV (the reference object gives scale and camera position), a rules file based on UK guidance, and the Gemini API for plain-English explanations. It saves each report in MongoDB Atlas so it has a shareable link. It shows the photo with the ramp drawn in (correct perspective), the measurements, a plain-English explanation linked to the rule behind it, a rough cost, and an optional AI-written covering message for the council, the business owner or a builder.

**Problem, and who has it:** fixing an inaccessible entrance is stuck at the first step. Disabled people and citizens can only make a vague complaint that's easy to ignore; business owners don't know what's required, what it costs or where to start. So barriers stay, because "that's just how the building is".

## Challenge and judging
- **Main challenge:** Accenture: redesign a frustrating process people accept as "just the way things work" using modern AI and LLMs.
- **Its must-haves / criteria:** Problem & user pain · Innovation & reimagination · Effective use of AI & LLMs · Impact & value · Prototype & technical execution · Responsible AI & feasibility.
- **Also entering:** overall prizes (theme: Composition); Marshall Wace (New Worlds); MLH Best Use of Gemini API, MongoDB Atlas, Vultr, ElevenLabs (if read-aloud is built), Entire; DEV Writing Challenge after the event.
- **How we meet each judging criterion:**
  - Creativity / Innovation: "recompose" a place: see the accessible version drawn into your own photo; experience lenses; one photo becomes evidence or a plan.
  - Technical execution: reference-object pose estimation (`solvePnP`), 3D ramp from rules drawn with `projectPoints`, LLM output checked against rule IDs, deployed web app.
  - Research / Learning: Equality Act 2010 (reasonable adjustments), Approved Document M Vol 2 and BS 8300 ramp rules; measured accuracy against a tape measure; feedback from a disabled person at the event.
  - Polish / Completion: one entrance step, done end to end on a phone, with demo mode.

## The demo (2 minutes)
1. Problem in one sentence, with one real figure. (Judges see the title page.)
2. A judge holds an A4 sheet against a real step in the TLC and photographs it on their own phone via the QR code.
3. "This step is 18 cm. That's too high for most wheelchair users, so it needs a ramp about 2.7 m long." Numbers, explanation and rule link appear.
4. Drag the before/after slider: the same step with a ramp drawn in, in the right perspective.
5. (If built) switch to the low-vision lens: the step edge fades; add contrast strips and it reappears.
6. Tap Share, pick *the business owner*: the report page plus an AI-written covering message.
7. (If built) View in AR: the ramp at real size at the step.

**The "watch this" moment:** step 4, the ramp drawn into the judge's own photo.

## How it's built
- **Day 0 starting point:** B (FastAPI + web front end; must work in a phone browser).
- **Folders:** `backend/` (measure, ramp, render, explain, reports, privacy, voice), `frontend/` (upload, slider, lenses, report page), `experiments/` (risk tests), `test-data/` (photos + real heights), `deploy/` (Vultr).
- **Services and keys** (names only; the values are in `.env`): `GEMINI_API_KEY`, `MONGODB_URI`, `ELEVENLABS_API_KEY` (if built). Vultr for hosting. Entire for the repo mirror and agent sessions.
- **Faked for the demo** (labelled in the code): rough costs come from a small price table; demo mode uses a saved example photo if the network fails.

## Features, in build order
| # | Feature | Where | Done when | Owner | Status |
|---|---|---|---|---|---|
| 1 | Risk test: find the A4 sheet and measure the step | `experiments/` | Step height within ~1 cm on 10 test photos | | to do |
| 2 | Walking skeleton: upload → hard-coded numbers and explanation → photo, numbers, placeholder slider, report page | `backend/`, `frontend/` | Runs end to end on a phone with fake data | | to do |
| 3 | Reference detection: A4 or bank card → corners → pose → step height; printed-marker fallback | `backend/measure.py` | Real heights for the test photos appear on the page | | to do |
| 4 | Rules file and ramp calculator (gradient lookup by rise, landings) | `backend/rules.json`, `backend/ramp.py` | 180 mm → 1 in 15, about 2.7 m; matches the rules table for 5 test values | | to do |
| 5 | Ramp drawn into the photo with `projectPoints`, filled and shaded | `backend/render.py` | On 3 photos the ramp's top edge meets the step edge by eye | | to do |
| 6 | Plain-English explanation (Gemini), citing rule IDs | `backend/explain.py` | Invalid or missing rule IDs rejected; no jargon | | to do |
| 7 | Shareable report page, stored in MongoDB Atlas; "not legal advice" note | `frontend/report`, `backend/reports.py` | Opens from a link on another phone; prints to PDF | | to do |
| 8 | Demo mode and error messages | both | Works with the network off; clear message when no A4 sheet is found | | to do |
| 9 | Face and number-plate blurring before sharing | `backend/privacy.py` | Faces in a test photo are blurred in the report | | to do |
| 10 | Fix options (straight ramp, side ramp, platform lift) with rough costs | `backend/ramp.py`, `frontend/` | Switching option redraws the ramp and cost | | to do |
| 11 | Experience lenses: low vision, colour blindness, wheelchair eye height | `frontend/` | Switching lens changes the photo as described | | to do |
| 12 | AI covering message, recipient chosen (council, business owner, builder) | `backend/explain.py` | Three different, sensible messages for one report | | to do |
| 13 | Read aloud with ElevenLabs | `backend/voice.py`, `frontend/` | A play button reads the explanation in a natural voice | | to do |
| 14 | Deploy to Vultr with a public link and QR code | `deploy/` | Opens on a judge's phone over mobile data | | to do |
| 15 | AR view (`<model-viewer>`, ramp exported as glTF/USDZ) | `frontend/`, `backend/export.py` | Ramp opens in AR on a phone at real size | | to do |
| 16 | Access score as music; under-the-hood debug overlay | `frontend/` | — | | stretch |

## Risks and fallbacks
| Risk | How we test it early | Fallback |
|---|---|---|
| A4 sheet or card not found reliably (glare, white on pale) | 10 photos indoors at the TLC plus 2–3 at its entrance, straight-on and angled, real heights noted | Printed ArUco marker mode |
| Drawn ramp doesn't line up with the step | Draw a simple box at the measured step on 3 photos | Flat outline with dimensions |
| The LLM invents rules or numbers | Check every rule ID on 5 cases | Show only sentences with a valid rule ID; template text |
| Ramp numbers wrong | Check the table against the official Approved Document M Vol 2 PDF (Table 1) | Must be right before the demo |
| AR looks unconvincing (only if attempted) | Open a simple ramp model at a real step | Skip AR |

## Out of scope
- Accounts and login; co-signing and a barrier map.
- Architect-level detail, floor plans, interiors beyond one entrance step.
- A native phone app.
- Legal advice or certifying compliance; Northern Ireland and Scottish rules.

## Pivot triggers
- A4 detection unreliable after the risk test → printed-marker mode for the demo.
- Drawn ramp doesn't line up by 21:00 Saturday → flat outline with dimensions.
- Core path (photo → measurement → drawn ramp → explanation → report) not end to end by 21:00 → cut lenses, messages, read-aloud and AR; polish the core.
- Both measurement approaches fail → switch to Resolve (runner-up).

## Status
- **Last updated:** Sat 14 Nov, 15:45 (draft, before the build)
- **Working now:** nothing yet
- **Next:** feature 1, the A4 measurement risk test
- **Known problems:** none yet
