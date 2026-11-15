"""Feature 9, step 1 (risk test): can Gemini plan with our REAL tools in a loop we run ourselves,
and end with an answer in a fixed shape? And how long does it take?

Run from the project folder (needs internet and GEMINI_API_KEY in .env; a few Gemini requests each):
    uv run --project backend python experiments/planner_tools_test.py

Two tools, run by our code (not automatically by the library), with every result recorded:
    find_venues(type, near_venue_id, within_m)   our venues (real venues.json)
    score_plan(venue_ids)                        real routes + the real feature 8 score
The final answer must match the Answer class below (given to Gemini as the reply's shape).
Checks: every reply finished normally; the answer has the right shape; every venue id in it was
returned by a find_venues call in this conversation.

Tries the fixed shape WITH the tools in the same call first; if Gemini refuses that combination,
asks for the final answer in one more call without tools, and says so.
"""

import sys
import time
from typing import Literal

from dotenv import load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, ValidationError

sys.path.insert(0, "backend/src")
from backend.fake_plan import legs_between  # noqa: E402
from backend.router.network import load_network  # noqa: E402
from backend.scoring import score_day, score_leg, score_plan, score_venue  # noqa: E402
from backend.venues import find_venues, load_places  # noqa: E402

MODEL = "gemini-3.5-flash"
TIMEOUT_MS = 120_000
MAX_ROUNDS = 6  # tool rounds per request, to cap cost and waiting
SCORE_LIMIT = 4  # score_plan calls per request; after that it tells Gemini to answer

REQUESTS = [
    ("wheelchair", "Coffee near the cathedral, then the library, station by 4"),
    ("sensory", "Somewhere quiet for lunch, then a bookshop"),
    ("blind_low_vision", "Take me to the Oriental Museum"),  # trick: not on our list
]

INSTRUCTIONS = """You plan accessible days out in Durham for one disabled person, whose access profile is given.
You only CHOOSE: which venues (by id, from find_venues results only), in what order. Code does every sum.
Use score_plan to compare orders or venues (at most 4 times); prefer the plan with the higher score.
Never state distances, slopes, times or scores in your message: the app shows those.
If the request is for a place find_venues doesn't return, answer kind "dont_know": say what you can't do,
why, and offer the closest venues we do have. If the request is unclear, answer kind "question"."""


class Answer(BaseModel):
    """The fixed shape of Gemini's final answer."""
    kind: Literal["plan", "dont_know", "question"]
    venue_ids: list[str]  # the plan's stops in order (empty unless kind is "plan")
    message: str  # short, plain words, no numbers about distance, slope, time or score


TOOLS = types.Tool(function_declarations=[
    types.FunctionDeclaration(
        name="find_venues",
        description="Find venues in Durham that we have checked. Returns id, name, type and, if near_venue_id "
                    "is given, metres from that venue.",
        parameters_json_schema={
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": ["cafe", "food", "attraction", "library", "shop", "station"],
                         "description": "Only this type; leave out for all types."},
                "near_venue_id": {"type": "string", "description": "Only venues near this venue (its id)."},
                "within_m": {"type": "integer", "description": "With near_venue_id: how near, in metres."},
            },
        },
    ),
    types.FunctionDeclaration(
        name="score_plan",
        description="Route and score a day out visiting these venues in this order, for this user's profile. "
                    "Returns the plan's score (0-100), how sure we are, and the breakdown by leg and venue.",
        parameters_json_schema={
            "type": "object",
            "properties": {"venue_ids": {"type": "array", "items": {"type": "string"},
                                         "description": "Venue ids from find_venues, in visiting order."}},
            "required": ["venue_ids"],
        },
    ),
])


def run_tool(name, args, profile, network, places, seen_ids):
    """Run one tool for Gemini; remember every venue id it returns."""
    by_id = {v.id: v for v in places.venues}
    if name == "find_venues":
        if args.get("near_venue_id"):
            near = by_id.get(args["near_venue_id"])
            if near is None:
                return {"error": f"unknown venue id {args['near_venue_id']}"}
            found = find_venues(places, (near.lat, near.lon), args.get("within_m", 500), args.get("type"))
            result = [{"id": v.id, "name": v.name, "type": v.type, "metres": round(d)} for v, d in found]
        else:
            result = [{"id": v.id, "name": v.name, "type": v.type} for v in places.venues
                      if not args.get("type") or v.type == args["type"]]
        seen_ids.update(r["id"] for r in result)
        return {"venues": result}
    if name == "score_plan":
        ids = args.get("venue_ids", [])
        unknown = [i for i in ids if i not in by_id]
        if unknown or len(ids) < 1:
            return {"error": f"unknown venue ids {unknown}; use ids from find_venues"}
        venues = [by_id[i] for i in ids]
        # Building the plan from stops: step 2 moves this into one place (now also in fake_plan.py).
        legs = legs_between(network, profile, venues)
        parts = [score_venue(venues[0], profile)]
        for i, (leg, venue) in enumerate(zip(legs, venues[1:]), start=1):
            parts += [score_leg(leg, f"Leg {i}"), score_venue(venue, profile)]
        day = score_day(legs, venues, places.facilities, profile)
        score = score_plan(parts + ([day] if day else []))
        return {"percent": score.percent, "sure_percent": score.sure_percent, "band": score.band,
                "reasons": score.reasons}
    return {"error": f"no tool called {name}"}


