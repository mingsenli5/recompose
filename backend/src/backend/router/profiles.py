"""Feature 5, step 2: the cost rules for the 4 access profiles. Every number lives here.

How it works: the router looks for the route with the lowest total cost, where

    cost of a piece of path = its length + "extra metres" for anything hard about it

e.g. for a walking aid user, 10 m of cobbles costs 10 m + 10 m extra = 20 m, so the router
will walk up to 10 m further to avoid them. Some things are never allowed at all (steps for
a wheelchair user): their extra is NEVER (infinite metres), and the router can't use them.

Every extra comes with its reason in plain words, so the route can say what it avoided
and why (the WalkSafe lesson: avoidance you can see). Feature 8's scoring and the ✅/🟡/⚪
grading reuse these same rules, so each rule is written in one place only.

Points (kerbs, gates, crossings) are charged to the piece of path that arrives at them:
every point you walk through is arrived at exactly once.

These are starting values the team chose (not measured or official): change them here.
"""

import math
from dataclasses import dataclass

import networkx as nx

# ---- What the OpenStreetMap tags mean

COBBLES = {"sett", "cobblestone", "unhewn_cobblestone"}
SOFT_GROUND = {"grass", "dirt", "ground", "mud", "gravel", "unpaved", "woodchips"}
HANDRAIL_YES = {"yes", "left", "right", "both"}
STILES = {"stile", "kissing_gate"}  # barriers a wheelchair can't pass; hard work with a walking aid

# Crossing kinds (see crossing_kind below)
BEEPS_OR_VIBRATES = "beeps_or_vibrates"  # signals with a sound or a vibrating cone
SIGNALS = "signals"  # traffic lights, but no tag says it beeps or vibrates
NO_SIGNALS = "no_signals"  # zebra, uncontrolled, unmarked, or a crossing of unknown kind

# ---- Settings, per profile

NEVER = math.inf  # the extra for something a profile can't use at all


def slope_of(degrees: float) -> float:
    """A slope in degrees as a gradient (rise / run): 5° -> 0.087 (8.7%)."""
    return math.tan(math.radians(degrees))


# Gradients from the team's research (feature 20; the source is in the README). Our slopes come
# from 30 m height data and many are marked not sure, so these are sensible lines, not precise ones.
# Slope limits: pieces steeper than this are never used (route.py falls back to the
# least-steep route when nothing is within the limit). Profiles not listed have no limit.
SLOPE_LIMIT_DEGREES = {"wheelchair": 5}  # over 5° (8.7%): never, for safety
SLOPE_LIMITS = {profile: slope_of(d) for profile, d in SLOPE_LIMIT_DEGREES.items()}

# Wheelchair
WHEELCHAIR_STEEP_FROM = 0.05  # 5%: from here up to 4°, a piece costs double
WHEELCHAIR_STEEP_TIMES = 2
WHEELCHAIR_WARN_DEGREES = 4  # 4-5° (7.0-8.7%): allowed, but a warning, and costs more
WHEELCHAIR_WARN_TIMES = 3
WHEELCHAIR_COBBLES_TIMES = 3
WHEELCHAIR_SOFT_GROUND_TIMES = 4

# Walking aid / limited energy
WALKING_STEPS_TIMES = 3
WALKING_STEPS_NO_HANDRAIL_TIMES = 5  # when no handrail is known
WALKING_STILE_EXTRA_M = 50
WALKING_UPHILL_PER_PERCENT = 0.1  # uphill pieces cost 10% more for each 1% of slope (10% slope = double)
WALKING_COBBLES_TIMES = 2
WALKING_BENCH_WITHIN_M = 50  # pieces further than this from a bench cost 50% more
WALKING_NO_BENCH_TIMES = 1.5
WALKING_WARN_DEGREES = 5  # over 5° (8.7%), up or down: a warning, and costs more (on top of uphill)
WALKING_WARN_TIMES = 2

# Blind / low vision
BLIND_STEPS_TIMES = 1.2  # steps are fine, but a little slower
BLIND_CROSSING_EXTRA_M = {BEEPS_OR_VIBRATES: 0, SIGNALS: 40, NO_SIGNALS: 150}
BLIND_COBBLES_TIMES = 1.5

