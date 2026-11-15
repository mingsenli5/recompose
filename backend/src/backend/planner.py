"""Hands the plan route its planner, as a FastAPI dependency.

The planner asks Gemini (gemini_planner.py) when there's a key, and turns its result into a PlanAnswer.
Without a key, or when Gemini doesn't answer, it shows the FAKE sample plan (fake_plan.py) and says so.
Routes ask for the planner with Depends(get_planner), and the planner gets Gemini through
Depends(get_chat_maker), so tests can swap either for a fake (conftest.py switches Gemini off).
"""

import os
from collections.abc import Callable
from typing import Annotated

import networkx as nx
from dotenv import load_dotenv
from fastapi import Depends

from backend.fake_plan import fake_planner
from backend.gemini_chat import GeminiChat, GeminiUnavailable
from backend.gemini_planner import Chat, PlannerResult, plan_with_gemini
from backend.plans import to_plan
from backend.router.network import get_network
from backend.schemas import PlanAnswer, Profile
from backend.venues import Places, get_places

Planner = Callable[[Profile, str, tuple[float, float]], PlanAnswer]  # (profile, request text, start (lat, lon))

NO_KEY = "FAKE: there's no Gemini key here, so this is our sample plan: the same stops whatever you ask."
GEMINI_DOWN = ("Gemini isn't answering right now ({why}), so this is our sample plan: the same stops "
               "whatever you ask, not made from your request.")


def get_chat_maker() -> Callable[[], Chat] | None:
    """How to start a conversation with Gemini, or None if there's no GEMINI_API_KEY (in .env)."""
    load_dotenv()
    return GeminiChat if os.environ.get("GEMINI_API_KEY") else None


def to_answer(result: PlannerResult, profile: Profile, text: str) -> PlanAnswer:
    """Gemini's checked result as the page gets it. Times aren't worked out yet (feature 22)."""
    return PlanAnswer(
        kind=result.kind, message=result.message, message_by="code" if result.kind == "failed" else "gemini",
        plan=to_plan(result.plan, profile, text) if result.plan else None,
        alternatives=[to_plan(p, profile, text) for p in result.alternatives],
        dont_know=result.dont_know, offered=[v.name for v in result.offered], notes=result.notes,
        trace=result.trace)


def get_planner(network: Annotated[nx.MultiDiGraph, Depends(get_network)],
                places: Annotated[Places, Depends(get_places)],
                make_chat: Annotated[Callable[[], Chat] | None, Depends(get_chat_maker)]) -> Planner:
    """Return the planner to use: Gemini if there's a key, otherwise the FAKE sample plan (said so)."""

    def sample(profile: Profile, text: str, start: tuple[float, float], why: str) -> PlanAnswer:
        return PlanAnswer(kind="plan", message=why, message_by="code",
                          plan=fake_planner(network, places, profile, text, start))

    def planner(profile: Profile, text: str, start: tuple[float, float]) -> PlanAnswer:
        if make_chat is None:
            return sample(profile, text, start, NO_KEY)
        try:
            result = plan_with_gemini(make_chat(), network, places, profile, text, start)
        except GeminiUnavailable as error:
            return sample(profile, text, start, GEMINI_DOWN.format(why=str(error)[:80]))
        return to_answer(result, profile, text)

    return planner
