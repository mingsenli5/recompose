# How Recompose works

The detail behind the [README](../README.md): how routes are chosen, how the score and times are worked out, and how each feature behaves. Every number mentioned here lives in the code file named next to it, so that's where to change it.

## The four profiles

All four profiles use the same router. It picks the route with the lowest total cost, where each piece of path costs its length plus "extra metres" for anything hard for that profile. Things a profile can't use at all are never put on its route. Every number is in `backend/src/backend/router/profiles.py`.

| Profile | What the route avoids | Speed used for times |
|---|---|---|
| **Wheelchair user** | Never: steps, stiles, raised kerbs, slopes over 1 in 12. Avoids: slopes from 1 in 20 to 1 in 12, cobbles, soft ground. | 60 m a minute |
| **Walking aid / limited energy** | Avoids: uphill, steps (more so with no handrail known), slopes over 1 in 12, cobbles, long stretches with no bench. | 40 m a minute, plus a 5-minute rest every 400 m |
| **Blind / low vision** | Avoids: crossings with no lights, and lights with no known beep or vibration. Steps are fine. | 55 m a minute |
| **Sensory / noise sensitive** | Avoids: paths near busy roads (standing in for noise, which has no open data). | 70 m a minute |

## Slope limits

From the Department for Transport's guide (source below):

- **Wheelchair:** steeper than **1 in 12 (8.3%)** is never used, for safety. If no route stays under it, you get the least-steep route, with where it goes over. From **1 in 20 (5%)** up to 1 in 12 is allowed but counts as 3 times its length, so it's avoided where possible and the plan says where it is.
- **Walking aid / limited energy:** steeper than 1 in 12, up or down, counts as twice its length (on top of the extra for going uphill), and the plan says where it is. The guide gives no figure for people walking, so this one is the team's choice.
- The extra costs (3 times, twice) are the team's starting values, not from the guide.
- Our slopes come from 30 m height data, and many are marked "not sure", so these are sensible lines to draw, not precise ones.

**Source:** Department for Transport, *Inclusive Mobility* (2005 edition), section 3.2 "Gradients": "8 per cent (1 in 12) should be used as the absolute maximum" for wheelchair users, and 5 per cent (1 in 20) is preferred. https://assets.publishing.service.gov.uk/media/5a79554040f0b63d72fc4e31/inclusive-mobility.pdf

## How slopes are measured

- **Heights:** NASA's SRTM 30 m height data (from Open Topo Data), saved in `backend/data/`.
- **Bridges:** height data measures the ground, so the middle of a bridge gets the height of the river below. The heights in the middle of each bridge are replaced with a smooth line between its two ends.
- **Slope:** rise ÷ distance, measured over **at least 30 m** of the same street, because heights come in whole metres and a short piece on its own would look far too steep.
- Bridges, and pieces that can't be measured over 30 m, are marked **not sure** (🟡).

## The verdict and what to expect

Before any number, each plan says in words whether you can manage it (decided by code in `backend/src/backend/expect.py`):

- **Manageable on your own:** nothing on the route is over your limits.
- **Manageable with help:** a slope over your limit (only when no route stays under it), or a step at a venue's entrance that matters to your profile. It names the 3 steepest streets; the rest are under "Along the route".
- Venues we haven't checked are said plainly, without changing the verdict.
- There's no "not manageable": steps, raised kerbs and stiles are never put on a route for a profile that can't use them.

**What to expect** then lists a few plain facts that matter to your profile: distance and time, the steepest part, how much is steep, steps, crossings to take care at, cobbles and rough ground, and busy roads. Good news is said too ("None to take care at").

## How the score works

The score is for **comparing plans**; it's how the app and Gemini pick the better one. The verdict says what it means for you.

**A plan is only as good as its weakest part.** Each leg of the route, each venue and the whole day get a score from 0 to 100 for your profile, and the plan's score is the **lowest** of them, shown with the breakdown and the reasons. A day out is a chain: a perfect second leg can't rescue a first leg you can't do.

