"""The shape of what the front end sends (PlanRequest) and what it gets back (Plan).

frontend/src/services/plan/types.ts must match these.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints, field_validator, model_validator

# The 4 access profiles from BRIEF.md.
Profile = Literal["wheelchair", "walking_limited_energy", "blind_low_vision", "sensory"]


ClockTime = Annotated[str, StringConstraints(pattern=r"^([01]\d|2[0-4]):[0-5]\d$")]  # "09:30"


class PlanRequest(BaseModel):
    profile: Profile
    # Spaces at either end are removed; empty text is refused (error 422).
    text: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]
    start: tuple[float, float]  # (lat, lon): the user's location or a tap on the map (feature 21)
    demo: bool = False  # feature 11: use the answers saved for the demo (no Gemini, works with the network off)


class Stop(BaseModel):
    venue_id: str  # feature 10: which venue, so the page can open its details
    name: str
    kind: str  # e.g. "cafe", "library", "station"
    lat: float
    lon: float
    arrive: str | None  # "HH:MM", an estimate worked out in code (timing.py); None = not worked out
    leave: str | None = None  # "HH:MM", after the stay
    stay_minutes: int | None = None
    walk_minutes: int | None = None  # the walk from the last place (or the start), rests not included
    rest_minutes: int = 0  # rests on that walk (walking aid / limited energy)


Band = Literal["good", "some", "poor"]  # the score in words, decided only by scoring.band()


class TimeProblem(BaseModel):
    """Feature 22: something wrong with the day's times, found by code (timing.py), with a fix where there is one."""
    kind: Literal["deadline", "closed", "hours_unknown"]
    venue_id: str
    message: str  # e.g. "You'd reach Durham station at 16:20, 20 min after 16:00."
    fix: str | None = None  # e.g. "Start by 13:40, or spend 20 min less at Vennels."


class DayTiming(BaseModel):
    """Feature 22: when the day starts, and what's wrong with its times (empty if nothing)."""
    start: str  # "HH:MM"
    day: str  # e.g. "Monday"
    start_asked: bool  # True: the time the user asked for; False: now (they didn't say)
    arrive_by: dict[str, ClockTime] = {}  # venue id -> "HH:MM" the user must reach it by (sent back to re-route)
    problems: list[TimeProblem]
    end_arrive: str | None = None  # "HH:MM" at the plain end point, if the trip has one
    end_walk_minutes: int | None = None
    end_rest_minutes: int = 0
    walk_m_per_min: int = 0  # the profile's walking speed on the flat (timing.py), for the page's demo walk clock


class ScorePart(BaseModel):
    """Feature 8: the score of one part of the day (a leg, a venue, or the whole-day checks), from scoring.py."""
    kind: Literal["leg", "venue", "day"]
    name: str
    percent: int | None = Field(ge=0, le=100)  # None = not known (no data), never counted as good or bad
    sure_percent: int = Field(ge=0, le=100)
    reasons: list[str]
    band: Band | None  # None when not known
    venue_id: str | None = None  # feature 10: the venue, for a venue part; None for a leg or the whole day


class Score(BaseModel):
    percent: int | None = Field(ge=0, le=100)  # how accessible the plan is for this profile; None = not known
    sure_percent: int = Field(ge=0, le=100)  # how sure we are (unknowns lower this, not the score)
    reasons: list[str]
    band: Band | None  # the front end shows this; it never works out its own cut-offs. None = not known
    parts: list[ScorePart] = []  # feature 8: the breakdown, in the order of the day (empty in the fake plan)


class Plan(BaseModel):
    profile: Profile
    request_text: str
    start: tuple[float, float]  # (lat, lon) where the day starts
    stops: list[Stop]
    route: list[tuple[float, float]]  # (lat, lon) points of the route line, in order
    route_pieces: list["MapPiece"]  # feature 10: the same route, piece by piece, to colour it by grade
    points: list["MapPoint"]  # crossings, kerbs and barriers on the route
    warnings: list["MapWarning"]  # one per street this profile can't use
    ordinary_route: "OrdinaryRoute"  # the ordinary shortest way, to compare on the map
    length_m: int  # this route's whole length, to compare with the ordinary way
    flights_of_steps: int
    score: Score
    timing: DayTiming | None = None  # feature 22; None = times not worked out
    end_point: tuple[float, float] | None = None  # a plain end point after the stops ("Go" on the first map)
    verdict: "Verdict | None" = None  # can you manage this day on your own? (expect.py)
    expect: list["Fact"] = []  # what to expect on the way, in plain facts (expect.py)


