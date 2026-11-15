# Recompose

A day planner for disabled people in Durham. Set your needs once (wheelchair, walking aid, low vision, accessible toilets), choose where you start (tap the map, or use your location), say what you want to do in plain words, and get a step-free, low-slope route with each section graded ✅ confirmed / 🟡 likely / ⚪ unknown, a score broken down by leg and stop, and each stop's photo with its problems boxed and its accessibility checklist. Your start is only kept while the page is open, never saved; a start outside the area we cover (Durham city centre, outlined on the map) gets "outside the area we cover".

Built at DurHack 2026. The full plan is in [BRIEF.md](BRIEF.md).

## Built with
- **Back end:** Python, FastAPI, uv
- **Routing:** OSMnx (downloads OpenStreetMap paths), NetworkX (finds routes)
- **AI:** Google Gemini API (`google-genai`)
- **Data:** JSON files in the repo (venues, and saved OpenStreetMap answers for benches and toilets); no database
- **Other Python:** NumPy, OpenCV, python-dotenv, Shapely and GeoPandas (map shapes and distances; they come with OSMnx)
- **Testing:** pytest
- **Front end:** React, TypeScript, Vite, TanStack Query
- **Map:** Leaflet, React Leaflet, OpenStreetMap tiles
- **Map data:** © OpenStreetMap contributors (ODbL)
- **Venue photos:** the team's own (the TLC, added live on the Places page in the demo), and openly licensed photos from Wikimedia Commons and Geograph (CC BY-SA 2.0), found with their free APIs through httpx (which comes with FastAPI), each credited with its author, licence and date

## The verdict and what to expect
Before any number, each plan says in words whether you can manage it (`backend/src/backend/expect.py`, decided by code):
- **Manageable on your own:** nothing on the route is over your limits.
- **Manageable with help:** a slope over your limit (only when no route stays under it), or a step at a venue's entrance that matters to your profile. It names where (the 3 steepest streets; the rest are under "Along the route").
- Venues we haven't checked are said plainly, without changing the verdict. There's no "not manageable": steps, raised kerbs and stiles are never put on a route for a profile that can't use them.
- **What to expect:** a few plain facts that matter to your profile: distance and time, the steepest part, how much is steep, steps, crossings to take care at, cobbles and rough ground, busy roads. Good news is said too ("None to take care at").

