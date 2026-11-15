"""POST /api/plan: the user's profile and request in, a day plan out."""

from typing import Annotated

import networkx as nx
from fastapi import APIRouter, Depends, HTTPException

from backend.planner import Planner, get_planner
from backend.plans import build_plan, to_plan
from backend.router.area import OUTSIDE_MESSAGE, covers
from backend.router.network import get_network
from backend.router.route import NoWayRound, street
from backend.easier import easier_options
from backend.schemas import (DirectRequest, EasierAnswer, EasierStop, EasierSwap, PlanAnswer, PlanRequest, RerouteAnswer,
                             RerouteRequest)
from backend.timing import DayTimes, start_time, time_day
from backend.venues import Places, get_places

router = APIRouter(prefix="/api")


@router.post("/plan")
def make_plan(request: PlanRequest, planner: Annotated[Planner, Depends(get_planner)],
              network: Annotated[nx.MultiDiGraph, Depends(get_network)]) -> PlanAnswer:
    """Ask the planner for a plan (or an honest "I don't know"). FastAPI has already checked the request's shape; a start
    outside the area we cover is refused politely (error 400, with the reason)."""
    if not covers(network, *request.start):
        raise HTTPException(400, OUTSIDE_MESSAGE)
    return planner(request.profile, request.text, request.start, demo=request.demo)


@router.post("/plan/reroute")
def reroute(request: RerouteRequest, network: Annotated[nx.MultiDiGraph, Depends(get_network)],
            places: Annotated[Places, Depends(get_places)]) -> RerouteAnswer:
    """Feature 13: the same day, re-routed round parts the user has blocked (e.g. roadworks), with the detour
    it costs against nothing blocked. Gemini isn't asked again. A block that leaves no way round is refused
    (error 409, saying which street)."""
    by_id = {v.id: v for v in places.venues}
    unknown = [i for i in request.venue_ids if i not in by_id]
    if unknown:
        raise HTTPException(400, f"Unknown venue ids: {', '.join(unknown)}")
    venues = [by_id[i] for i in request.venue_ids]
    names = blocked_names(network, request.blocked)
    try:
        blocked = build_plan(network, places, request.profile, venues, request.start, set(request.blocked), request.end)
    except NoWayRound:
        raise HTTPException(409, f"Blocking {', '.join(names)} leaves no way round for you. "
                                 "Unblock it, or choose different stops.") from None
    open_way = build_plan(network, places, request.profile, venues, request.start, end=request.end)

    def times(plan) -> DayTimes:
        return time_day(plan.legs, plan.venues, request.profile, start_time(request.start_time), request.stays,
                        request.arrive_by)

    new, old = times(blocked), times(open_way)
    plan = to_plan(blocked, request.profile, request.text, new, request.start_asked)
    moving = [sum(s.walk_minutes + s.rest_minutes for s in t.stops) for t in (new, old)]
    return RerouteAnswer(plan=plan, detour_m=plan.length_m - sum(leg.summary.length_m for leg in open_way.legs),
                         detour_minutes=moving[0] - moving[1], blocked=names)


def blocked_names(network: nx.MultiDiGraph, blocked: list[str]) -> list[str]:
    """The blocked parts' street names, each once, in plain words (e.g. "Saddler Street")."""
    points = {str(p): p for p in network.nodes}
    names = []
    for part in blocked:
        u, v = (points.get(p) for p in part.split("|"))
        if u is None or v is None or not network.has_edge(u, v):
            raise HTTPException(400, f"Unknown part of the route: {part}")
        name = street(next(iter(network[u][v].values())))
        if name not in names:
            names.append(name)
    return names


@router.post("/plan/easier")
def easier(request: RerouteRequest, network: Annotated[nx.MultiDiGraph, Depends(get_network)],
           places: Annotated[Places, Depends(get_places)]) -> EasierAnswer:
    """Easier options for the day as it is (with anything blocked): for each hard stop, a place of the same kind
    that makes the day easier, or an honest "no easier one". Worked out in code (easier.py); Gemini isn't asked."""
    by_id = {v.id: v for v in places.venues}
    unknown = [i for i in request.venue_ids if i not in by_id]
    if unknown:
        raise HTTPException(400, f"Unknown venue ids: {', '.join(unknown)}")
    blocked = set(request.blocked)
    try:
        built = build_plan(network, places, request.profile, [by_id[i] for i in request.venue_ids], request.start, blocked,
                           request.end)
    except NoWayRound:
        raise HTTPException(409, "What you blocked leaves no way round, so there's no day to find easier options for.") from None
    stops = []
    for option in easier_options(network, places, request.profile, built, blocked):
        swap = None
        if option.swap:
            new_id, old_id = option.swap.venue.id, option.venue.id
            stays = {(new_id if k == old_id else k): v for k, v in request.stays.items()}  # the same stay there
            times = time_day(option.swap.built.legs, option.swap.built.venues, request.profile,
                             start_time(request.start_time), stays, request.arrive_by)
            swap = EasierSwap(venue_id=new_id, name=option.swap.venue.name, metres=option.swap.metres,
                              further=option.swap.further, gains=option.swap.gains, note=option.swap.note,
                              plan=to_plan(option.swap.built, request.profile, request.text, times, request.start_asked))
        stops.append(EasierStop(venue_id=option.venue.id, name=option.venue.name, kind=option.kind,
                                message=option.message, why_hard=option.why_hard, why=option.why,
                                closest=option.closest, swap=swap))
    return EasierAnswer(stops=stops)


@router.post("/plan/direct")
def direct(request: DirectRequest, network: Annotated[nx.MultiDiGraph, Depends(get_network)],
           places: Annotated[Places, Depends(get_places)]) -> PlanAnswer:
    """Straight there from the first map ("Go here" on a place's pin, or "Go" to an end point), routed and scored
    by code like any plan; Gemini isn't asked. A start or end outside the area we cover is refused (error 400)."""
    if not covers(network, *request.start) or (request.end and not covers(network, *request.end)):
        raise HTTPException(400, OUTSIDE_MESSAGE)
    venues = []
    if request.venue_id:
        venue = next((v for v in places.venues if v.id == request.venue_id), None)
        if venue is None:
            raise HTTPException(400, f"Unknown venue id: {request.venue_id}")
        venues = [venue]
    built = build_plan(network, places, request.profile, venues, request.start, end=request.end)
    times = time_day(built.legs, built.venues, request.profile, start_time(request.start_time))
    where = venues[0].name if venues else "your end point"
    return PlanAnswer(kind="plan", message_by="code", plan=to_plan(built, request.profile, "", times),
                      message=f"The way from your start to {where}, worked out by our code (Gemini wasn't asked).")
