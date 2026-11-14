# Recompose

A day planner for disabled people in Durham. Set your needs once (wheelchair, walking aid, low vision, accessible toilets), say what you want to do in plain words, and get a step-free, low-slope route with each section graded ✅ confirmed / 🟡 likely / ⚪ unknown.

Built at DurHack 2026. The full plan is in [BRIEF.md](BRIEF.md).

## Built with
- **Back end:** Python, FastAPI, uv
- **Routing:** OSMnx (downloads OpenStreetMap paths), NetworkX (finds routes)
- **AI:** Google Gemini API (`google-genai`)
- **Database:** MongoDB Atlas (`pymongo`)
- **Other Python:** NumPy, OpenCV, python-dotenv
- **Front end:** React, TypeScript, Vite, TanStack Query
- **Map data:** © OpenStreetMap contributors (ODbL)

## How AI was used
- **In the app:** Gemini will plan the day by calling our tools (find places, plan a route, find facilities). Every place it names is checked against what the tools returned. (Not built yet.)
- **Building the app:** we used Claude Code (Anthropic) to help write and explain code. The team chose the features, checked the results and made the decisions.