class RerouteRequest(BaseModel):
    """Feature 13: the same day, re-routed round parts the user has blocked (e.g. roadworks). Gemini isn't
    asked again: the stops, start time, stays and deadlines are the plan's own, sent back by the page."""
    profile: Profile
    text: str
    start: tuple[float, float]
    venue_ids: list[str] = []
    end: tuple[float, float] | None = None  # a plain end point after the venues ("Go" on the first map)
    blocked: list[str]  # edge ids ("u|v") from the plan's route pieces
    start_time: ClockTime
    start_asked: bool
    stays: dict[str, Annotated[int, Field(ge=0, le=480)]] = {}
    arrive_by: dict[str, ClockTime] = {}

    @model_validator(mode="after")
    def somewhere_to_go(self):
        if not self.venue_ids and self.end is None:
            raise ValueError("give at least one venue id, or an end point")
        return self


class DirectRequest(BaseModel):
    """Straight there from the first map, worked out by code (Gemini isn't asked): to a place ("Go here" on its
    pin) or to a plain end point ("Go"). Exactly one of venue_id and end."""
    profile: Profile
    start: tuple[float, float]
    venue_id: str | None = None
    end: tuple[float, float] | None = None
    start_time: ClockTime | None = None  # None: now

    @model_validator(mode="after")
    def one_destination(self):
        if (self.venue_id is None) == (self.end is None):
            raise ValueError("give exactly one of venue_id (a place) and end (a point on the map)")
        return self


class RerouteAnswer(BaseModel):
    plan: "Plan"
    detour_m: int  # how much longer than with nothing blocked
    detour_minutes: int  # how much longer on the move (walking and rests)
    blocked: list[str]  # the blocked parts' street names, in plain words


class EasierSwap(BaseModel):
    """An easier place of the same kind, and the whole day with it instead (easier.py)."""
    venue_id: str
    name: str
    metres: int  # from the original stop
    further: bool  # nothing nearby was easier, so this is further away
    gains: list[str]  # e.g. "This part of your day: 18% → 64%", "230 m less over 1 in 12 (8.3%)"
    note: str | None = None  # e.g. "The whole day stays at 5%: another part of it is harder."
    plan: "Plan"


class EasierStop(BaseModel):
    """One stop of the day: an easier place ("swap"), an honest "none", already easy ("fine"), or never
    swapped ("kept": the station)."""
    venue_id: str
    name: str
    kind: Literal["swap", "none", "fine", "kept"]
    message: str
    why_hard: list[str] = []
    why: str | None = None  # with "none": why nothing is easier
    closest: str | None = None  # with "none": the closest thing we can offer
    swap: EasierSwap | None = None


class EasierAnswer(BaseModel):
    stops: list[EasierStop]


class Verdict(BaseModel):
    """Can you manage this day on your own? Decided by code (expect.py) from what's on the route and at the venues."""
    level: Literal["alone", "with_help"]
    headline: str  # "Manageable on your own" / "Manageable with help"
    why: list[str]  # plain sentences, e.g. where help is needed, and what we haven't checked


class Fact(BaseModel):
    """One line of "What to expect", e.g. label "Steepest part", value "Station Approach, 11.1%"."""
    label: str
    value: str


class DontKnow(BaseModel):
    """The fixed shape of "I don't know" (BRIEF.md): what we can't do, why, and the closest thing we can offer."""
    case: Literal["not_on_our_list", "outside_area", "live_information", "legal_or_medical"]
    cant: str
    why: str
    closest: str


class PlanAnswer(BaseModel):
    """Feature 9: what POST /api/plan answers: a plan, "I don't know", a question back, or an honest failure."""
    kind: Literal["plan", "dont_know", "question", "failed"]
    message: str
    # who wrote the message: Gemini (AI) now, Gemini earlier (saved for the demo, feature 11), or our code
    message_by: Literal["gemini", "gemini_saved", "code"]
    plan: Plan | None = None
    alternatives: list[Plan] = []  # better plans, each scored higher by code (and not less sure)
    dont_know: DontKnow | None = None
    offered: list[str] = []  # with dont_know: names of checked venues offered instead, or asked about
    notes: list[str] = []  # added by code, e.g. a phone number from our data, a stop we have no photo of
    trace: list[str] = []  # what Gemini did, in plain words


