# Project Brief: Recompose

> Claude: read this at the start of every session. It's the plan. After each feature works and is committed, update the feature's status and the Status section at the bottom. Ask before changing anything else.

## The idea
The user (a small business owner, or a disabled visitor or their friend) takes a few photos of a venue: the entrance, inside, the counter, the toilet. The app spots possible access barriers using the Gemini API's vision (steps, narrow doors, no handrail, hard-to-see step edges, high counters, clutter), lets the user confirm or correct them, and matches each to fixes, cheapest first, from a rules file based on UK guidance. It saves an owner plan and a visitor access guide in MongoDB Atlas, each with a shareable link and QR code. It shows the confirmed barriers, the top fix drawn on the photo as a before/after, the owner's quick-wins list with rough cost bands and rule links, and a plain-English access guide for visitors.

**Problem, and who has it:** before going anywhere new, many disabled people have to phone ahead to ask whether they can get in, or risk being stuck outside. Venues rarely publish this, because an access guide sounds like expert work, and owners don't know what's wrong, what it costs or where to start. Everyone accepts it as "just how it is".

## Challenge and judging
- **Main challenge:** Accenture: redesign a frustrating process people accept as "just the way things work" using modern AI and LLMs.
- **Its criteria:** Problem & user pain · Innovation & reimagination · Effective use of AI & LLMs · Impact & value · Prototype & technical execution · Responsible AI & feasibility.
- **Also entering:** overall prizes (theme: Composition); Marshall Wace (New Worlds); MLH Best Use of Gemini API, MongoDB Atlas, Vultr, ElevenLabs (if read-aloud is built), Entire; DEV Writing Challenge after the event.
- **How we meet each judging criterion:**
  - Creativity / Innovation: recompose a place: see it through someone else's eyes (live lenses), then see it fixed (before/after); one set of photos serves both owners and visitors.
  - Technical execution: Gemini structured vision output validated against a rules file, human-in-the-loop confirmation, overlay drawing, deployed web app, shareable stored guides.
  - Research / Learning: Equality Act 2010 (reasonable adjustments), Approved Document M Vol 2 and BS 8300; Gemini's accuracy measured against our own checklist on 10 photos; comparison with AccessAble (surveyor-written guides); feedback from a disabled person or venue owner at the event.
  - Polish / Completion: photos → confirmed barriers → fixes → owner plan → visitor guide, end to end on a phone, with demo mode.

## The demo (2 minutes)
1. Problem in one sentence, with one real figure.
2. A judge photographs the TLC entrance on their own phone via the QR code.
3. The list of possible barriers appears; untick or edit one to show the user stays in control.
4. Drag the before/after slider: the cheapest fix drawn on the photo.
5. (If built) live low-vision lens on the camera: step edges and signs fade.
6. Open the owner plan (quick wins, cost bands) and the visitor guide (plain English, QR code); tap Read aloud (if built).
7. (If built) View in AR: a full-size ramp at the entrance.

**The "watch this" moment:** step 4 (and step 5 for the overall judges).

## How it's built
- **Day 0 starting point:** B (FastAPI + React/Vite front end; must work in a phone browser).
- **Folders:** `backend/` (barriers.py for Gemini, rules.json, fixes.py, guides.py for MongoDB, render.py, privacy.py, voice.py, ramp.py), `frontend/` (upload, confirm screen, before/after, lenses, owner plan, visitor guide), `experiments/` (risk tests), `test-data/` (photos + expected.csv), `deploy/` (Vultr).
- **Services and keys** (names only; the values are in `.env`): `GEMINI_API_KEY`, `MONGODB_URI`, `ELEVENLABS_API_KEY` (if built). Vultr for hosting. Entire for the repo mirror and agent sessions.
- **Faked for the demo** (labelled in the code): cost bands come from a small table; demo mode uses a saved example venue if the network fails. The guide is labelled as a self-assessment with AI help, not a survey.

