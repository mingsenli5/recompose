"""FAKE: a hard-coded plan for the walking skeleton (feature 3), until the Gemini planner (feature 9).

FAKE: which stops (the same three whatever the user types). REAL: the stops are real venues from
venues.json (since feature 8), the routes and score come from plans.build_plan (the router and
scoring.py), and the times from timing.py (feature 22), starting now.
"""

import networkx as nx

from backend.plans import build_plan, to_plan
from backend.schemas import Plan, Profile, Venue
from backend.timing import start_time, time_day
from backend.venues import Places

# FAKE: the same three stops for every request, roughly "coffee, then the library, station by 4".
STOP_IDS = ["vennels", "clayport-library", "durham-station"]


def stop_venues(places: Places) -> list[Venue]:
    """The stops' venues, in order."""
    by_id = {v.id: v for v in places.venues}
    return [by_id[venue_id] for venue_id in STOP_IDS]


def fake_planner(network: nx.MultiDiGraph, places: Places, profile: Profile, text: str,
                 start: tuple[float, float]) -> Plan:
    """Return the same stops whatever the text, with real routes from the start and a real score for this profile."""
    plan = build_plan(network, places, profile, stop_venues(places), start)
    return to_plan(plan, profile, text, time_day(plan.legs, plan.venues, profile, start_time(None)))
