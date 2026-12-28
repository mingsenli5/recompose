# Recompose

A day planner for disabled people in Durham. Tell it what you want to do in plain English, and it will create a day and a route to meet your access requirements, tells you honestly whether you can manage it, and suggests an easier day when you can't.

![Recompose's header above four 3D figurines: a wheelchair user, a person with a walking stick, a person with a white cane, and a person wearing ear defenders](docs/images/cover.jpg)

Built in 24 hours at DurHack 2026 for the Accenture challenge. It's a hackathon prototype: it covers central Durham only, and it isn't hosted anywhere yet, so you run it on your own machine.

## Why

For a lot of disabled people, a day out starts with research and phone calls. Is there a step at the door? Is that street too steep? Where's the nearest accessible toilet? The shortest route, complete with steps, is sent to you by standard map apps, and nothing alerts you that the day you have scheduled won't work.

Durham makes this hard. The centre is built on a hill, with cobbles and steps everywhere: of the 462 wheelchair routes between the places in the app, 436 go over the UK's recommended slope limit somewhere.

## What it does

You pick one of four access profiles (wheelchair user, walking aid or limited energy, blind or low vision, or noise sensitive), tap where you're starting, and type something like:

> Starting at 10: an hour for coffee near the cathedral, then the library, station by 4

Recompose comes back with:

- **a verdict in words first**, such as "Manageable on your own" or "Manageable with help", and what to expect on the way
- **a route built for your profile**, not the shortest one: step-free and as gentle as possible for a wheelchair, avoiding crossings with no beeping lights for a blind user, keeping away from busy roads for someone sensitive to noise
- **arrival times and a score** for the whole day, broken down by each walk and each stop, plus a separate figure for how sure it is
- **a photo of each place with its problems boxed**, like a step at the entrance, and an accessibility checklist
- **easier options**: a different café or shop of the same kind that would make the day easier, if there is one

The same request gives each profile a different day:

![The same request planned for all four profiles, side by side on maps of Durham. The wheelchair route is 6.9 km against 4.4 km for the shortest way; the other three are within half a kilometre of the shortest way](docs/images/four-profiles.jpg)

Press **Watch the walk** to see your route raced against the ordinary shortest way. The shortest way gets there first, which shows how far the detour goes:

![Two dots walking at the same speed, one on the wheelchair route and one on the shortest way; the shortest way arrives first](docs/images/watch-the-walk.gif)

You can also block a street (roadworks, a broken lift) and get rerouted, add new places and have them checked from your own photos, and switch on Demo mode to keep it working with no connection to Gemini.

## Run it locally

You'll need [uv](https://docs.astral.sh/uv/) (it brings Python 3.12 or newer), [Node.js](https://nodejs.org/) with npm, and, optionally, a [Google Gemini API key](https://aistudio.google.com/apikey).

```bash
git clone https://github.com/mingsenli5/recompose.git
cd recompose
```

If you have a Gemini key, put it in a file called `.env` in the top folder:

```
GEMINI_API_KEY=your-key-here
```

The app works without one too: it replays saved Gemini answers for the example requests, or shows a sample plan, and tells you when it's doing either.

Start the back end (routing, scoring and the Gemini calls):

```bash
cd backend
uv run fastapi dev src/backend/main.py --port 8000
```

Then, in a second terminal, start the front end:

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173. Keep both terminals running; if either stops, the page shows "Load failed".

To run the tests, which use a fake Gemini and need no key or internet:

```bash
cd backend
uv run python -m pytest
```

## How it works

Instead of asking for the shortest route, Recompose asks which route is easiest for you. It uses its own router rather than a maps API. It builds the street network from OpenStreetMap, with heights from NASA's 30 m elevation data, and each profile adds a cost to whatever makes a path hard for that person.

For a wheelchair user, steps, stiles and raised kerbs are ruled out completely, and anything steeper than 1 in 12 (the "absolute maximum" in the Department for Transport's *Inclusive Mobility* guide) is avoided whenever there's another way round.

Recompose scores a day the way you'd live it: by its hardest part. Each walk, each stop and the day as a whole are scored for your profile, and the plan takes the lowest score, since a perfect afternoon can't make up for a morning you can't get through.

Missing information (like a stretch of path with no data, a checklist question the photos can't answer, or a toilet whose access isn't recorded) lowers a separate "how sure we are" figure, never the score itself, so something unknown is treated as unknown, not as bad.

The full rules (profiles, slope limits, the score, timings and how each feature works) are in [docs/how-it-works.md](docs/how-it-works.md).

## How AI is used

Gemini (`gemini-3.5-flash`) does two jobs, and our code checks both.

**Planning the day.** Gemini reads your request and calls two tools that our code runs: one to find places, and one to route and score a plan. It chooses the places and their order, passes on your timings, and writes a short message labelled "Written by Gemini (AI)".

Everything else is worked out in code: every distance, time and score. Code also rejects any answer that names a place the tools didn't return or states a figure of its own; after one retry, you get an honest "couldn't make a plan I can check". A **What Gemini did** panel shows every tool call, so you can see exactly what it tried.

**Checking places from photos.** For each place, Gemini looks at all its photos at once, fills in an accessibility checklist and boxes each problem. A second AI (Claude Code) then reviewed the default checklists against the photos and changed 23 answers that claimed more than the photos show. No person has checked them, and the app says so. A place with no usable photo stays "not known" rather than being guessed.

**Building the app.** We built Recompose with a lot of help from Claude Code (Anthropic), which also designed the page's look, including the header animation and the 3D figurines. The team chose the features, checked the results and made the decisions.

## Limitations

- It only covers central Durham, and the 21 places it ships with plus any you add.
- Slopes are approximate. 30 m height data blurs short steep streets and the ends of bridges, so those parts are marked "not sure". 1 m LIDAR data would fix most of this.
- Place checklists come from AI and haven't been checked by a person. Gemini can also give different answers for the same photos on different runs.
- There's no live information: it can't know whether a lift is working today.
- "Quiet" means "away from busy roads", because there's no open noise data for Durham.
- Walking speeds, rest stops and score weights are our own starting values, not measured or official.

## Built with

- **Back end:** Python, FastAPI, uv
- **Routing:** OSMnx and NetworkX, on OpenStreetMap data; Shapely and GeoPandas for shapes and distances
- **AI:** Google Gemini API (`google-genai`)
- **Front end:** React, TypeScript, Vite, TanStack Query
- **Map:** Leaflet and React Leaflet, with OpenStreetMap tiles
- **3D figurines:** three.js, built in code from simple shapes
- **Typeface:** Atkinson Hyperlegible Next, designed by the Braille Institute for low-vision readers
- **Data:** JSON files in the repo, no database
- **Heights:** NASA SRTM 30 m data, through Open Topo Data
- **Other:** NumPy, OpenCV, httpx, python-dotenv; pytest and oxlint for checks

## Project layout

| Path | What's there |
|---|---|
| `backend/src/backend/router/` | The path network, routing and the rules for each profile |
| `backend/src/backend/scoring.py`, `scoring_rules.py` | The score, and every number it uses |
| `backend/src/backend/expect.py` | The verdict and "What to expect" |
| `backend/src/backend/timing.py` | Arrival times |
| `backend/src/backend/easier.py` | Easier options |
| `backend/src/backend/planner.py` | Gemini planning with tool calls |
| `backend/data/` | Saved paths, heights, toilets and benches |
| `frontend/src/` | The web page |
| `test-data/venues/` | The places, their photos, credits and checklists |
| `docs/how-it-works.md` | The full rules |
| `BRIEF.md` | The original project plan and status |

## Credits

- Map data © OpenStreetMap contributors (ODbL)
- Venue photos from Wikimedia Commons and Geograph; each is credited in the app with its author, licence and date
- Atkinson Hyperlegible Next by the Braille Institute (SIL Open Font Licence)
- Slope limits from the Department for Transport, *Inclusive Mobility* (2005), section 3.2
- Watch the walk was inspired by [WalkSafe](https://github.com/HermioneTsou/nanatsou_WalkSafe_durhack2025), a DurHack 2025 project ([Devpost](https://devpost.com/software/safewalk-e2kd0c))
