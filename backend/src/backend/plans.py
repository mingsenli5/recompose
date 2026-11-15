"""Feature 9, step 2: build a plan from venues in visiting order: the route between each stop and the
next (router, feature 5) and the plan's score (scoring.py, feature 8).

This is the one place a plan is put together: the fake planner, Gemini's score_plan tool and the
"better plan" check all use it, so they can't disagree.
"""

from dataclasses import dataclass

import networkx as nx

from backend.expect import verdict, what_to_expect
from backend.router.route import plan_route
from backend.schemas import DayTiming, MapPiece, MapWarning, OrdinaryRoute, Plan, Profile, Route, Score, Stop, Venue
from backend.scoring import score_day, score_leg, score_plan, score_venue
from backend.timing import DAY_WORDS, WALK_M_PER_MIN, DayTimes, clock
from backend.venues import Places


@dataclass(frozen=True)
class BuiltPlan:
    venues: list[Venue]  # the stops, in visiting order
    legs: list[Route]  # start -> venues[0] -> venues[1] -> ... (-> end, if there's an end point)
    score: Score
    start: tuple[float, float]  # (lat, lon) where the user starts (feature 21)
    end: tuple[float, float] | None = None  # a plain end point after the last venue ("Go" on the first map)

    def line(self) -> list[tuple[float, float]]:
        """The whole day's route as one line (lat, lon), each leg starting where the last one ended."""
        line = []
        for leg in self.legs:
            line.extend(leg.line() if not line else leg.line()[1:])
        return line


def build_plan(network: nx.MultiDiGraph, places: Places, profile: Profile, venues: list[Venue],
               start: tuple[float, float], blocked: set[str] | None = None,
               end: tuple[float, float] | None = None) -> BuiltPlan:
    """Route from the start (lat, lon) through the venues in order for this profile, and score the plan.
    blocked: parts the user has blocked (feature 13); raises NoWayRound if a leg can't get round them.
    end: a plain end point (lat, lon) after the venues, e.g. "Go" to a point on the first map (no venue there)."""
    points = [start] + [(v.lat, v.lon) for v in venues] + ([end] if end else [])
    legs = [plan_route(network, profile, a, b, blocked) for a, b in zip(points, points[1:])]
    parts = []  # in the order of the day: leg, venue, leg, venue, ... (then the leg to the end point)
    for i, (leg, venue) in enumerate(zip(legs, venues), start=1):
        parts += [score_leg(leg, f"Leg {i}"), score_venue(venue, profile)]
    if end:
        parts.append(score_leg(legs[-1], f"Leg {len(legs)}"))
    day = score_day(legs, venues, places.facilities, profile)
    return BuiltPlan(venues=venues, legs=legs, score=score_plan(parts + ([day] if day else [])), start=start, end=end)


def to_plan(plan: BuiltPlan, profile: Profile, text: str, times: DayTimes | None = None,
            start_asked: bool = False) -> Plan:
    """The plan as the page gets it. times: the day's times from timing.py (feature 22), or None (not
    worked out); start_asked: the start time is one the user asked for (not now)."""
    stops = [Stop(venue_id=v.id, name=v.name, kind=v.type, lat=v.lat, lon=v.lon, arrive=None)
             for v in plan.venues]
    timing = None
    if times is not None:
        stops = [stop.model_copy(update=dict(arrive=clock(t.arrive), leave=clock(t.leave), stay_minutes=t.stay_minutes,
                                             walk_minutes=t.walk_minutes, rest_minutes=t.rest_minutes))
                 for stop, t in zip(stops, times.stops)]
        timing = DayTiming(start=clock(times.start), day=DAY_WORDS[times.start.weekday()], start_asked=start_asked,
                           problems=times.problems, arrive_by=times.arrive_by,
                           end_arrive=clock(times.end.arrive) if times.end else None,
                           end_walk_minutes=times.end.walk_minutes if times.end else None,
                           end_rest_minutes=times.end.rest_minutes if times.end else 0,
                           walk_m_per_min=WALK_M_PER_MIN[profile])
    pieces = [MapPiece(leg=i, line=p.line, edge=p.edge, length_m=p.length_m, name=p.name, grade=p.grade, notes=p.notes,
                       cannot_use=p.cannot_use, slope_percent=p.slope_percent, steepness=p.steepness,
                       slope_sure=p.slope_sure, surface_kind=p.surface_kind, busy_road=p.busy_road, details=p.details)
              for i, leg in enumerate(plan.legs, start=1) for p in leg.pieces]
    ordinary_line = []
    for leg in plan.legs:
        ordinary_line += leg.shortest_line if not ordinary_line else leg.shortest_line[1:]
    ordinary = OrdinaryRoute(line=ordinary_line, length_m=sum(leg.summary.shortest_length_m for leg in plan.legs),
                             flights_of_steps=sum(leg.summary.shortest_flights_of_steps for leg in plan.legs))
    points = [p for leg in plan.legs for p in leg.points]
    return Plan(profile=profile, request_text=text, start=plan.start, end_point=plan.end, stops=stops, route=plan.line(),
                route_pieces=pieces, points=points,
                warnings=warnings(pieces), ordinary_route=ordinary,
                length_m=sum(leg.summary.length_m for leg in plan.legs),
                flights_of_steps=sum(leg.summary.flights_of_steps for leg in plan.legs), score=plan.score,
                timing=timing, verdict=verdict(profile, pieces, plan.venues),
                expect=what_to_expect(profile, pieces, points, times))


def warnings(pieces: list[MapPiece]) -> list[MapWarning]:
    """One warning per street this profile can't use, at its steepest such piece, in the order of the day."""
    worst: dict[str, MapPiece] = {}
    for piece in pieces:
        if piece.cannot_use and (piece.name not in worst
                                 or abs(piece.slope_percent) > abs(worst[piece.name].slope_percent)):
            worst[piece.name] = piece
    return [MapWarning(lat=p.line[len(p.line) // 2][0], lon=p.line[len(p.line) // 2][1],
                       label=f"{name}: {p.cannot_use[0]}", slope_percent=p.slope_percent) for name, p in worst.items()]
