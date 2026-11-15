"""Feature 9: Gemini plans the day by calling our tools; code checks every answer and does every sum.

Gemini only CHOOSES (which venues, in what order) and writes a short message. Code builds the routes and
the score (plans.build_plan), and rejects any answer that:
    - was cut off, or isn't in the fixed shape (GeminiAnswer);
    - names a venue id that no find_venues call returned in this conversation;
    - states a distance, slope, time taken or score (the app shows those, from code).
Gemini gets one retry, told exactly what was wrong; after that the user gets an honest failure.
"I don't know" answers have a fixed shape (what we can't do, why, the closest thing we can offer); a
live-information answer gets the venue's phone number from our data (Gemini may not write one), and a
question back must be one question. Better plans Gemini suggests (at most MAX_BETTER) are kept only if code scores them higher than the
plan, and not less sure (a plan isn't better just because we know less about it).

Gemini is passed in as a Chat, so tests use a fake with scripted replies (no key needed).
"""

import re
from dataclasses import dataclass, field
from typing import Literal, Protocol

import networkx as nx
from pydantic import BaseModel, Field, ValidationError

from backend.plans import BuiltPlan, build_plan
from backend.planner_tools import ToolBox
from backend.schemas import ClockTime, DontKnow, Profile, Venue
from backend.venues import Places, find_venues

MAX_ROUNDS = 6  # rounds of tool calls before we give up on a request
RETRIES = 1  # times Gemini is told what was wrong and asked again
MAX_BETTER = 2  # better plans shown at most

# Numbers Gemini must not state: distances, slopes, durations and scores (times of day like "4pm" are fine).
NUMBERS = re.compile(r"\d+(?:[.,]\d+)?\s*(?:%|percent|°|degrees?|km\b|m\b|metres?|meters?|minutes?|mins?\b)",
                     re.IGNORECASE)
PHONE = re.compile(r"\d[\d \-]{6,}\d")  # a phone number: code adds those, from our venue data

FAILED_MESSAGE = ("Sorry, I couldn't make a plan I can check. Please try asking in a different way, "
                  "or name the kind of places you'd like to visit.")


class Stay(BaseModel):
    """How long the user said they want at a venue (feature 22)."""
    venue_id: str
    minutes: int = Field(ge=0, le=480)


class ArriveBy(BaseModel):
    """A time the user said they must reach a venue by (feature 22), e.g. "station by 4" -> 16:00."""
    venue_id: str
    by: ClockTime  # "HH:MM", 24-hour


class GeminiAnswer(BaseModel):
    """The fixed shape of Gemini's final answer (given to Gemini as the reply's shape)."""
    kind: Literal["plan", "dont_know", "question"]
    # plan: the stops in visiting order; dont_know: checked venues offered instead, or the venues a
    # live-information question is about (code adds their phone numbers); question: empty
    venue_ids: list[str]
    message: str  # plan: a short note; question: the one question. No numbers about distance, slope, time taken or score
    alternatives: list[list[str]] = []  # up to 2 better plans' venue ids, if the plan scores low
    dont_know: DontKnow | None = None  # needed when kind is "dont_know"
    # Feature 22: only what the user said about time (code works out every time from these):
    start_time: ClockTime | None = None  # "HH:MM", 24-hour, if they said when they start; else code uses now
    stays: list[Stay] = []
    arrive_by: list[ArriveBy] = []


@dataclass(frozen=True)
class Reply:
    """One reply from Gemini, in our own words (so a fake is easy to write)."""
    tool_calls: list[tuple[str, dict]]  # [(tool name, arguments), ...]; empty when Gemini answers
    text: str | None  # the answer, when there are no tool calls
    finished: bool  # False if the reply was cut off (a cut-off reply looks like a normal one)


class Chat(Protocol):
    """A conversation with Gemini: send the user's text, or the results of the tools it asked for.
    must_answer=True: Gemini may not call any more tools, so its reply is its answer."""
    def send(self, text: str | None = None, tool_results: list[tuple[str, dict]] | None = None,
             must_answer: bool = False) -> Reply: ...


