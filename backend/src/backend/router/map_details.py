"""Feature 10: what the map says about each piece and point of a route, in words.

Decided here, from the same tags and lines the router's rules use (profiles.py), so the map can't
disagree with the route or the score. The page only draws what this sends.
"""

import math

from backend.router.profiles import (
    BEEPS_OR_VIBRATES, COBBLES, HANDRAIL_YES, SENSORY_CLOSE_M, SENSORY_VERY_CLOSE_M, SIGNALS, SLOPE_LIMITS,
    SOFT_GROUND, STILES, WHEELCHAIR_STEEP_FROM, crossing_kind,
)
from backend.schemas import MapPoint

LEVEL_UP_TO = 0.02  # up to 2% counts as level on the map


def steepness(piece: dict) -> str:
    """'level' (up to 2%), 'gentle' (under the wheelchair warning, 1 in 20 = 5%), 'steep' (up to the 1 in 12 limit),
    'very_steep' (over it), or 'steps' (a flight of steps, whatever its slope)."""
    if piece.get("highway") == "steps":
        return "steps"
    slope = piece["grade_abs"]
    if slope <= LEVEL_UP_TO:
        return "level"
    if slope < WHEELCHAIR_STEEP_FROM:
        return "gentle"
    return "steep" if slope <= SLOPE_LIMITS["wheelchair"] else "very_steep"


def surface_kind(piece: dict) -> str:
    """'cobbles', 'soft' (grass, gravel...), 'not_mapped', or 'paved'."""
    surface = piece.get("surface")
    if surface in COBBLES:
        return "cobbles"
    if surface in SOFT_GROUND:
        return "soft"
    return "not_mapped" if surface is None else "paved"


def busy_road(piece: dict) -> str | None:
    """'very_close' or 'close' to a busy road, on the sensory rule's distances; None if neither."""
    if piece["busy_road_m"] < SENSORY_VERY_CLOSE_M:
        return "very_close"
    return "close" if piece["busy_road_m"] < SENSORY_CLOSE_M else None


def piece_details(piece: dict) -> list[str]:
    """What's worth knowing about a piece, in plain words, for its tap box on the map."""
    details = []
    if piece.get("highway") == "steps":
        count = f"{piece['step_count']} steps" if piece.get("step_count") else "Steps (how many not mapped)"
        handrail = piece.get("handrail")
        rail = ("with a handrail" if handrail in HANDRAIL_YES else
                "no handrail" if handrail == "no" else "handrail not mapped")
        details.append(f"{count}, {rail}")
    kind = surface_kind(piece)
    if kind == "cobbles":
        details.append("Cobbles")
    elif kind == "soft":
        details.append(f"{piece['surface'].capitalize()} surface")
    elif kind == "not_mapped":
        details.append("Surface not mapped")
    near = busy_road(piece)
    if near == "very_close":
        details.append(f"Busy road under {SENSORY_VERY_CLOSE_M} m away")
    elif near == "close":
        details.append(f"Busy road {SENSORY_VERY_CLOSE_M}-{SENSORY_CLOSE_M} m away")
    if math.isfinite(piece.get("bench_m", math.inf)):
        details.append(f"Nearest bench {piece['bench_m']:.0f} m away")
    return details


KERB_WORDS = {"lowered": "lowered kerb", "flush": "level kerb", "no": "no kerb", "raised": "raised kerb"}


def point_details(point: dict, lat: float, lon: float) -> MapPoint | None:
    """A crossing, a kerb or a barrier on the route, in words, with 'ok', 'care' or 'unknown';
    None for an ordinary point."""
    kerb = KERB_WORDS.get(point.get("kerb"))
    raised = point.get("kerb") == "raised"
    kind = crossing_kind(point)
    if kind is not None:
        tactile = {"yes": "tactile paving", "no": "no tactile paving"}.get(point.get("tactile_paving"))
        if kind == BEEPS_OR_VIBRATES:
            words, level = "Crossing that beeps or vibrates", "ok"
        elif kind == SIGNALS:
            words, level = "Crossing with lights (not known if it beeps)", "care"
        elif tactile is None and kerb is None:
            return MapPoint(kind="crossing", lat=lat, lon=lon, label="Crossing: nothing mapped about it",
                            level="unknown")
        else:
            words, level = "Crossing with no lights", "care"
        label = " · ".join([words] + [w for w in (tactile, kerb) if w])
        return MapPoint(kind="crossing", lat=lat, lon=lon, label=label, level="care" if raised else level)
    if point.get("barrier") in STILES:
        return MapPoint(kind="barrier", lat=lat, lon=lon, label=point["barrier"].replace("_", " ").capitalize(),
                        level="care")
    if kerb is not None:
        return MapPoint(kind="kerb", lat=lat, lon=lon, label=kerb.capitalize(), level="care" if raised else "ok")
    return None
