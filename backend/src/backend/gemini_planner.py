"""Feature 9: Gemini plans the day by calling our tools; code checks every answer and does every sum.

Gemini only CHOOSES (which venues, in what order) and writes a short message. Code builds the routes and
the score (plans.build_plan), and rejects any answer that:
    - was cut off, or isn't in the fixed shape (GeminiAnswer);
    - names a venue id that no find_venues call returned in this conversation;
    - states a distance, slope, time taken or score (the app shows those, from code).
Gemini gets one retry, told exactly what was wrong; after that the user gets an honest failure.
Better plans Gemini suggests (at most MAX_BETTER) are kept only if code scores them higher than the
plan, and not less sure (a plan isn't better just because we know less about it).

Gemini is passed in as a Chat, so tests use a fake with scripted replies (no key needed).
"""

import re
from dataclasses import dataclass, field
from typing import Literal, Protocol

import networkx as nx
from pydantic import BaseModel, ValidationError

from backend.plans import BuiltPlan, build_plan
from backend.planner_tools import ToolBox
from backend.schemas import Profile
from backend.venues import Places, find_venues

MAX_ROUNDS = 6  # rounds of tool calls before we give up on a request
RETRIES = 1  # times Gemini is told what was wrong and asked again
MAX_BETTER = 2  # better plans shown at most

# Numbers Gemini must not state: distances, slopes, durations and scores (times of day like "4pm" are fine).
NUMBERS = re.compile(r"\d+(?:[.,]\d+)?\s*(?:%|percent|°|degrees?|km\b|m\b|metres?|meters?|minutes?|mins?\b)",
                     re.IGNORECASE)

FAILED_MESSAGE = ("Sorry, I couldn't make a plan I can check. Please try asking in a different way, "
                  "or name the kind of places you'd like to visit.")


class GeminiAnswer(BaseModel):
    """The fixed shape of Gemini's final answer (given to Gemini as the reply's shape)."""
    kind: Literal["plan", "dont_know", "question"]
    venue_ids: list[str]  # the plan's stops in visiting order (empty unless kind is "plan")
    message: str  # short, plain words, no numbers about distance, slope, time taken or score
    alternatives: list[list[str]] = []  # up to 2 better plans' venue ids, if the plan scores low


@dataclass(frozen=True)
class Reply:
    """One reply from Gemini, in our own words (so a fake is easy to write)."""
    tool_calls: list[tuple[str, dict]]  # [(tool name, arguments), ...]; empty when Gemini answers
    text: str | None  # the answer, when there are no tool calls
    finished: bool  # False if the reply was cut off (a cut-off reply looks like a normal one)


class Chat(Protocol):
    """A conversation with Gemini: send the user's text, or the results of the tools it asked for."""
    def send(self, text: str | None = None, tool_results: list[tuple[str, dict]] | None = None) -> Reply: ...


@dataclass
class PlannerResult:
    kind: Literal["plan", "dont_know", "question", "failed"]
    message: str
    plan: BuiltPlan | None = None
    alternatives: list[BuiltPlan] = field(default_factory=list)  # better plans, each checked higher by code
    notes: list[str] = field(default_factory=list)  # added by code, e.g. a stop we have no photo of
    trace: list[str] = field(default_factory=list)  # what Gemini did, in plain words


class Rejected(Exception):
    def __init__(self, problem: str, can_retry: bool = True):
        super().__init__(problem)
        self.problem, self.can_retry = problem, can_retry


def get_answer(chat: Chat, reply: Reply, tools: ToolBox) -> GeminiAnswer:
    """Run the tools Gemini asks for until it answers; return the answer if it passes every check."""
    for _ in range(MAX_ROUNDS):
        if not reply.tool_calls:
            break
        reply = chat.send(tool_results=[(name, tools.run(name, args)) for name, args in reply.tool_calls])
    else:
        raise Rejected(f"still calling tools after {MAX_ROUNDS} rounds", can_retry=False)
    if not reply.finished:
        raise Rejected("the reply was cut off")
    try:
        answer = GeminiAnswer.model_validate_json(reply.text or "")
    except ValidationError:
        raise Rejected("the answer wasn't in the fixed shape") from None
    invented = [i for ids in [answer.venue_ids, *answer.alternatives] for i in ids if i not in tools.seen_ids]
    if invented:
        raise Rejected(f"venue ids not returned by find_venues: {', '.join(invented)}")
    if answer.kind == "plan" and not answer.venue_ids:
        raise Rejected("a plan needs at least one venue id")
    numbers = NUMBERS.findall(answer.message)
    if numbers:
        raise Rejected(f"the message states numbers ({', '.join(numbers)}); the app shows those")
    return answer


def plan_with_gemini(chat: Chat, network: nx.MultiDiGraph, places: Places, profile: Profile, text: str,
                     start: tuple[float, float] | None = None) -> PlannerResult:
    """Ask Gemini for a plan from the user's start (lat, lon), check it, and build it in code."""
    tools = ToolBox(network, places, profile, start)
    starting = ""
    if start:  # Gemini can't use coordinates, so code names the venue nearest the start (an id from code)
        nearest = find_venues(places, start, float("inf"))[0][0]
        tools.seen_ids.add(nearest.id)
        starting = f"The user starts near: {nearest.name} ({nearest.id})\n"
    reply = chat.send(text=f"Profile: {profile}\n{starting}{text}")
    for attempt in range(RETRIES + 1):
        try:
            answer = get_answer(chat, reply, tools)
            break
        except Rejected as rejected:
            tools.trace.append(f"Answer rejected: {rejected.problem}")
            if not rejected.can_retry or attempt == RETRIES:
                return PlannerResult(kind="failed", message=FAILED_MESSAGE, trace=tools.trace)
            reply = chat.send(text=f"Your answer was rejected: {rejected.problem}. Answer again in the fixed "
                                   "shape, using only venue ids from find_venues results, and with no numbers "
                                   "about distance, slope, time taken or score.")

    if answer.kind != "plan":
        return PlannerResult(kind=answer.kind, message=answer.message, trace=tools.trace)
    plan = build_plan(network, places, profile, [tools.by_id[i] for i in answer.venue_ids], start)
    notes = [f"{v.name} is not known: we have no photo of it to check" for v in plan.venues if v.checklist is None]
    alternatives = []
    for ids in answer.alternatives:
        if len(alternatives) == MAX_BETTER or not ids:
            break
        alternative = build_plan(network, places, profile, [tools.by_id[i] for i in ids], start)
        why_not = not_better(alternative, plan)
        if why_not:
            tools.trace.append(f"Dropped better plan {' → '.join(ids)}: {why_not}")
        else:
            alternatives.append(alternative)
    return PlannerResult(kind="plan", message=answer.message, plan=plan, alternatives=alternatives, notes=notes,
                         trace=tools.trace)


def not_better(alternative: BuiltPlan, plan: BuiltPlan) -> str | None:
    """Why a suggested plan isn't better than the plan, or None if it is: it must score higher (both
    known) and not be less sure, so it can't win just because we know less about it."""
    new, old = alternative.score, plan.score
    if new.percent is None or old.percent is None:
        return "its score or the plan's is not known, so they can't be compared"
    if new.percent <= old.percent:
        return f"{new.percent}% is not higher than {old.percent}%"
    if new.sure_percent < old.sure_percent:
        return f"higher, but less sure ({new.sure_percent}% sure, not {old.sure_percent}%)"
    return None
