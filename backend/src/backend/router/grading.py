"""Feature 5, step 3: how sure we are about each piece of a route, for one profile.

    confirmed  ✅  every fact this profile needs is mapped (and the rules in profiles.py say OK)
    likely     🟡  something is guessed, e.g. a slope we can't measure well, or a road's
                   surface missing when roads are nearly always tarmac
    unknown    ⚪  the main fact is missing, e.g. a crossing with no tags at all for a blind user

This is the only place grading is decided: the route, the map and the score all use it.
"""

from backend.router.profiles import BEEPS_OR_VIBRATES, crossing_kind

CONFIRMED, LIKELY, UNKNOWN = "confirmed", "likely", "unknown"
ORDER = [CONFIRMED, LIKELY, UNKNOWN]  # better to worse

# Roads are nearly always tarmac in Durham, so a missing surface is a fair guess there;
# on a footpath or track it could be anything (mud, grass, cobbles).
NORMALLY_TARMAC = {
    "residential", "service", "unclassified", "tertiary", "tertiary_link", "secondary",
    "secondary_link", "primary", "primary_link", "trunk", "trunk_link", "living_street", "pedestrian",
}

CROSSING_TAGS = ["tactile_paving", "traffic_signals:sound", "traffic_signals:vibration"]


def worst(grades: list[str]) -> str:
    return max(grades, key=ORDER.index, default=CONFIRMED)


def surface_check(piece: dict, if_path: str) -> tuple[str, str] | None:
    """A missing surface is 'likely' on a road; on a path it's if_path."""
    if piece.get("surface") is not None:
        return None
    if piece.get("highway") in NORMALLY_TARMAC:
        return LIKELY, "surface not mapped (roads are usually tarmac)"
    return if_path, "surface not mapped"


def checks(profile: str, piece: dict, point: dict) -> list[tuple[str, str]]:
    """Everything not confirmed about this piece (and the point it arrives at), as (grade, note)."""
    found = []
    is_crossing = crossing_kind(point) is not None
    if profile in ("wheelchair", "walking_limited_energy") and not piece["slope_sure"]:
        found.append((LIKELY, "slope not sure (short piece or bridge)"))
    if profile == "wheelchair":
        found.append(surface_check(piece, if_path=UNKNOWN))
        if is_crossing and point.get("kerb") is None:
            found.append((LIKELY, "kerb height at the crossing not mapped"))
    elif profile == "walking_limited_energy":
        found.append(surface_check(piece, if_path=LIKELY))
        if piece.get("highway") == "steps" and piece.get("handrail") is None:
            found.append((LIKELY, "handrail not mapped"))
    elif profile == "blind_low_vision" and is_crossing and crossing_kind(point) != BEEPS_OR_VIBRATES:
        known = [tag for tag in CROSSING_TAGS if point.get(tag) is not None]
        if not known:
            found.append((UNKNOWN, "crossing with no tactile paving, sound or vibration mapped"))
        elif not {"traffic_signals:sound", "traffic_signals:vibration"} & set(known):
            found.append((LIKELY, "crossing: not known if it beeps or vibrates"))
    elif profile == "sensory":
        found.append((LIKELY, "quiet is estimated from distance to busy roads (no noise data)"))
    return [f for f in found if f is not None]


def grade_piece(profile: str, piece: dict, point: dict) -> tuple[str, list[str]]:
    """The grade for one piece of path for this profile, and the notes that explain it."""
    found = checks(profile, piece, point)
    return worst([grade for grade, _ in found]), [note for _, note in found]
