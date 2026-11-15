"""The verdict and "What to expect": the plan in words, before any number.

    verdict(profile, pieces, venues)                -> Verdict  ("Manageable on your own" / "with help")
    what_to_expect(profile, pieces, points, times)  -> [Fact]   (distance and time, steepest part, ...)

A percentage can't say whether there's a part of the day you can't do on your own; these do, from the
same route pieces, points and checklists the map and the score use, so they can't disagree with them.
Two verdicts only: steps, raised kerbs and stiles are never put on a route for a profile that can't use
them (router/profiles.py), so the only thing that can make a day need help is a slope over the limit (on
the least-steep fallback route) or a step at a venue's entrance.
"""

from backend.router.profiles import WALKING_WARN_ONE_IN, WHEELCHAIR_WARN_ONE_IN, limit_words, one_in_words
from backend.schemas import Fact, MapPiece, MapPoint, Profile, Venue, Verdict
from backend.scoring_rules import NO_ANSWER_POINTS
from backend.timing import DayTimes, duration

LEVEL_UP_TO = 2  # %: nothing steeper than this is "nothing steep" (as on the map, router/map_details.py)
STREETS_NAMED = 3  # the steepest streets named in the verdict; the rest are in "Along the route" by the map

# Which facts each profile sees, in this order (the ones that matter to it).
FACTS = {
    "wheelchair": ["distance", "steepest", "steep", "crossings", "surface"],
    "walking_limited_energy": ["distance", "steepest", "steep", "steps", "surface"],
    "blind_low_vision": ["distance", "crossings", "steps", "surface"],
    "sensory": ["distance", "busy"],
}


def verdict(profile: Profile, pieces: list[MapPiece], venues: list[Venue]) -> Verdict:
    """'Manageable with help' if a slope on the route is over this profile's limit, or a venue's entrance
    has a step that matters to this profile (as in the score); otherwise 'Manageable on your own'.
    Venues we haven't checked are said plainly, without changing the verdict."""
    help_needed = []
    worst: dict[str, MapPiece] = {}  # the steepest piece over the limit on each street, in the order of the day
    for piece in pieces:
        if piece.cannot_use and (piece.name not in worst
                                 or abs(piece.slope_percent) > abs(worst[piece.name].slope_percent)):
            worst[piece.name] = piece
    if worst:
        steepest_first = sorted(worst.items(), key=lambda np: -abs(np[1].slope_percent))
        where = ", ".join(f"{name} ({abs(p.slope_percent):g}%)" for name, p in steepest_first[:STREETS_NAMED])
        if len(worst) > STREETS_NAMED:
            where += f" and {len(worst) - STREETS_NAMED} more (see Along the route)"
        help_needed.append(f"Slopes over {limit_words(profile)}, beyond many people on their own: {where}. "
                           "You may need help or a powered chair here.")
    if profile in NO_ANSWER_POINTS["step_free_entrance"]:
        help_needed += [f"A step at the entrance of {v.name}: you may need help, or a portable ramp."
                        for v in venues if v.checklist and v.checklist.answers["step_free_entrance"].answer == "no"]
    not_checked = [f"{v.name} is not checked: we have no photo of it, so we can't say." for v in venues
                   if v.checklist is None]
    if help_needed:
        return Verdict(level="with_help", headline="Manageable with help", why=help_needed + not_checked)
    return Verdict(level="alone", headline="Manageable on your own",
                   why=["Nothing on this route is over your limits."] + not_checked)


def what_to_expect(profile: Profile, pieces: list[MapPiece], points: list[MapPoint],
                   times: DayTimes | None) -> list[Fact]:
    """A few plain facts about the day, the ones that matter to this profile (FACTS), good news included."""
    facts = {
        "distance": lambda: Fact(label="Distance and time", value=distance_and_time(pieces, times)),
        "steepest": lambda: Fact(label="Steepest part", value=steepest(pieces)),
        "steep": lambda: Fact(label="Steep parts", value=steep(profile, pieces)),
        "steps": lambda: Fact(label="Steps", value=steps(pieces)),
        "crossings": lambda: Fact(label="Crossings and kerbs", value=crossings(points)),
        "surface": lambda: Fact(label="Surface", value=surface(pieces)),
        "busy": lambda: Fact(label="Busy roads", value=busy(pieces)),
    }
    return [facts[name]() for name in FACTS[profile]]