## How the score works
The score is for comparing plans (it's how the app and Gemini pick the better one); the verdict above says what it means for you.
**A plan is only as good as its weakest part.** Each leg of the route, each venue and the whole day get a score from 0 to 100 for your profile, and the plan's score is the lowest of them, shown with the breakdown and the reasons.
- **A leg** (the first one is the walk from your start): its length ÷ (its length + the extra metres the router's own rules add for anything hard for you: steps, slopes, cobbles, crossings, busy roads). A leg with something you can't use (e.g. steeper than 1 in 12 in a wheelchair, when no route stays under it) gets a sliding ceiling: at most 49% (so always "likely problems"), minus 1 point for every 8 m over the limit, never below 5%. Metres count more the further over the limit they are, and half if we're not sure of the slope. Before this, every such leg scored 20%, and 436 of the 462 wheelchair legs between our venues have one, so nearly every wheelchair plan scored 20%; now they spread from about 48% to 5%. These numbers are the team's choice, not from the guide.
- **A venue:** 100, minus points for each checklist item that matters to your profile and is answered "no" (a step at the entrance takes 100 off for a wheelchair user and nothing for a blind user).
- **The whole day:** total distance, total climbing, and the longest stretch with no bench or accessible toilet near the route (wheelchair and walking aid / limited energy).
- **How sure we are** is a separate figure: "can't tell", "not shown", ⚪ route sections, unchecked or AI-checked checklists and toilets of unknown access lower it, never the score. A venue we have no photo of is "not known", not 100%.
- Every number is in one file, `backend/src/backend/scoring_rules.py`. They're the team's starting values, not measured or official.

## Adding and removing places
Under the planner, **Places: add or remove places** lets anyone using the app add a place (name, kind, and where it is: "Use my location" or tap the map), add photos to it, and delete places. A new place is "not known" until it has photos. When photos are added, Gemini looks at all of them together, fills the accessibility checklist and boxes each problem on the photos (labelled "Filled in by Gemini, not checked yet"); if Gemini fails, the photos are kept and you can ask again. Photos are saved with their location, time and camera details removed. The 21 default places are never changed: additions, uploaded photos and deletions are kept apart in `test-data/uploaded-images/` (not in git), and **Reset to defaults** removes them all. There's no password, by the team's choice: once the app is online, anyone with the link can change the places.

The Teaching and Learning Centre (TLC) is left out of the defaults on purpose: in the demo the team adds it live and Gemini annotates the team's own photos. Its best 4 photos for the demo (entrance, café counter, toilet, seating) and a ready-made checklist for them (filled by Gemini, checked by an AI review, not a person) are in `test-data/uploaded-images/tlc-demo/`, the one folder there that's kept in git and never reset; if Gemini fails on these photos (an error, no key, or no answer within 45 seconds), that earlier result loads by itself, with a plain note saying so ("Gemini didn't answer in time, so this shows its result for these photos from earlier"); the photos are recognised by their contents, and no other photos ever get it. **Use the TLC's ready-made result** loads it by hand too. The other 9 TLC photos are in `test-data/tlc-more-photos/`.

## Blocking a part of the route
A short "How to use this map" box above the map explains this. Roadworks, or a lift that's out? Tap that part of the route on the map and choose **Block this part**. The whole stretch of that street on your route is blocked, and the back end re-routes the same stops round it (Gemini isn't asked again), with the score, verdict, times and map updated. A bar above the map shows what's blocked (tap × to unblock one, or **Back to the original route**, which is also on the map) and the detour against nothing blocked, e.g. "Detour: +60 m, about 1 min more on the move". If the way round is no longer, it says it's harder for you instead (that's why the first route didn't take it). If a block leaves no way round, it says so. Blocks last only while the page is open.

## Day times
Worked out in code (`backend/src/backend/timing.py`), never by Gemini, and shown as estimates:
- **Start:** the time you said ("starting at 10"), or now (UK time) if you didn't say.
- **Walking:** each part of the route ÷ a walking speed for your profile (wheelchair 60 m a minute, walking aid / limited energy 40, blind / low vision 55, sensory 70), slower uphill (5% longer for each 1% of slope) and on steps (twice as long). Walking aid / limited energy also gets a 5-minute rest every 400 m.
- **Stays:** what you asked for ("an hour at the café"), or a usual time for the kind of place (café 45 min, food 60, attraction 60, library 45, shop 20).
- **Checks:** a place you must reach by a time ("station by 4") that the plan misses is flagged with a fix (start earlier, or spend less time somewhere); a place closed when you'd be there is flagged; opening hours we don't know are said plainly.
- These speeds and times are the team's starting values, not measured: change them at the top of `timing.py`.

## Slope limits
Set in `backend/src/backend/router/profiles.py`, from the guide below:
- **Wheelchair:** steeper than 1 in 12 (8.3%) is never used, for safety. If no route stays under it, you get the least-steep route, with where it goes over. From 1 in 20 (5%) up to 1 in 12 is allowed, but it's a warning: it counts as 3 times its length, so it lowers the score, and the plan says where it is.
- **Walking aid / limited energy:** steeper than 1 in 12 (8.3%), up or down, is a warning: it counts as twice its length (on top of the extra for going uphill) and the plan says where it is. The guide gives no separate figure for people walking, so this one is the team's choice.
- How much extra a warning costs (3 times, twice) is the team's starting value, not from the guide.
- Our slopes come from 30 m height data, and many are marked "not sure", so these are sensible lines to draw, not precise ones.
- **Source:** Department for Transport, *Inclusive Mobility* (2005 edition), section 3.2 "Gradients": "8 per cent (1 in 12) should be used as the absolute maximum" for wheelchair users, and 5 per cent (1 in 20) is preferred. https://assets.publishing.service.gov.uk/media/5a79554040f0b63d72fc4e31/inclusive-mobility.pdf

## How AI was used
- **In the app:** Gemini (`gemini-3.5-flash`) plans the day by calling two of our tools, run by our code: find venues, and score a plan (which routes it and scores it in code; at most 4 times, then Gemini must answer). Gemini only chooses venues and their order, passes on what you said about time (when you start, how long you want somewhere, a place you must reach by a time), and writes a short message, shown as "Written by Gemini (AI)". Every time on the page is worked out in code (`timing.py`), never by Gemini. Code rejects any answer that names a venue no tool returned, states a distance, slope, score or phone number, was cut off or isn't in the fixed shape (Gemini gets one retry, then the user gets an honest "couldn't make a plan I can check"); keeps a suggested "better plan" only if code scores it higher and not less sure; adds phone numbers and "not known" notes from our own data; and shows a trace of what Gemini did. When we can't help, the answer has a fixed shape: what we can't do, why, and the closest thing we can offer (a place not on our list, outside the area, live information, legal or medical questions); an unclear request gets one short question back. The accessibility score is worked out in code (`scoring.py`), never by Gemini or any other AI. Without a Gemini key, or when Gemini doesn't answer, the app shows a sample plan and says so. Tests use a fake Gemini, so they need no key. Gemini (`gemini-3.5-flash`) fills in each venue's accessibility checklist from all its photos together, in one call per venue, and draws a box round each problem (also live, when photos are added on the Places page: those checklists are labelled "not checked yet"); every answer says who set it. **The checklists were then checked by a second AI (Claude Code), not by a person:** it compared every answer with the photos and changed 23 that claimed more than the photos show (mostly a firm "yes" or "no" that became "can't tell"); each change is marked "ai_review", and each checklist is signed "Claude Code (AI review)". A check command lists any venue not yet checked. Venues with no usable photo stay "unknown" and say why, instead of being guessed. On the page, every AI-made part is labelled: Gemini's message ("Written by Gemini (AI)"), each problem box ("boxed by Gemini (AI)"), each checklist answer (Gemini, or changed by an AI review), and each checklist ("Checked by an AI review (Claude Code), not a person").
- **Building the app:** we used Claude Code (Anthropic) to help write and explain code. The team chose the features, checked the results and made the decisions.