- **A leg** (the first one is the walk from your start) scores its length ÷ (its length + the router's extra metres for anything hard for you).
- **A leg with something you can't use** (e.g. steeper than 1 in 12 in a wheelchair, when no route stays under it) has a sliding ceiling: at most **49%**, minus 1 point for every 8 m over the limit, never below **5%**. Metres count more the further over the limit they are, and half if we're not sure of the slope.
  - *Why:* this used to be a flat 20%. Since 436 of the 462 wheelchair legs between our venues go over the limit somewhere, nearly every wheelchair plan scored 20% and plans couldn't be told apart. Now they spread from about 48% to 5%.
- **A venue** scores 100, minus points for each checklist item that matters to your profile and is answered "no". A step at the entrance takes 100 off for a wheelchair user and nothing for a blind user.
- **The whole day:** total distance, total climbing, and the longest stretch with no bench or accessible toilet near the route (for wheelchair and walking aid / limited energy).

**How sure we are** is a separate figure. "Can't tell" and "not shown" checklist answers, ⚪ route sections, unchecked or AI-checked checklists, and toilets of unknown access lower it, **never the score**. Unknown counts as unknown, not as bad. A venue with no photo is "not known", not 100%.

Every number is in `backend/src/backend/scoring_rules.py`. They're the team's starting values, not measured or official.

## Day times

Worked out in code (`backend/src/backend/timing.py`), never by Gemini, and shown as estimates:

- **Start:** the time you said ("starting at 10"), or now (UK time).
- **Walking:** each part of the route ÷ your profile's speed (see the profiles table), 5% longer for each 1% of uphill slope, and twice as long on steps. Walking aid / limited energy also gets a 5-minute rest every 400 m.
- **Stays:** what you asked for ("an hour at the café"), or a usual time for the kind of place: café 45 min, food 60, attraction 60, library 45, shop 20.
- **Checks:** a place you must reach by a time ("station by 4") that the plan misses is flagged with a fix (start earlier, or spend less time somewhere). A place closed when you'd be there is flagged. Opening hours we don't know are said plainly.
- These speeds and times are the team's starting values, not measured: change them at the top of `timing.py`.

## Features

### Easier options

A second tab above the plan map. For each stop that makes your day hard (its leg there, or the place itself, is amber or red), it suggests a place of the same kind that makes it easier. Worked out in code (`backend/src/backend/easier.py`); Gemini isn't asked.

- **How it searches:** nearby first (within 500 m), then further away (up to 1.5 km). The station is never swapped.
- **When it suggests one:** only if that stop's part of the day gets easier, the leg on from it is no harder, and the whole day scores no lower and isn't less sure. So a place we have no photo of is never suggested.
- **What it shows:** what's better (e.g. "This part of your day: 44% → 59%", "64 m less over 1 in 12"), with every option on one map:
  - the chosen option (at first, the easiest) coloured by steepness, with ⚠ where you can't go on your own and a hollow pin on the place it replaces;
  - the other options as purple lines, each with a pin on its easier place (tap one, on the map or in the list, to see it);
  - your original route as a dashed grey line.
- **When nothing is easier:** it says so, why (naming the streets, and places we have no photo of), and the closest thing: the easiest of them, and where you may need help.

### Watch the walk

Press **▶ Watch the walk** above a plan map, and dots set off along the routes at the same speed. *(The idea comes from WalkSafe, a DurHack 2025 project.)*

- On **Your route:** you on your route, and someone on the ordinary shortest way. The shorter way arrives first, so you see the detour.
- On **Easier options:** your plan and each easier option, side by side.
- A clock shows walking time at your profile's speed on the flat (from `timing.py`; slopes and steps take longer), and each dot shows its metres and arrival time. The longest route takes 10 seconds.
- A bar over the map says where your dot is and how steep it is, and turns **red** on parts you can't do on your own. Your dot carries your profile's face.
- Pause, resume or stop at any time. It's drawn from the route's own pieces, so it shows exactly what the map shows.

### Going straight there

You don't have to type a request. On the first map:

- tap a place's pin and choose **Go here**, or
- switch **Tapping the map sets** to **End**, tap any point in the area, and press **Go**.

The way is routed and scored by our code like any plan, without Gemini, so it's instant. You get the usual map, score, verdict, Easier options and times. An end point outside the area is refused.

### Blocking a part of the route

Roadworks, or a lift that's out? Tap that part of the route on the map and choose **Block this part**. A short "How to use this map" box above the map explains this too.

- The whole stretch of that street on your route is blocked, and the same stops are re-routed round it (Gemini isn't asked again). The score, verdict, times and map update.
- A bar above the map shows what's blocked and the detour, e.g. "Detour: +60 m, about 1 min more on the move". If the way round isn't longer, it says it's harder for you instead (that's why the first route didn't take it).
- Tap × to unblock one part, or **Back to the original route** (in the bar and on the map).
- If a block leaves no way round, it says so.
- Blocks last only while the page is open.

### Places: adding and removing places

Under the planner, **Places: add or remove places** lets you manage the places the planner can use.

- **Add a place:** a name, a kind, and where it is ("Use my location" or tap the big map). A new place is "not known" until it has photos.
- **Manage a place:** tap its pin to open its window, with its photos (× on each to delete), **Add photos**, **Details** and **Delete place**. The same actions are in a list under the map, for use without the map.
- **When photos are added**, Gemini looks at all of the place's photos together, fills in the accessibility checklist and boxes each problem (labelled "Filled in by Gemini, not checked yet"). If Gemini fails, the photos are kept and you can ask again. When photos are deleted, Gemini checks the rest again; with none left, the place is "not known" again.
- **Privacy:** photos are saved with their location, time and camera details removed.
- **The 21 default places are never changed.** Additions, uploads and deletions are kept apart in `test-data/uploaded-images/` (not in git). Changing a default place's photos changes a copy (in `test-data/uploaded-images/<place>/`), and **Reset to defaults** removes all changes.
- **No password**, by the team's choice: once online, anyone with the link can change the places.

**The TLC in the demo.** The Teaching and Learning Centre is left out of the defaults on purpose, so the team can add it live and Gemini can check the team's own photos.

- Its best 4 photos (entrance, café counter, toilet, seating) and a ready-made checklist (filled by Gemini, checked by an AI review, not a person) are in `test-data/uploaded-images/tlc-demo/`. That folder is kept in git and never reset.
- If Gemini fails on these photos (an error, no key, or no answer within 45 seconds), the ready-made result loads by itself, with a note saying so. The photos are recognised by their contents, so no other photos get this. **Use the TLC's ready-made result** loads it by hand.
- The other 9 TLC photos are in `test-data/tlc-more-photos/`.

### Demo mode (works with the network off)

Tick **Demo mode** under the request box, and saved requests replay real Gemini answers instead of asking Gemini, so the demo works with no internet.

- **What's saved:** only Gemini's choices (which places, in what order, what it said, and what you said about time), in `test-data/demo/saved_answers.json`. Routes, scores and times are worked out again by our code, which needs no internet.
- **Labelled:** a replay says "Written by Gemini (AI) earlier, saved for the demo", and when it was saved.
- **Automatic fallback:** when Gemini can't be reached (or there's no key), a saved request is replayed anyway.
- **Matching:** case, spaces and punctuation don't matter, but the words must be the same. In demo mode, any other request lists the saved ones.

**Saved requests:**
- "Starting at 10: an hour for coffee near the cathedral, then the library, station by 4" (wheelchair, and blind / low vision)
- "Starting at 10: coffee at Cafédral, then visit Durham Castle, station by 4" (wheelchair; shows Easier options)
- "I'd like to visit the Oriental Museum"

To save another (with internet and a Gemini key), from the `backend` folder:

```bash
uv run python -m backend.demo_record wheelchair "your request"
```

**Map images:** the map's background comes from OpenStreetMap over the internet, and their rules forbid downloading it in bulk, so we don't. The browser keeps the images it has shown, so rehearse the demo once with internet on. If some still can't load, the map says so, and the routes, pins and warnings still show.