def metres(m: float) -> str:
    return f"{m:,.0f} m"


def distance_and_time(pieces: list[MapPiece], times: DayTimes | None) -> str:
    length = sum(p.length_m for p in pieces)
    words = f"{length / 1000:.1f} km" if length >= 1000 else metres(length)
    if times is None:
        return words
    moving = sum(s.walk_minutes for s in times.stops)
    rests = sum(s.rest_minutes for s in times.stops)
    words += f" · about {duration(moving)} on the move"
    return words + (f", plus {duration(rests)} of rests" if rests else "")


def steepest(pieces: list[MapPiece]) -> str:
    slopes = [p for p in pieces if p.steepness != "steps"]
    worst = max(slopes, key=lambda p: abs(p.slope_percent), default=None)
    if worst is None or abs(worst.slope_percent) <= LEVEL_UP_TO:
        return f"Nothing steeper than {LEVEL_UP_TO}%"
    return f"{worst.name}, {abs(worst.slope_percent):g}%"


def steep(profile: Profile, pieces: list[MapPiece]) -> str:
    """Wheelchair: metres steeper than its warning (1 in 20), and how much of that is over its limit;
    walking aid: metres steeper than its warning (1 in 12)."""
    warn_one_in = WHEELCHAIR_WARN_ONE_IN if profile == "wheelchair" else WALKING_WARN_ONE_IN
    slopes = [p for p in pieces if p.steepness != "steps"]
    steeper = sum(p.length_m for p in slopes if abs(p.slope_percent) / 100 > 1 / warn_one_in)
    if steeper == 0:
        return f"None steeper than {one_in_words(warn_one_in)}"
    words = f"{metres(steeper)} steeper than {one_in_words(warn_one_in)}"
    over = sum(p.length_m for p in slopes if p.cannot_use)
    return words + (f", {metres(over)} of it over {limit_words(profile)}" if over else "")


def steps(pieces: list[MapPiece]) -> str:
    """Each flight once: a run of steps pieces on the same street counts as one."""
    flights = sum(1 for i, p in enumerate(pieces) if p.steepness == "steps"
                  and not (i > 0 and pieces[i - 1].steepness == "steps" and pieces[i - 1].name == p.name))
    return "None" if flights == 0 else f"{flights} flight{'s' * (flights > 1)}"


def crossings(points: list[MapPoint]) -> str:
    care = sum(1 for p in points if p.level == "care")
    unknown = sum(1 for p in points if p.level == "unknown")
    words = f"{care} to take care at" if care else "None to take care at"
    return words + (f", {unknown} with nothing mapped" if unknown else "")


def surface(pieces: list[MapPiece]) -> str:
    cobbles = sum(p.length_m for p in pieces if p.surface_kind == "cobbles")
    soft = sum(p.length_m for p in pieces if p.surface_kind == "soft")
    parts = ([f"{metres(cobbles)} of cobbles"] if cobbles else []) + ([f"{metres(soft)} of gravel, grass or earth"]
                                                                      if soft else [])
    return ", ".join(parts) or "No cobbles or rough ground mapped"


def busy(pieces: list[MapPiece]) -> str:
    very_close = sum(p.length_m for p in pieces if p.busy_road == "very_close")
    close = sum(p.length_m for p in pieces if p.busy_road == "close")
    if not very_close and not close:
        return "None within 100 m of a busy road"
    if not very_close:
        return f"{metres(close)} within 100 m of a busy road"
    return f"{metres(very_close)} within 25 m of a busy road" + (f", {metres(close)} more within 100 m" if close else "")
