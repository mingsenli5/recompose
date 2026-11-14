"""The shape of what the front end sends (PlanRequest) and what it gets back (Plan).

frontend/src/services/plan/types.ts must match these.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

# The 4 access profiles from BRIEF.md.
Profile = Literal["wheelchair", "walking_limited_energy", "blind_low_vision", "sensory"]


class PlanRequest(BaseModel):
    profile: Profile
    # Spaces at either end are removed; empty text is refused (error 422).
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class Stop(BaseModel):
    name: str
    kind: str  # e.g. "cafe", "library", "station"
    lat: float
    lon: float
    arrive: str  # "HH:MM"


class Score(BaseModel):
    percent: int = Field(ge=0, le=100)  # how accessible the plan is for this profile
    sure_percent: int = Field(ge=0, le=100)  # how sure we are (unknowns lower this, not the score)
    reasons: list[str]


class Plan(BaseModel):
    profile: Profile
    request_text: str
    stops: list[Stop]
    route: list[tuple[float, float]]  # (lat, lon) points of the route line, in order
    score: Score


# ---- Feature 5: a route for one profile (POST /api/route, and Gemini's plan_route tool).

class RouteRequest(BaseModel):
    profile: Profile
    start: tuple[float, float]  # (lat, lon)
    end: tuple[float, float]


Grade = Literal["confirmed", "likely", "unknown"]  # ✅ / 🟡 / ⚪, decided in router/grading.py


class RoutePiece(BaseModel):
    line: list[tuple[float, float]]  # (lat, lon) points, in walking order
    length_m: float
    name: str  # street name, or e.g. "unnamed footway"
    grade: Grade
    notes: list[str]  # why it isn't confirmed (empty if it is)


class RouteSummary(BaseModel):
    """The short version, for Gemini and the score: no map line."""
    length_m: int
    shortest_length_m: int  # the ordinary shortest way between the same points, rules ignored
    flights_of_steps: int
    steepest_percent: float  # steepest piece that isn't steps
    within_slope_limit: bool  # False only for the least-steep fallback
    graded_m: dict[Grade, int]  # metres that are confirmed / likely / unknown
    reasons: list[str]  # what the route avoided and why, and what it cost
    warnings: list[str]  # what's still on the route, and what isn't known


class Route(BaseModel):
    profile: Profile
    start: tuple[float, float]  # the points the route really starts and ends at (lat, lon)
    end: tuple[float, float]
    summary: RouteSummary
    pieces: list[RoutePiece]

    def line(self) -> list[tuple[float, float]]:
        """The whole route as one line, for the map."""
        points = [self.start]
        for piece in self.pieces:
            points.extend(piece.line[1:])
        return points


# ---- Feature 6: venues (test-data/venues/venues.json, checked by the team) and facilities
# (benches and toilets from OpenStreetMap, backend/data/raw_facilities.json).

VenueType = Literal["cafe", "food", "attraction", "library", "shop", "station"]
Day = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
ClockTime = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-4]):[0-5]\d$")]  # "09:30"


class Entrance(BaseModel):
    lat: float
    lon: float
    note: str  # e.g. "step-free side door on Palace Green"


class Venue(BaseModel):
    id: str
    name: str
    type: VenueType
    lat: float
    lon: float
    entrance: Entrance | None = None  # the step-free entrance, where the team knows it
    opening_hours: dict[Day, tuple[ClockTime, ClockTime]] | None = None  # a missing day = closed; None = not known
    phone: str | None = None
    website: str | None = None
    osm: str
    checked_by: str | None = None  # None = still a draft from OpenStreetMap
    draft_notes: list[str] = []


class Facility(BaseModel):
    kind: Literal["bench", "picnic_table", "toilets"]
    osm: str
    lat: float
    lon: float
    name: str | None = None
    wheelchair: str | None = None  # toilets: "yes", "no", "limited", or None (not known)


class VenueNearby(BaseModel):
    venue: Venue
    distance_m: float


class FacilityNearby(BaseModel):
    facility: Facility
    distance_m: float


class NearRouteRequest(BaseModel):
    line: list[tuple[float, float]] = Field(min_length=1)  # the route line, (lat, lon) points
    within_m: float = Field(default=200, gt=0, le=2000)
    kind: Literal["bench", "picnic_table", "toilets"] | None = None  # None = all kinds
