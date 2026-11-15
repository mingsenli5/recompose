"""Feature 9, step 2: build a plan from venues in visiting order: the route between each stop and the
next (router, feature 5) and the plan's score (scoring.py, feature 8).

This is the one place a plan is put together: the fake planner, Gemini's score_plan tool and the
"better plan" check all use it, so they can't disagree.
"""

from dataclasses import dataclass

import networkx as nx

from backend.router.route import plan_route
from backend.schemas import Profile, Route, Score, Venue
from backend.scoring import score_day, score_leg, score_plan, score_venue
from backend.venues import Places


@dataclass(frozen=True)
class BuiltPlan:
    venues: list[Venue]  # the stops, in visiting order
    legs: list[Route]  # with a start: start -> venues[0] -> venues[1] ...; without: venues[0] -> venues[1] ...
    score: Score
    start: tuple[float, float] | None = None  # (lat, lon) where the user starts (feature 21)

    def line(self) -> list[tuple[float, float]]:
        """The whole day's route as one line (lat, lon), each leg starting where the last one ended."""
        line = []
        for leg in self.legs:
            line.extend(leg.line() if not line else leg.line()[1:])
        return line


def build_plan(network: nx.MultiDiGraph, places: Places, profile: Profile, venues: list[Venue],
               start: tuple[float, float] | None = None) -> BuiltPlan:
    """Route from the start (lat, lon) through the venues in order for this profile, and score the plan.
    Without a start, the day starts at the first venue (until the page sends a start: feature 21 step 3)."""
    points = ([start] if start else []) + [(v.lat, v.lon) for v in venues]
    legs = [plan_route(network, profile, a, b) for a, b in zip(points, points[1:])]
    # In the order of the day: (leg,) venue, leg, venue, ...
    parts = [] if start else [score_venue(venues[0], profile)]
    for i, (leg, venue) in enumerate(zip(legs, venues if start else venues[1:]), start=1):
        parts += [score_leg(leg, f"Leg {i}"), score_venue(venue, profile)]
    day = score_day(legs, venues, places.facilities, profile) if legs else None  # nothing builds up with no walk
    return BuiltPlan(venues=venues, legs=legs, score=score_plan(parts + ([day] if day else [])), start=start)
