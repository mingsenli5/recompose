"""Feature 9, step 2: build a plan from venues in visiting order: the route between each stop and the
next (router, feature 5) and the plan's score (scoring.py, feature 8).

This is the one place a plan is put together: the fake planner, Gemini's score_plan tool and the
"better plan" check all use it, so they can't disagree.
"""

from dataclasses import dataclass

import networkx as nx

from backend.router.route import plan_route
from backend.schemas import MapPiece, Plan, Profile, Route, Score, Stop, Venue
from backend.scoring import score_day, score_leg, score_plan, score_venue
from backend.venues import Places


@dataclass(frozen=True)
class BuiltPlan:
    venues: list[Venue]  # the stops, in visiting order
    legs: list[Route]  # start -> venues[0] -> venues[1] -> ...
    score: Score
    start: tuple[float, float]  # (lat, lon) where the user starts (feature 21)

    def line(self) -> list[tuple[float, float]]:
        """The whole day's route as one line (lat, lon), each leg starting where the last one ended."""
        line = []
        for leg in self.legs:
            line.extend(leg.line() if not line else leg.line()[1:])
        return line


def build_plan(network: nx.MultiDiGraph, places: Places, profile: Profile, venues: list[Venue],
               start: tuple[float, float]) -> BuiltPlan:
    """Route from the start (lat, lon) through the venues in order for this profile, and score the plan."""
    points = [start] + [(v.lat, v.lon) for v in venues]
    legs = [plan_route(network, profile, a, b) for a, b in zip(points, points[1:])]
    parts = []  # in the order of the day: leg, venue, leg, venue, ...
    for i, (leg, venue) in enumerate(zip(legs, venues), start=1):
        parts += [score_leg(leg, f"Leg {i}"), score_venue(venue, profile)]
    day = score_day(legs, venues, places.facilities, profile)
    return BuiltPlan(venues=venues, legs=legs, score=score_plan(parts + ([day] if day else [])), start=start)


def to_plan(plan: BuiltPlan, profile: Profile, text: str, arrive: list[str] | None = None) -> Plan:
    """The plan as the page gets it. arrive: a time for each stop, or None (not worked out yet: feature 22)."""
    times = arrive or [None] * len(plan.venues)
    stops = [Stop(venue_id=v.id, name=v.name, kind=v.type, lat=v.lat, lon=v.lon, arrive=t)
             for v, t in zip(plan.venues, times)]
    pieces = [MapPiece(leg=i, line=p.line, name=p.name, grade=p.grade, notes=p.notes,
                       cannot_use=p.cannot_use)
              for i, leg in enumerate(plan.legs, start=1) for p in leg.pieces]
    return Plan(profile=profile, request_text=text, start=plan.start, stops=stops, route=plan.line(),
                route_pieces=pieces, score=plan.score)
