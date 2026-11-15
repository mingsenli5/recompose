"""Feature 9: the two tools Gemini can call while planning. Our code runs them (not the Gemini library),
so every result is recorded and Gemini's final answer can be checked against them.

    find_venues(type, near_venue_id, within_m)   our checked venues (venues.json)
    score_plan(venue_ids)                        real routes + the real score (plans.build_plan)
"""

import networkx as nx

from backend.plans import build_plan
from backend.schemas import Profile
from backend.venues import Places, find_venues

SCORE_LIMIT = 4  # score_plan calls per request; then Gemini is told to answer (risk test: it kept trying)

# What Gemini is told about each tool (JSON schema, the format the Gemini API takes).
DECLARATIONS = [
    {
        "name": "find_venues",
        "description": "Find venues in Durham that we have checked. Returns id, name and type, and, if "
                       "near_venue_id is given, metres from that venue.",
        "parameters": {
            "type": "object",
            "properties": {
                "type": {"type": "string", "enum": ["cafe", "food", "attraction", "library", "shop", "station"],
                         "description": "Only this type; leave out for all types."},
                "near_venue_id": {"type": "string", "description": "Only venues near this venue (its id)."},
                "within_m": {"type": "integer", "description": "With near_venue_id: how near, in metres."},
            },
        },
    },
    {
        "name": "score_plan",
        "description": f"Route and score a day out from the user's start, visiting these venues in this order, "
                       f"for this user's profile "
                       f"(at most {SCORE_LIMIT} times). Returns the score (0-100, or null if not known), how sure "
                       f"we are, and the reasons.",
        "parameters": {
            "type": "object",
            "properties": {"venue_ids": {"type": "array", "items": {"type": "string"},
                                         "description": "Venue ids from find_venues, in visiting order."}},
            "required": ["venue_ids"],
        },
    },
]


class ToolBox:
    """Runs the tools for one request, remembering every venue id they returned and what was done."""

    def __init__(self, network: nx.MultiDiGraph, places: Places, profile: Profile,
                 start: tuple[float, float]):
        self.network, self.places, self.profile, self.start = network, places, profile, start
        self.by_id = {v.id: v for v in places.venues}
        self.seen_ids: set[str] = set()  # venue ids find_venues returned in this conversation
        self.scored = 0
        self.trace: list[str] = []  # what Gemini did, in plain words (shown to judges and users)

    @property
    def limit_reached(self) -> bool:
        """True once Gemini has scored the most plans allowed: then it must answer."""
        return self.scored >= SCORE_LIMIT

    def run(self, name: str, args: dict) -> dict:
        tool = {"find_venues": self.find_venues, "score_plan": self.score_plan}.get(name)
        if tool is None:
            return {"error": f"there is no tool called {name}"}
        try:
            return tool(**args)
        except TypeError as error:  # Gemini sent arguments the tool doesn't take
            return {"error": f"wrong arguments for {name}: {error}"}

    def find_venues(self, type: str | None = None, near_venue_id: str | None = None, within_m: int = 500) -> dict:
        if near_venue_id is not None:
            near = self.by_id.get(near_venue_id)
            if near is None:
                return {"error": f"unknown venue id {near_venue_id}; use ids from find_venues"}
            found = [{"id": v.id, "name": v.name, "type": v.type, "metres": round(d)}
                     for v, d in find_venues(self.places, (near.lat, near.lon), within_m, type)]
        else:
            found = [{"id": v.id, "name": v.name, "type": v.type}
                     for v in self.places.venues if type is None or v.type == type]
        self.seen_ids.update(v["id"] for v in found)
        where = f" within {within_m} m of {near_venue_id}" if near_venue_id else ""
        self.trace.append(f"find_venues({type or 'any type'}{where}): {len(found)} venues")
        return {"venues": found}

    def score_plan(self, venue_ids: list[str]) -> dict:
        if self.scored >= SCORE_LIMIT:
            return {"error": f"You have scored {SCORE_LIMIT} plans, the most allowed. "
                             "Give your final answer now, choosing from the plans you scored."}
        unknown = [i for i in venue_ids if i not in self.by_id]
        if unknown or not venue_ids:
            return {"error": f"unknown venue ids {unknown}; use ids from find_venues"}
        self.scored += 1
        venues = [self.by_id[i] for i in venue_ids]
        score = build_plan(self.network, self.places, self.profile, venues, self.start).score
        shown = "not known" if score.percent is None else f"{score.percent}%"
        self.trace.append(f"score_plan({' → '.join(['start'] + venue_ids)}): {shown}")
        return {"percent": score.percent, "sure_percent": score.sure_percent, "band": score.band,
                "reasons": score.reasons}
