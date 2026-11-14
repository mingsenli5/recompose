"""The shape of what the front end sends (PlanRequest) and what it gets back (Plan).

frontend/src/services/plan/types.ts must match these.
"""

from typing import Annotated, Literal

from pydantic import BaseModel, Field, StringConstraints

# Profiles 1-4 from BRIEF.md. Profiles 5-6 come later (feature 17).
Profile = Literal["powerchair", "manual_wheelchair", "walking_aid", "limited_energy"]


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
