"""FAKE: a hard-coded plan for the walking skeleton (feature 3), until the Gemini planner (feature 9).

FAKE: which stops (the same three whatever the user types) and their arrival times (feature 22 works
those out). REAL: the stops are real venues from venues.json (since feature 8), the routes between
them come from the router for the user's profile (feature 5), and the score is worked out by
scoring.py (feature 8).
"""

import networkx as nx

from backend.router.route import plan_route
from backend.schemas import Plan, Profile, Route, Stop, Venue
from backend.scoring import score_day, score_leg, score_plan, score_venue
from backend.venues import Places

# FAKE: the same three stops for every request, roughly "coffee, then the library, station by 4".
STOP_IDS = ["vennels", "clayport-library", "durham-station"]
ARRIVE = ["13:00", "14:00", "15:30"]  # FAKE: made up, not calculated


def stop_venues(places: Places) -> list[Venue]:
    """The stops' venues, in order."""
    by_id = {v.id: v for v in places.venues}
    return [by_id[venue_id] for venue_id in STOP_IDS]


def legs_between(network: nx.MultiDiGraph, profile: Profile, venues: list[Venue]) -> list[Route]:
    """REAL: the router's route from each stop to the next, for this profile."""
    return [plan_route(network, profile, (a.lat, a.lon), (b.lat, b.lon)) for a, b in zip(venues, venues[1:])]


def fake_planner(network: nx.MultiDiGraph, places: Places, profile: Profile, text: str) -> Plan:
    """Return the same stops whatever the text, with real routes and a real score for this profile."""
    venues = stop_venues(places)
    legs = legs_between(network, profile, venues)

    parts = [score_venue(venues[0], profile)]  # in the order of the day: venue, leg, venue, leg, ...
    for i, (leg, venue) in enumerate(zip(legs, venues[1:]), start=1):
        parts += [score_leg(leg, f"Leg {i}"), score_venue(venue, profile)]
    day = score_day(legs, venues, places.facilities, profile)
    score = score_plan(parts + ([day] if day else []))

    line = []
    for leg in legs:
        line.extend(leg.line() if not line else leg.line()[1:])  # each leg starts where the last one ended
    stops = [Stop(name=v.name, kind=v.type, lat=v.lat, lon=v.lon, arrive=arrive) for v, arrive in zip(venues, ARRIVE)]
    return Plan(profile=profile, request_text=text, stops=stops, route=line, score=score)