@dataclass
class PlannerResult:
    kind: Literal["plan", "dont_know", "question", "failed"]
    message: str
    plan: BuiltPlan | None = None
    dont_know: DontKnow | None = None
    offered: list[Venue] = field(default_factory=list)  # with dont_know: checked venues offered, or asked about
    alternatives: list[BuiltPlan] = field(default_factory=list)  # better plans, each checked higher by code
    notes: list[str] = field(default_factory=list)  # added by code, e.g. a stop we have no photo of
    trace: list[str] = field(default_factory=list)  # what Gemini did, in plain words
    start_time: str | None = None  # feature 22: what the user said about time, checked (see GeminiAnswer)
    stays: dict[str, int] = field(default_factory=dict)  # venue id -> minutes
    arrive_by: dict[str, str] = field(default_factory=dict)  # venue id -> "HH:MM"


class Rejected(Exception):
    def __init__(self, problem: str, can_retry: bool = True):
        super().__init__(problem)
        self.problem, self.can_retry = problem, can_retry


def get_answer(chat: Chat, reply: Reply, tools: ToolBox) -> GeminiAnswer:
    """Run the tools Gemini asks for until it answers; return the answer if it passes every check."""
    for _ in range(MAX_ROUNDS):
        if not reply.tool_calls:
            break
        results = [(name, tools.run(name, args)) for name, args in reply.tool_calls]
        if tools.limit_reached and not any("answer now" in t for t in tools.trace):
            tools.trace.append("Told Gemini to answer now: it has scored the most plans allowed")
        reply = chat.send(tool_results=results, must_answer=tools.limit_reached)
    if reply.tool_calls:  # checked after the last round too, so an answer then still counts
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
    timed = [t.venue_id for t in [*answer.stays, *answer.arrive_by]]
    not_in_plan = [i for i in timed if i not in answer.venue_ids]
    if not_in_plan:
        raise Rejected(f"stays or arrive_by name venues that aren't in the plan: {', '.join(not_in_plan)}")
    if answer.kind == "dont_know" and not (answer.dont_know and all(
            (answer.dont_know.cant.strip(), answer.dont_know.why.strip(), answer.dont_know.closest.strip()))):
        raise Rejected('an "I don\'t know" answer needs dont_know with cant, why and closest filled in')
    if answer.kind == "question" and answer.message.count("?") != 1:
        raise Rejected("a question back must be one short question")
    words = " ".join([answer.message] + ([answer.dont_know.cant, answer.dont_know.why, answer.dont_know.closest]
                                         if answer.dont_know else []))
    numbers = NUMBERS.findall(words)
    if numbers:
        raise Rejected(f"the answer states numbers ({', '.join(numbers)}); the app shows those")
    if PHONE.search(words):
        raise Rejected("the answer contains a phone number; the app adds phone numbers from our venue data")
    return answer


def plan_with_gemini(chat: Chat, network: nx.MultiDiGraph, places: Places, profile: Profile, text: str,
                     start: tuple[float, float]) -> PlannerResult:
    """Ask Gemini for a plan from the user's start (lat, lon), check it, and build it in code."""
    tools = ToolBox(network, places, profile, start)
    # Gemini can't use coordinates, so code names the venue nearest the start (an id from code, so allowed).
    nearest = find_venues(places, start, float("inf"))[0][0]
    tools.seen_ids.add(nearest.id)
    reply = chat.send(text=f"Profile: {profile}\nThe user starts near: {nearest.name} ({nearest.id})\n{text}")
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

    if answer.kind == "question":
        return PlannerResult(kind="question", message=answer.message, trace=tools.trace)
    if answer.kind == "dont_know":
        offered = [tools.by_id[i] for i in answer.venue_ids]
        notes = []
        if answer.dont_know.case == "live_information":
            notes = [f"Phone {v.name}: {v.phone}" if v.phone else f"We don't have a phone number for {v.name}"
                     for v in offered]
        return PlannerResult(kind="dont_know", message=answer.message, dont_know=answer.dont_know, offered=offered,
                             notes=notes, trace=tools.trace)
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
                         trace=tools.trace, start_time=answer.start_time,
                         stays={s.venue_id: s.minutes for s in answer.stays},
                         arrive_by={a.venue_id: a.by for a in answer.arrive_by})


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
