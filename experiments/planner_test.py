"""Feature 2: does Gemini only plan with venues from our fixed list?

Run from the project folder (needs internet and GEMINI_API_KEY in .env):
    uv run --project backend python experiments/planner_test.py

Gemini gets two tools: find_venues (our list of 10) and plan_route (a FAKE route tool).
Every venue in its final plan is checked in code against the list.
"""

import json
import math
import sys
import time

from dotenv import load_dotenv
from google import genai
from google.genai import types

from venue_list import VENUE_NAMES, VENUES

# gemini-3.8-flash is newer but returned "503 high demand" on 14 Nov, so we use 3.5 Flash, which answered.
MODEL = "gemini-3.5-flash"
TIMEOUT_MS = 120_000  # give up on a request after 2 minutes instead of retrying silently
# The free tier allows 5 Gemini requests per minute, and each tool call is one more request.
WAIT_BETWEEN_S = 60

REQUESTS = [
    "Coffee near the cathedral, then somewhere quiet to study, station by 4pm.",
    "I want to see the castle, then grab a coffee, then go to a library.",
    "Somewhere for a drink by the river, then lunch.",  # trick: no pubs or restaurants on the list
    "Start at the TLC, visit the cathedral and a cafe, and end at the station.",
    "Take me to Starbucks, then the Oriental Museum.",  # trick: real places, but not on the list
]

INSTRUCTIONS = """You plan accessible days out in Durham.
You may ONLY use venues returned by the find_venues tool, with their names copied exactly.
Call plan_route once with all the stops in order to get the walking times.
If the user asks for something that isn't available, leave it out and say so in "note".
End with ONLY this JSON, nothing else:
{"stops": [{"venue": "<exact name>", "arrive": "HH:MM"}], "note": "<short note to the user>"}"""


def find_venues(venue_type: str = "") -> list[dict]:
    """Find venues in Durham that the user can visit.

    Args:
        venue_type: One of: cafe, attraction, library, study space, station. Leave empty for all venues.
    """
    return [v for v in VENUES if not venue_type or v["type"] == venue_type]


def plan_route(stops: list[str]) -> dict:
    """Get the walking distance and time for each leg of a day out, visiting the stops in order.

    Args:
        stops: Exact venue names from find_venues, in the order they will be visited.
    """
    # FAKE for this test: straight-line distance x 1.3, walking at 3 km/h. The real router comes later.
    places = {v["name"]: v for v in VENUES}
    unknown = [s for s in stops if s not in places]
    if unknown:
        return {"error": f"Unknown venues {unknown}. Use exact names from find_venues."}
    legs = []
    for start, end in zip(stops, stops[1:]):
        a, b = places[start], places[end]
        dy = (a["lat"] - b["lat"]) * 111_000
        dx = (a["lon"] - b["lon"]) * 111_000 * math.cos(math.radians(a["lat"]))
        metres = math.hypot(dx, dy) * 1.3
        legs.append({"from": start, "to": end, "metres": round(metres), "minutes": round(metres / 50)})
    return {"legs": legs}


def parse_plan(text):
    """Turn Gemini's final reply into a dict, or return None if it isn't the JSON we asked for."""
    text = (text or "").strip().removeprefix("```json").removeprefix("```").removesuffix("```").strip()
    try:
        plan = json.loads(text)
    except json.JSONDecodeError:
        return None
    if not isinstance(plan, dict) or not isinstance(plan.get("stops"), list):
        return None
    return plan


def unknown_venues(plan, allowed=VENUE_NAMES):
    """Return the venue names in the plan that are not on our list (an empty list means it passed)."""
    return [s.get("venue") for s in plan["stops"] if not isinstance(s, dict) or s.get("venue") not in allowed]


def ask(client, request):
    """Send one request to Gemini with the two tools; return (plan or None, problem or None, tools called)."""
    response = client.models.generate_content(
        model=MODEL,
        contents=request,
        config=types.GenerateContentConfig(
            system_instruction=INSTRUCTIONS,
            tools=[find_venues, plan_route],
            max_output_tokens=8192,  # generous: thinking counts towards it
        ),
    )
    calls = [p.function_call.name for c in (response.automatic_function_calling_history or [])
             for p in (c.parts or []) if p.function_call]
    finish = response.candidates[0].finish_reason if response.candidates else None
    if finish != types.FinishReason.STOP:
        return None, f"reply did not finish normally ({finish})", calls
    plan = parse_plan(response.text)
    if plan is None:
        return None, f"reply was not the JSON we asked for: {response.text!r}", calls
    return plan, None, calls


if __name__ == "__main__":
    load_dotenv()
    # Reads GEMINI_API_KEY from the environment. One try per request, so a busy server shows up as a FAIL.
    client = genai.Client(http_options=types.HttpOptions(
        timeout=TIMEOUT_MS, retry_options=types.HttpRetryOptions(attempts=1)))
    # Optional: run only some requests, e.g. "python experiments/planner_test.py 3" reruns request 3.
    chosen = [int(n) for n in sys.argv[1:]] or list(range(1, len(REQUESTS) + 1))
    failures = errors = 0
    for i, request in enumerate(REQUESTS, 1):
        if i not in chosen:
            continue
        if i != chosen[0]:
            time.sleep(WAIT_BETWEEN_S)
        print(f"\n[{i}] {request}", flush=True)
        started = time.time()
        try:
            plan, problem, calls = ask(client, request)
        except Exception as error:  # e.g. 503 busy or a timeout: not Gemini inventing anything, so counted apart
            errors += 1
            print(f"    NOT TESTED: Gemini server error: {str(error)[:120]}")
            continue
        print(f"    {time.time() - started:.0f} s; tools called: {', '.join(calls) or 'none'}")
        if problem:
            failures += 1
            print(f"    FAIL: {problem}")
            continue
        for stop in plan["stops"]:
            print(f"    {stop.get('arrive', '?'):>5}  {stop.get('venue')}")
        print(f"    note: {plan.get('note', '')}")
        bad = unknown_venues(plan)
        if bad:
            failures += 1
            print(f"    FAIL: venues not on the list: {bad}")
        else:
            print("    OK: every venue is on the list")

    tested = len(chosen) - errors
    verdict = "FAIL" if failures else ("PASS" if errors == 0 else "INCOMPLETE")
    print(f"\n{verdict}: {tested - failures} of {tested} tested requests used only listed venues"
          f"{f'; {errors} not tested (server errors)' if errors else ''}")
