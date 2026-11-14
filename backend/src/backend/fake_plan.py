"""FAKE: a hard-coded plan for the walking skeleton (feature 3).

Made up by hand: the stops, the times and the score. It's the same plan whatever the
user types. Feature 9 (Gemini planner) and feature 8 (scoring) replace them.
REAL since feature 5: the route line, from the router, for the user's profile.
"""

import networkx as nx

from backend.router.route import plan_route
from backend.schemas import Plan, Profile, Score, Stop

# FAKE: positions are roughly right for Durham, but the café is a stand-in, not a real venue.
STOPS = [
    Stop(name="Café near the cathedral (fake)", kind="cafe", lat=54.7745, lon=-1.5769, arrive="13:00"),
    Stop(name="Clayport Library", kind="library", lat=54.7792, lon=-1.5758, arrive="14:00"),
    Stop(name="Durham station", kind="station", lat=54.7799643, lon=-1.5819682, arrive="15:30"),
]

# FAKE: not calculated; the same for every profile until feature 8.
SCORE = Score(
    percent=45,
    sure_percent=60,
    reasons=[
        "The café has a step at the entrance (fake reason)",
        "Saddler Street is steep (fake reason)",
    ],
)


def route_between_stops(network: nx.MultiDiGraph, profile: Profile) -> list[tuple[float, float]]:
    """REAL: the router's route from each stop to the next, for this profile, joined into one line."""
    line = []
    for here, there in zip(STOPS, STOPS[1:]):
        leg = plan_route(network, profile, (here.lat, here.lon), (there.lat, there.lon)).line()
        line.extend(leg if not line else leg[1:])  # each leg starts where the last one ended
    return line


def fake_planner(network: nx.MultiDiGraph, profile: Profile, text: str) -> Plan:
    """Return the same hard-coded stops and score, with a real route for this profile."""
    route = route_between_stops(network, profile)
    return Plan(profile=profile, request_text=text, stops=STOPS, route=route, score=SCORE)
