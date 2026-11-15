# Recompose

A day planner for disabled people in Durham. Set your needs once (wheelchair, walking aid, low vision, accessible toilets), say what you want to do in plain words, and get a step-free, low-slope route with each section graded ✅ confirmed / 🟡 likely / ⚪ unknown.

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
- **Venue photos:** the team's own (the TLC), and openly licensed photos from Wikimedia Commons and Geograph (CC BY-SA 2.0), found with their free APIs through httpx (which comes with FastAPI), each credited with its author, licence and date

## How AI was used
- **In the app:** Gemini will plan the day by calling our tools (find venues, plan a route, find facilities, score the plan). Every venue it names is checked against what the tools returned, and the accessibility score is worked out in code, not by Gemini. (The planner isn't built yet.) Gemini (`gemini-3.5-flash`) fills in each venue's accessibility checklist from all its photos together, in one call per venue, and draws a box round each problem; every answer says who set it. **The checklists were then checked by a second AI (Claude Code), not by a person:** it compared every answer with the photos and changed 20 that claimed more than the photos show (mostly a firm "yes" or "no" that became "can't tell"); each change is marked "ai_review", and each checklist is signed "Claude Code (AI review)". A check command lists any venue not yet checked. Venues with no usable photo stay "unknown" and say why, instead of being guessed.
- **Building the app:** we used Claude Code (Anthropic) to help write and explain code. The team chose the features, checked the results and made the decisions.