# ---- Feature 5: a route for one profile (POST /api/route, and Gemini's plan_route tool).

class RouteRequest(BaseModel):
    profile: Profile
    start: tuple[float, float]  # (lat, lon)
    end: tuple[float, float]


Grade = Literal["confirmed", "likely", "unknown"]  # ✅ / 🟡 / ⚪, decided in router/grading.py
# Feature 10, for the map, all decided in router/map_details.py:
Steepness = Literal["level", "gentle", "steep", "very_steep", "steps"]
SurfaceKind = Literal["paved", "cobbles", "soft", "not_mapped"]


class MapPoint(BaseModel):
    """A crossing, kerb or barrier on the route, in words."""
    kind: Literal["crossing", "kerb", "barrier"]
    lat: float
    lon: float
    label: str  # e.g. "Crossing that beeps or vibrates · tactile paving"
    level: Literal["ok", "care", "unknown"]


class MapWarning(BaseModel):
    """A place on the route this profile can't use, with a label always shown on the map."""
    lat: float
    lon: float
    label: str  # e.g. "Saddler Street: slope over 1 in 12 (10%)"
    slope_percent: float  # how steep it is there (+ uphill this way), so the map can label the worst first


class OrdinaryRoute(BaseModel):
    """The ordinary shortest way between the same points, rules ignored (what a normal map app would take)."""
    line: list[tuple[float, float]]  # (lat, lon), the whole day
    length_m: int
    flights_of_steps: int


class RoutePiece(BaseModel):
    line: list[tuple[float, float]]  # (lat, lon) points, in walking order
    edge: str = ""  # which bit of path it is ("u|v", the network's point ids), so the user can block it (feature 13)
    length_m: float
    name: str  # street name, or e.g. "unnamed footway"
    grade: Grade
    notes: list[str]  # why it isn't confirmed (empty if it is)
    # For the score (feature 8), from the same rules the router uses (router/profiles.py):
    slope_percent: float  # + is uphill in the walking direction
    # Feature 10, for the map (router/map_details.py):
    steepness: Steepness
    slope_sure: bool
    surface_kind: SurfaceKind
    busy_road: Literal["very_close", "close"] | None
    details: list[str]  # plain words for the piece's tap box, e.g. "Cobbles", "Nearest bench 40 m away"
    extra_m: float  # extra metres for anything hard here, for this profile (0 = nothing hard)
    cannot_use: list[str]  # what this profile can't use here, e.g. "slope over 1 in 12 (10%)"
                           # (only ever on the least-steep fallback route)


class MapPiece(BaseModel):
    """Feature 10: one piece of a plan's route, for the map. The grade comes from router/grading.py."""
    leg: int  # which leg of the day (1 = from the start to the first stop), as in the score's "Leg 1"
    line: list[tuple[float, float]]  # (lat, lon) points, in walking order
    edge: str = ""  # which bit of path it is ("u|v"), to block it (feature 13)
    length_m: float = 0.0
    name: str
    grade: Grade
    notes: list[str]  # why it isn't confirmed (empty if it is)
    cannot_use: list[str]  # what this profile can't use here (only on the least-steep fallback route)
    slope_percent: float  # + is uphill in the walking direction
    steepness: Steepness
    slope_sure: bool
    surface_kind: SurfaceKind
    busy_road: Literal["very_close", "close"] | None
    details: list[str]


class RouteSummary(BaseModel):
    """The short version, for Gemini and the score: no map line."""
    length_m: int
    shortest_length_m: int  # the ordinary shortest way between the same points, rules ignored
    shortest_flights_of_steps: int  # flights of steps on that ordinary shortest way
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
    points: list[MapPoint]  # crossings, kerbs and barriers on the route, for the map (feature 10)
    shortest_line: list[tuple[float, float]]  # the ordinary shortest way, for the map (feature 10)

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


class Entrance(BaseModel):
    lat: float
    lon: float
    note: str  # e.g. "step-free side door on Palace Green"


