"""Hands the plan route its planner, as a FastAPI dependency.

The planner asks Gemini (gemini_planner.py) when there's a key, and turns its result into a PlanAnswer.
Without a key, or when Gemini doesn't answer, it shows the FAKE sample plan (fake_plan.py) and says so.
Routes ask for the planner with Depends(get_planner), and the planner gets Gemini through
Depends(get_chat_maker), so tests can swap either for a fake (conftest.py switches Gemini off).
"""

import os
from collections.abc import Callable
from pathlib import Path
from typing import Annotated

import networkx as nx
from dotenv import load_dotenv
from fastapi import Depends

from backend.fake_plan import fake_planner
from backend.gemini_chat import GeminiChat, GeminiUnavailable
from backend.gemini_planner import Chat, PlannerResult, plan_with_gemini
from backend.plans import BuiltPlan, to_plan
from backend.router.network import get_network
from backend.schemas import PlanAnswer, Profile
from backend.timing import start_time, time_day
from backend.saved_answers import find_saved, get_saved_file, replay, saved_requests
from backend.venues import Places, get_places

Planner = Callable[..., PlanAnswer]  # (profile, request text, start (lat, lon), demo=False)

NO_KEY = "FAKE: there's no Gemini key here, so this is our sample plan: the same stops whatever you ask."
GEMINI_DOWN = ("Gemini isn't answering right now ({why}), so this is our sample plan: the same stops "
               "whatever you ask, not made from your request.")
SAVED_NOTE = ("Saved from Gemini's answer to this request on {date}{why}: Gemini wasn't asked just now. The routes, "
              "score and times are worked out now, by our code.")
DEMO_ONLY = "In demo mode, only the requests saved for the demo work (no Gemini). Try one of these: {texts}"


def get_chat_maker() -> Callable[[], Chat] | None:
    """How to start a conversation with Gemini, or None if there's no GEMINI_API_KEY (in .env)."""
    load_dotenv()
    return GeminiChat if os.environ.get("GEMINI_API_KEY") else None


def timed(plan: BuiltPlan, result: PlannerResult, profile: Profile, text: str):
    """The plan as the page gets it, with its times worked out in code (feature 22) from what the user said."""
    times = time_day(plan.legs, plan.venues, profile, start_time(result.start_time), result.stays, result.arrive_by)
    return to_plan(plan, profile, text, times, start_asked=result.start_time is not None)


def to_answer(result: PlannerResult, profile: Profile, text: str) -> PlanAnswer:
    """Gemini's checked result as the page gets it, with times worked out in code."""
    return PlanAnswer(
        kind=result.kind, message=result.message, message_by="code" if result.kind == "failed" else "gemini",
        plan=timed(result.plan, result, profile, text) if result.plan else None,
        alternatives=[timed(p, result, profile, text) for p in result.alternatives],
        dont_know=result.dont_know, offered=[v.name for v in result.offered], notes=result.notes,
        trace=result.trace)


def get_planner(network: Annotated[nx.MultiDiGraph, Depends(get_network)],
                places: Annotated[Places, Depends(get_places)],
                make_chat: Annotated[Callable[[], Chat] | None, Depends(get_chat_maker)],
                saved_file: Annotated[Path, Depends(get_saved_file)]) -> Planner:
    """Return the planner to use: Gemini if there's a key, otherwise the FAKE sample plan (said so). Feature 11:
    in demo mode, or when Gemini can't be reached, a request saved for the demo replays Gemini's saved answer."""

    def sample(profile: Profile, text: str, start: tuple[float, float], why: str) -> PlanAnswer:
        return PlanAnswer(kind="plan", message=why, message_by="code",
                          plan=fake_planner(network, places, profile, text, start))

    def from_saved(profile: Profile, text: str, start: tuple[float, float], why: str) -> PlanAnswer | None:
        """Gemini's saved answer to this request, replayed now (None if there's none, or it can't be replayed)."""
        saved = find_saved(saved_file, text, profile)
        result = replay(saved, network, places, profile, start) if saved else None
        if result is None:
            return None
        answer = to_answer(result, profile, text)
        note = SAVED_NOTE.format(date=saved["saved_on"], why=why)
        return answer.model_copy(update={"message_by": "gemini_saved", "notes": [note, *answer.notes]})

    def planner(profile: Profile, text: str, start: tuple[float, float], demo: bool = False) -> PlanAnswer:
        if demo:
            answer = from_saved(profile, text, start, " (demo mode)")
            return answer or PlanAnswer(kind="failed", message_by="code", message=DEMO_ONLY.format(
                texts="; ".join(f'"{t}"' for t in saved_requests(saved_file)) or "none saved yet"))
        if make_chat is None:
            return from_saved(profile, text, start, " (there's no Gemini key here)") or sample(profile, text, start, NO_KEY)
        try:
            result = plan_with_gemini(make_chat(), network, places, profile, text, start)
        except GeminiUnavailable as error:
            why = str(error)[:80]
            return (from_saved(profile, text, start, f" (Gemini isn't answering right now: {why})")
                    or sample(profile, text, start, GEMINI_DOWN.format(why=why)))
        return to_answer(result, profile, text)

    return planner
