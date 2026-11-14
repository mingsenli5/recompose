"""FAKE: a hard-coded plan for the walking skeleton (feature 3).

Everything here is made up by hand: the stops, the times, the route line and the score.
It's the same plan whatever the user types. Feature 9 (Gemini planner), feature 5
(router) and feature 8 (scoring) replace it with real results.
"""

from backend.schemas import Plan, Profile, Score, Stop

# FAKE: positions are roughly right for Durham, but the café is a stand-in, not a real venue.
STOPS = [
    Stop(name="Café near the cathedral (fake)", kind="cafe", lat=54.7745, lon=-1.5769, arrive="13:00"),
    Stop(name="Clayport Library", kind="library", lat=54.7792, lon=-1.5758, arrive="14:00"),
    Stop(name="Durham station", kind="station", lat=54.7799643, lon=-1.5819682, arrive="15:30"),
]

# FAKE: typed in by hand to roughly follow the streets; not from the router.
ROUTE = [
    (54.7745, -1.5769),  # café
    (54.7752, -1.5765),  # Owengate
    (54.7758, -1.5752),  # Saddler Street
    (54.7765, -1.5757),  # Market Place
    (54.7792, -1.5758),  # library
    (54.7766, -1.5781),  # Framwellgate Bridge
    (54.7778, -1.5800),  # North Road
    (54.7799643, -1.5819682),  # station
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


def fake_planner(profile: Profile, text: str) -> Plan:
    """Return the same hard-coded plan, with the user's profile and text attached."""
    return Plan(profile=profile, request_text=text, stops=STOPS, route=ROUTE, score=SCORE)