# ---- Feature 7: each venue's photos and accessibility checklist, saved in its own folder:
#   test-data/venues/<id>/photos.json      credit for each photo (author, licence, date, link)
#   test-data/venues/<id>/checklist.json   Gemini's answers and problem boxes, then the team's check

class VenuePhoto(BaseModel):
    file: str  # the photo's file name, in the venue's folder
    author: str  # e.g. "Recompose team", or the Commons author
    licence: str  # e.g. "CC BY-SA 2.0", or "Own photo"
    licence_url: str | None = None
    date: str  # when it was taken, as precisely as known: "2014", "2014-05" or "2014-05-21"
    source_url: str | None = None  # the Commons page; None for the team's own photos


# The fixed checklist: the same items for every venue. Which items matter to which profile is
# decided by the score (feature 8), not here.
ChecklistItem = Literal[
    # Getting in and around
    "step_free_entrance", "wide_doorway", "easy_door", "ramp_or_lift", "level_floor", "handrails",
    # Inside
    "accessible_toilet", "seating", "seats_with_armrests", "lowered_counter",
    # Vision
    "good_lighting", "good_contrast", "clear_signs", "tactile_or_braille_signs", "tactile_paving",
    # Noise (a photo can only show clues, so usually "cant_tell")
    "quiet",
]
CHECKLIST_ITEMS: tuple[str, ...] = ChecklistItem.__args__

# yes = clearly fine; no = clearly a problem; cant_tell = shown, but a photo can't prove it
# (e.g. Braille, how heavy a door is, lighting with the lights off); not_shown = no photo shows it.
Answer = Literal["yes", "no", "cant_tell", "not_shown"]
# "ai" = Gemini filled it; "ai_review" = a second AI (Claude Code) changed it while checking;
# "team" = a person set or changed it while checking.
FilledBy = Literal["ai", "ai_review", "team"]
AI_REVIEWER = "Claude Code (AI review)"  # checked_by when the check was an AI review, not a person


class ChecklistAnswer(BaseModel):
    answer: Answer
    reason: str
    photos: list[str] = []  # the photo files that show it
    by: FilledBy = "ai"


class Problem(BaseModel):
    """Something wrong, with a box round it on one photo."""
    photo: str  # the photo file
    label: str  # e.g. "Step at the entrance"
    affects: list[Profile]
    # [top, left, bottom, right], each 0-1000 of the photo's height or width (Gemini's own format)
    box: tuple[int, int, int, int]
    by: FilledBy = "ai"

    @field_validator("box")
    @classmethod
    def box_is_on_the_photo(cls, box):
        top, left, bottom, right = box
        if not all(0 <= n <= 1000 for n in box) or top >= bottom or left >= right:
            raise ValueError(f"box {list(box)} is not [top, left, bottom, right] within 0-1000")
        return box


class Checklist(BaseModel):
    answers: dict[ChecklistItem, ChecklistAnswer]
    problems: list[Problem] = []
    model: str  # which Gemini filled it, e.g. "gemini-3.5-flash"
    checked_by: str | None = None  # None = not checked yet; AI_REVIEWER = checked by an AI, not a person

    @field_validator("answers")
    @classmethod
    def every_item_is_answered(cls, answers):
        missing = [item for item in CHECKLIST_ITEMS if item not in answers]
        if missing:
            raise ValueError(f"checklist items missing: {', '.join(missing)}")
        return answers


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
    # Feature 7: read from the venue's own folder by venues.py, not written in venues.json.
    photos: list[VenuePhoto] = []
    checklist: Checklist | None = None  # None = not filled yet (every item counts as unknown)
    no_photo_reason: str | None = None  # why there's no photo (the venue stays unknown, ⚪), from no_photo.txt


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


# ---- Feature 18: the Places page (add a venue, add photos, delete, reset to the defaults)

class NewVenue(BaseModel):
    name: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=80)]
    type: VenueType
    lat: float
    lon: float


class PhotoCheck(BaseModel):
    """The venue after its photos were added or checked again, and whether Gemini filled its checklist."""
    venue: Venue
    # backup: Gemini failed on the TLC demo photos, so its earlier result; no_photos: the last photo was deleted
    gemini: Literal["done", "failed", "backup", "no_photos"]
    message: str  # e.g. "Gemini boxed 2 problems" or why it failed (the photos are kept either way)
