"""POST /api/plan: the user's profile and request in, a day plan out."""

from typing import Annotated

import networkx as nx
from fastapi import APIRouter, Depends, HTTPException

from backend.planner import Planner, get_planner
from backend.plans import build_plan, to_plan
from backend.router.area import OUTSIDE_MESSAGE, covers
from backend.router.network import get_network
from backend.router.route import NoWayRound, street
from backend.schemas import PlanAnswer, PlanRequest, RerouteAnswer, RerouteRequest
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
    return planner(request.profile, request.text, request.start)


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
        blocked = build_plan(network, places, request.profile, venues, request.start, set(request.blocked))
    except NoWayRound:
        raise HTTPException(409, f"Blocking {', '.join(names)} leaves no way round for you. "
                                 "Unblock it, or choose different stops.") from None
    open_way = build_plan(network, places, request.profile, venues, request.start)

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