# Sensory / noise sensitive ("quiet" stands in as "far from busy roads"; see busy_roads.py)
SENSORY_VERY_CLOSE_M = 25
SENSORY_VERY_CLOSE_TIMES = 3
SENSORY_CLOSE_M = 100
SENSORY_CLOSE_TIMES = 1.5


@dataclass(frozen=True)
class Extra:
    """Extra metres added to a piece, and why. at_point: it's about the point at the end
    (a crossing, a gate), so it's counted in places, not metres, when the route explains itself."""
    metres: float
    reason: str
    at_point: bool = False


def percent(slope: float) -> str:
    """A slope in words to one decimal, dropping ".0": 0.088 -> "8.8%" (not "9%", so it stays close to
    the 5° (8.7%) limit it's compared with), 0.10 -> "10%"."""
    return f"{slope * 100:.1f}".removesuffix(".0") + "%"


def limit_words(profile: str) -> str:
    """This profile's slope limit in words, e.g. "5° (8.7%)"."""
    return f"{SLOPE_LIMIT_DEGREES[profile]}° ({percent(SLOPE_LIMITS[profile])})"


def times(piece: dict, factor: float, reason: str) -> Extra:
    """'This piece counts as factor times its length': the extra is the part on top."""
    return Extra(piece["length"] * (factor - 1), reason)


def crossing_kind(point: dict) -> str | None:
    """What kind of crossing this point is, or None if it isn't a crossing.

    A point counts as a crossing if it's tagged highway=crossing or has a crossing tag.
    (highway=traffic_signals alone is lights for cars at a junction, not a crossing.)"""
    if point.get("highway") != "crossing" and point.get("crossing") is None:
        return None
    if "yes" in (point.get("traffic_signals:sound"), point.get("traffic_signals:vibration")):
        return BEEPS_OR_VIBRATES
    if point.get("crossing") in ("traffic_signals", "pelican", "toucan", "puffin"):
        return SIGNALS
    return NO_SIGNALS  # assumption: an untagged crossing is treated like an uncontrolled one


# ---- The rules. Each takes a piece of path and the point it arrives at, and returns
# a list of extras (NEVER if this profile can't use it). Slope limits are in piece_extras.

def wheelchair(piece: dict, point: dict) -> list[Extra]:
    extras = []
    if piece.get("highway") == "steps":
        extras.append(Extra(NEVER, "steps"))
    if point.get("barrier") in STILES:
        extras.append(Extra(NEVER, point["barrier"].replace("_", " "), at_point=True))
    if point.get("kerb") == "raised":
        extras.append(Extra(NEVER, "raised kerb", at_point=True))
    if piece["grade_abs"] > slope_of(WHEELCHAIR_WARN_DEGREES):  # over the limit is checked in piece_extras
        extras.append(times(piece, WHEELCHAIR_WARN_TIMES,
                            f"steep, {WHEELCHAIR_WARN_DEGREES}–{SLOPE_LIMIT_DEGREES['wheelchair']}° ({percent(piece['grade_abs'])})"))
    elif piece["grade_abs"] > WHEELCHAIR_STEEP_FROM:
        extras.append(times(piece, WHEELCHAIR_STEEP_TIMES, f"steep ({piece['grade_abs']:.0%})"))
    if piece.get("surface") in COBBLES:
        extras.append(times(piece, WHEELCHAIR_COBBLES_TIMES, "cobbles"))
    elif piece.get("surface") in SOFT_GROUND:
        extras.append(times(piece, WHEELCHAIR_SOFT_GROUND_TIMES, f"{piece['surface']} surface"))
    return extras