## Features, in build order
| # | Feature | Where | Done when | Owner | Status |
|---|---|---|---|---|---|
| 1 | **Risk test:** Gemini barrier detection on real photos (Must) | `experiments/` | Valid JSON for 10 TLC photos; compared with a hand-written checklist (`test-data/expected.csv`), most barriers found and few invented | | to do |
| 2 | Walking skeleton: upload photos → hard-coded barrier list → confirm screen → fixes → owner plan and guide pages (Must) | `backend/`, `frontend/` | Runs end to end on a phone with fake data | | to do |
| 3 | Rules and fixes file: barrier types → rule IDs → fixes cheapest first, cost bands, plain-English text (Must) | `backend/rules.json` | Every barrier type used in the skeleton has at least one fix and a rule | | to do |
| 4 | Barrier detection in the app (Gemini, structured output, types validated against `rules.json`) (Must) | `backend/barriers.py` | Unknown types rejected; a test with a fake Gemini passes without a key | | to do |
| 5 | Confirm / edit screen (Must) | `frontend/` | Ticking, unticking and editing a barrier changes the fixes shown | | to do |
| 6 | Owner plan page (quick wins first, cost bands, rule links, "not legal advice") (Must) | `frontend/`, `backend/fixes.py` | Shows the confirmed barriers' fixes in cheapest-first order | | to do |
| 7 | Visitor access guide page + QR code, stored in MongoDB Atlas (Must) | `frontend/guide`, `backend/guides.py` | Opens from a link or QR on another phone | | to do |
| 8 | Demo mode and error messages (Must) | both | Works with the network off; clear message when Gemini fails | | to do |
| 9 | Before/after illustration of the top fix (labelled overlay or ramp sketch at the barrier's position) (Should) | `backend/render.py` | On 3 photos the overlay sits on the right barrier | | to do |
| 10 | Live lenses (low vision, colour blindness) on the camera view (Should) | `frontend/` | Lenses work on a phone over https | | to do |
| 11 | Read aloud with ElevenLabs (Should) | `backend/voice.py`, `frontend/` | A play button reads the guide in a natural voice | | to do |
| 12 | Deploy to Vultr with a public link and QR code (Should) | `deploy/` | Opens on a judge's phone over mobile data | | to do |
| 13 | Face and number-plate blurring before sharing (Should) | `backend/privacy.py` | Faces in a test photo are blurred in the guide | | to do |
| 14 | AR "see the fix" (`<model-viewer>`, simple ramp model as glTF/USDZ) (Should) | `frontend/`, `backend/export.py` | Ramp opens in AR on a phone at real size | | to do |
| 15 | Optional typed step height → ramp length from the rules (Could) | `backend/ramp.py` | 180 mm → 1 in 15, about 2.7 m | | to do |
| 16 | Access score as music; AR guide on the door sticker (Stretch) | `frontend/` | — | | stretch |

## Risks and fallbacks
| Risk | How we test it early | Fallback |
|---|---|---|
| **Gemini misses or invents barriers** | 10 photos indoors at the TLC plus 2–3 at its entrance; write your own checklist of barriers per photo in `test-data/expected.csv`; compare Gemini's JSON with it | Checklist mode: the user answers a few yes/no questions (steps? handrail? door width?) with the photo as illustration; Gemini only words the guide |
| **Before/after overlay looks crude** | Ask Gemini for the barrier's position (box) and draw a labelled overlay on 3 photos | Labelled boxes and icons instead of a drawn fix |
| **Gemini uses rules or types that don't exist** | Check every type and rule ID it returns on 5 photos | Reject anything not in `rules.json`; show the rest |
| **Ramp numbers wrong** (only for the optional typed height) | Check the table against the official Approved Document M Vol 2 PDF (Table 1) | Must be right before the demo |
| **Live lenses or AR fail on phones** | Open a test page with the camera and a filter over the tunnel on an iPhone and an Android | Skip; the core doesn't depend on them |

## Out of scope
- Accounts and login; visitor co-signing and a map.
- Precise measurement as a core feature (a typed step height is optional).
- Certifying compliance, legal advice or professional surveys; Northern Ireland and Scottish rules.
- Floor plans; a native phone app.

## Pivot triggers
- Gemini's barrier lists poor after the risk test → checklist mode (user answers a few yes/no questions; Gemini writes the guide).
- Before/after overlay not convincing by 21:00 Saturday → labelled boxes and icons.
- Core path (photos → confirmed barriers → fixes → owner plan → visitor guide) not end to end by 21:00 → cut lenses, read-aloud and AR; polish the core.

## Status
- **Last updated:** Sat 14 Nov, 16:55 (draft, before the build; replaces the earlier measuring version)
- **Working now:** project set up (starting point B), nothing built yet
- **Next:** feature 1, the Gemini barrier-detection risk test
- **Known problems:** none yet
