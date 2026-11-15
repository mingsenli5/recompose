"""Feature 11: save a real Gemini answer for a demo request, so demo mode can replay it with the network off.

Run from backend/ (needs internet and GEMINI_API_KEY in .env; one Gemini conversation per run):
    uv run python -m backend.demo_record wheelchair "Starting at 10: an hour for coffee near the cathedral, then the library, station by 4"

Plans from near the TLC (where the demo starts). Writes test-data/demo/saved_answers.json (replacing an answer
saved for the same request and profile). A failed answer isn't saved: run it again.
"""

import sys

from dotenv import load_dotenv

from backend.gemini_chat import GeminiChat
from backend.gemini_planner import plan_with_gemini
from backend.router.network import load_network
from backend.saved_answers import SAVED_FILE, save_answer
from backend.schemas import Profile
from backend.venues import load_places

DEMO_START = (54.767221, -1.5762218)  # by the TLC, where the demo starts

if __name__ == "__main__":
    if len(sys.argv) != 3 or sys.argv[1] not in Profile.__args__:
        sys.exit(f"Give a profile ({', '.join(Profile.__args__)}) and the request, in quotes.")
    profile, text = sys.argv[1], sys.argv[2]
    load_dotenv()  # GEMINI_API_KEY from .env
    result = plan_with_gemini(GeminiChat(), load_network(), load_places(), profile, text, DEMO_START)
    print(f"{result.kind}: {result.message}")
    print("  stops:", [v.name for v in result.plan.venues] if result.plan else "-")
    print("  better plans:", len(result.alternatives), "| times said:", result.start_time, result.stays, result.arrive_by)
    if result.kind == "failed":
        sys.exit("Not saved: Gemini's answer failed the checks. Run it again.")
    save_answer(SAVED_FILE, result, profile, text)
    print(f"Saved in {SAVED_FILE}")