def walking_limited_energy(piece: dict, point: dict) -> list[Extra]:
    extras = []
    if piece.get("highway") == "steps":
        if piece.get("handrail") in HANDRAIL_YES:
            extras.append(times(piece, WALKING_STEPS_TIMES, "steps"))
        else:
            extras.append(times(piece, WALKING_STEPS_NO_HANDRAIL_TIMES, "steps with no handrail known"))
    elif piece["grade"] > 0:  # uphill (steps already count as hard work above)
        factor = 1 + WALKING_UPHILL_PER_PERCENT * piece["grade"] * 100
        extras.append(times(piece, factor, f"uphill ({piece['grade']:.0%})"))
    if piece.get("highway") != "steps" and piece["grade_abs"] > slope_of(WALKING_WARN_DEGREES):
        extras.append(times(piece, WALKING_WARN_TIMES, f"steep, over {WALKING_WARN_DEGREES}° ({percent(piece['grade_abs'])})"))
    if point.get("barrier") in STILES:
        extras.append(Extra(WALKING_STILE_EXTRA_M, point["barrier"].replace("_", " "), at_point=True))
    if piece.get("surface") in COBBLES:
        extras.append(times(piece, WALKING_COBBLES_TIMES, "cobbles"))
    if piece["bench_m"] > WALKING_BENCH_WITHIN_M:
        extras.append(times(piece, WALKING_NO_BENCH_TIMES, f"no bench within {WALKING_BENCH_WITHIN_M} m"))
    return extras


def blind_low_vision(piece: dict, point: dict) -> list[Extra]:
    extras = []
    if piece.get("highway") == "steps":
        extras.append(times(piece, BLIND_STEPS_TIMES, "steps"))
    kind = crossing_kind(point)
    if kind is not None and BLIND_CROSSING_EXTRA_M[kind] > 0:
        reason = "crossing with lights but no beep or vibration known" if kind == SIGNALS else "crossing with no lights"
        extras.append(Extra(BLIND_CROSSING_EXTRA_M[kind], reason, at_point=True))
    if piece.get("surface") in COBBLES:
        extras.append(times(piece, BLIND_COBBLES_TIMES, "cobbles"))
    return extras


def sensory(piece: dict, point: dict) -> list[Extra]:
    if piece["busy_road_m"] < SENSORY_VERY_CLOSE_M:
        return [times(piece, SENSORY_VERY_CLOSE_TIMES, f"close to a busy road (under {SENSORY_VERY_CLOSE_M} m)")]
    if piece["busy_road_m"] < SENSORY_CLOSE_M:
        return [times(piece, SENSORY_CLOSE_TIMES, f"near a busy road ({SENSORY_VERY_CLOSE_M}-{SENSORY_CLOSE_M} m)")]
    return []


RULES = {
    "wheelchair": wheelchair,
    "walking_limited_energy": walking_limited_energy,
    "blind_low_vision": blind_low_vision,
    "sensory": sensory,
}


def slope_limit(profile: str) -> float:
    """This profile's slope limit (infinite if it has none)."""
    return SLOPE_LIMITS.get(profile, math.inf)


def piece_extras(profile: str, piece: dict, point: dict, max_slope: float | None = None) -> list[Extra]:
    """All the extras for one piece, including the slope limit.
    max_slope replaces the profile's own limit (route.py raises it for the least-steep fallback)."""
    limit = slope_limit(profile) if max_slope is None else max_slope
    extras = RULES[profile](piece, point)
    if piece["grade_abs"] > limit:
        extras.append(Extra(NEVER, f"slope over {SLOPE_LIMIT_DEGREES.get(profile, '')}° ({percent(piece['grade_abs'])})"))
    return extras


def piece_cost(profile: str, piece: dict, point: dict, max_slope: float | None = None) -> float | None:
    """Length plus all extras, or None if this profile can't use the piece."""
    total = piece["length"] + sum(e.metres for e in piece_extras(profile, piece, point, max_slope))
    return None if math.isinf(total) else total


def cost_weight(graph: nx.MultiDiGraph, profile: str, max_slope: float | None = None):
    """A weight function for NetworkX's shortest-path search, using this profile's rules.

    Between two points there can be several pieces of path (keys); the cheapest usable one counts.
    Returning None tells NetworkX the way is blocked."""
    def weight(u, v, pieces: dict) -> float | None:
        point = graph.nodes[v]
        costs = [piece_cost(profile, p, point, max_slope) for p in pieces.values()]
        costs = [c for c in costs if c is not None]
        return min(costs) if costs else None
    return weight