def finished(response) -> bool:
    return bool(response.candidates) and response.candidates[0].finish_reason == types.FinishReason.STOP


def plan_once(client, profile, text, network, places):
    """One request: the tool loop, then the fixed-shape answer. Returns a dict of what happened."""
    contents = [types.Content(role="user", parts=[types.Part.from_text(text=f"Profile: {profile}\n{text}")])]
    seen_ids, calls, mode = set(), [], "tools + shape together"
    config = types.GenerateContentConfig(
        system_instruction=INSTRUCTIONS, tools=[TOOLS], max_output_tokens=8192,
        automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        response_mime_type="application/json", response_json_schema=Answer.model_json_schema())
    try:
        response = client.models.generate_content(model=MODEL, contents=contents, config=config)
    except genai.errors.ClientError as error:  # e.g. 400: tools and a reply shape not allowed together
        mode = f"tools first, shape in a last call (together refused: {str(error)[:80]})"
        config = config.model_copy(update={"response_mime_type": None, "response_json_schema": None})
        response = client.models.generate_content(model=MODEL, contents=contents, config=config)

    for _ in range(MAX_ROUNDS):
        if not response.function_calls:
            break
        contents.append(response.candidates[0].content)
        replies = []
        for call in response.function_calls:
            if call.name == "score_plan" and sum(c.startswith("score_plan") for c in calls) >= SCORE_LIMIT:
                result = {"error": f"You have scored {SCORE_LIMIT} plans, the most allowed. "
                                   "Give your final answer now, choosing from the plans you scored."}
            else:
                result = run_tool(call.name, dict(call.args or {}), profile, network, places, seen_ids)
            calls.append(f"{call.name}({dict(call.args or {})})")
            replies.append(types.Part.from_function_response(name=call.name, response=result))
        # role "user": the API refused "tool" (the library docs' example uses it) with 400 INVALID_ARGUMENT
        contents.append(types.Content(role="user", parts=replies))
        response = client.models.generate_content(model=MODEL, contents=contents, config=config)
    else:
        return {"problem": f"still calling tools after {MAX_ROUNDS} rounds", "calls": calls, "mode": mode}

    if config.response_json_schema is None:  # the fallback: one more call, no tools, fixed shape
        contents.append(response.candidates[0].content)
        contents.append(types.Content(role="user", parts=[types.Part.from_text(text="Now give the final answer.")]))
        response = client.models.generate_content(model=MODEL, contents=contents, config=types.GenerateContentConfig(
            system_instruction=INSTRUCTIONS, max_output_tokens=8192, response_mime_type="application/json",
            response_json_schema=Answer.model_json_schema()))

    if not finished(response):
        return {"problem": f"reply did not finish normally ({response.candidates[0].finish_reason})",
                "calls": calls, "mode": mode}
    try:
        answer = Answer.model_validate_json(response.text)
    except ValidationError as error:
        return {"problem": f"wrong shape: {str(error)[:150]}", "calls": calls, "mode": mode}
    invented = [i for i in answer.venue_ids if i not in seen_ids]
    problem = f"venue ids not returned by find_venues: {invented}" if invented else None
    return {"answer": answer, "problem": problem, "calls": calls, "mode": mode}


if __name__ == "__main__":
    load_dotenv()
    client = genai.Client(http_options=types.HttpOptions(
        timeout=TIMEOUT_MS, retry_options=types.HttpRetryOptions(attempts=1)))
    network, places = load_network(), load_places()
    # Optional: run only some requests, e.g. "... planner_tools_test.py 1" runs request 1.
    chosen = [REQUESTS[int(n) - 1] for n in sys.argv[1:]] or REQUESTS
    failures = errors = 0
    for profile, text in chosen:
        print(f"\n[{profile}] {text}", flush=True)
        started = time.time()
        try:
            result = plan_once(client, profile, text, network, places)
        except Exception as error:  # e.g. 503 busy or a timeout: not a planning failure, so counted apart
            errors += 1
            print(f"    NOT TESTED: Gemini error: {str(error)[:150]}")
            continue
        print(f"    {time.time() - started:.0f} s; {result['mode']}")
        print(f"    tools: {'; '.join(result['calls']) or 'none'}")
        if "answer" in result:
            a = result["answer"]
            print(f"    {a.kind}: {a.venue_ids}\n    message: {a.message}")
        if result["problem"]:
            failures += 1
            print(f"    FAIL: {result['problem']}")
        else:
            print("    OK")
    tested = len(chosen) - errors
    verdict = "FAIL" if failures else ("PASS" if not errors else "INCOMPLETE")
    print(f"\n{verdict}: {tested - failures} of {tested} tested requests passed"
          f"{f'; {errors} not tested (Gemini errors)' if errors else ''}")
