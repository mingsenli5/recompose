"""Feature 8: the accessibility score, worked out in code (never by Gemini).

Each part of the day (each leg of the route, each venue, and the whole-day checks) gets a score
from 0 to 100 for one profile, with reasons, and a separate "how sure we are" figure. Unknown
counts as unknown, not as bad: it lowers "how sure", never the score.

Everything is passed in, so tests use small fake data. Every number is in scoring_rules.py.
"""

from collections import defaultdict

from backend.router.grading import CONFIRMED, LIKELY
from backend.router.profiles import SLOPE_LIMITS, WALKING_BENCH_WITHIN_M
from backend.router.route import short_reason
from backend.schemas import AI_REVIEWER, Band, Facility, Profile, Route, Score, ScorePart, Venue
from backend.scoring_rules import (BANDS, CANNOT_USE_CEILING, CANNOT_USE_FLOOR, DAY_LIMITS, DAY_MAX_POINTS, LIKELY_SURE, NO_ANSWER_POINTS,
                                   NO_ANSWER_WORDS, OVER_METRES_PER_POINT, SURE_FACTOR, TOILET_WITHIN_M,
                                   UNSURE_OVER_WEIGHT)
from backend.venues import along_line

KNOWN = ("yes", "no")  # "cant_tell" and "not_shown" are unknown


def band(percent: int | None) -> Band | None:
    """The score in words: "good", "some" (some problems) or "poor" (likely problems); None if not known."""
    if percent is None:
        return None
    return next(name for lowest, name in BANDS if percent >= lowest)


def who_checked(checked_by: str | None) -> str:
    """'team', 'ai_review' or 'unchecked', for SURE_FACTOR."""
    if checked_by is None:
        return "unchecked"
    return "ai_review" if checked_by == AI_REVIEWER else "team"


def score_venue(venue: Venue, profile: Profile) -> ScorePart:
    """A venue's score for this profile, from its checklist: 100, minus the points for each
    item that matters to this profile and is answered "no"."""
    if venue.checklist is None:
        why = venue.no_photo_reason or "no checklist yet"
        return ScorePart(kind="venue", name=venue.name, venue_id=venue.id, percent=None, sure_percent=0,
                         reasons=[f"Not known: {why}"], band=None)

    answers = venue.checklist.answers
    matters = {item: points[profile] for item, points in NO_ANSWER_POINTS.items() if profile in points}
    problems = {item: pts for item, pts in matters.items() if answers[item].answer == "no"}
    unknown = [item for item in matters if answers[item].answer not in KNOWN]

    reasons = [f"−{pts}: {NO_ANSWER_WORDS[item]}"
               for item, pts in sorted(problems.items(), key=lambda p: -p[1])]
    if unknown:
        reasons.append("Not known from the photos (lowers how sure, not the score): "
                       + ", ".join(item.replace("_", " ") for item in unknown))
    checker = who_checked(venue.checklist.checked_by)
    if checker == "ai_review":
        reasons.append("Checklist checked by an AI review, not a person")
    elif checker == "unchecked":
        reasons.append("Checklist not checked yet")

    known_points = sum(pts for item, pts in matters.items() if item not in unknown)
    sure = known_points / sum(matters.values()) * SURE_FACTOR[checker]
    percent = max(0, 100 - sum(problems.values()))
    return ScorePart(kind="venue", name=venue.name, venue_id=venue.id, percent=percent,
                     sure_percent=round(sure * 100), reasons=reasons, band=band(percent))


def score_leg(route: Route, name: str) -> ScorePart:
    """A leg's score: 100 x its length / (its length + the extra metres the profile rules add for
    anything hard on it). A leg with something this profile can't use gets a sliding ceiling (cannot_use_cap)."""
    length = sum(p.length_m for p in route.pieces)
    counted_as = length + sum(p.extra_m for p in route.pieces)
    percent = round(100 * length / counted_as) if counted_as else 100
    reasons = []

    cannot_use = defaultdict(list)  # "slope over 1 in 12" -> ["Station Approach", ...]
    for piece in route.pieces:
        for reason in piece.cannot_use:
            if piece.name not in cannot_use[short_reason(reason)]:
                cannot_use[short_reason(reason)].append(piece.name)
    if cannot_use:
        cap = cannot_use_cap(route)
        percent = min(percent, cap)
        over_m = sum(p.length_m for p in route.pieces if p.cannot_use)
        where = "; ".join(f"{what} on {', '.join(streets)}" for what, streets in cannot_use.items())
        reasons.append(f"At most {cap}%: {over_m:,.0f} m of this leg is something you can't use ({where}); "
                       "the more of it, and the steeper, the lower")
    if counted_as > length:
        reasons.append(f"{length:,.0f} m, counted as {counted_as:,.0f} m for what's hard on it for you")
    reasons += route.summary.warnings

    metres = defaultdict(float)
    for piece in route.pieces:
        metres[piece.grade] += piece.length_m
    sure = (metres[CONFIRMED] + LIKELY_SURE * metres[LIKELY]) / length if length else 1.0
    return ScorePart(kind="leg", name=name, percent=percent, sure_percent=round(sure * 100), reasons=reasons,
                     band=band(percent))


def cannot_use_cap(route: Route) -> int:
    """The sliding ceiling for a leg with parts this profile can't use: lower the more metres are over the
    slope limit and the further over they are; slopes we're not sure of count less (scoring_rules.py)."""
    limit = SLOPE_LIMITS.get(route.profile)
    counted = 0.0
    for piece in route.pieces:
        if not piece.cannot_use:
            continue
        if limit is None or piece.steepness == "steps":  # not a slope (doesn't happen on today's routes)
            return CANNOT_USE_FLOOR
        how_far_over = abs(piece.slope_percent) / 100 / limit
        counted += piece.length_m * how_far_over * (1 if piece.slope_sure else UNSURE_OVER_WEIGHT)
    return max(CANNOT_USE_FLOOR, CANNOT_USE_CEILING - round(counted / OVER_METRES_PER_POINT))


def score_plan(parts: list[ScorePart]) -> Score:
    """The plan's score is its weakest part: a day out is a chain, so a perfect leg 2 can't rescue a
    leg 1 you can't manage. Parts that aren't known are left out of the score, but lower how sure.
    parts are in the order of the day; when two are equally weak, the earlier one is named.
    If no part is known (e.g. one stop at a venue we have no photo of), the plan is not known either."""
    known = [p for p in parts if p.percent is not None]
    if not known:
        reasons = ["We can't score this plan yet"] + [f"{p.name}: {r}" for p in parts for r in p.reasons]
        return Score(percent=None, sure_percent=0, reasons=reasons, band=None, parts=parts)
    weakest = min(known, key=lambda p: p.percent)
    reasons = [f"Weakest part: {weakest.name} ({weakest.percent}%)"
               + (f": {weakest.reasons[0]}" if weakest.reasons else "")]
    least_sure = min(parts, key=lambda p: p.sure_percent)
    if least_sure is not weakest:
        reasons.append(f"Least sure: {least_sure.name} ({least_sure.sure_percent}% sure)")
    reasons.append(" · ".join(f"{p.name}: {'not known' if p.percent is None else f'{p.percent}%'}" for p in parts))
    sure = sum(p.sure_percent for p in parts) / len(parts)
    return Score(percent=weakest.percent, sure_percent=round(sure), reasons=reasons, band=band(weakest.percent),
                 parts=parts)


def longest_gap(positions: list[float], length: float) -> float:
    """The longest stretch of the day (in metres along it) with none of these positions in it."""
    stops = [0.0, *sorted(positions), length]
    return max(b - a for a, b in zip(stops, stops[1:]))


def score_day(legs: list[Route], venues: list[Venue], facilities: list[Facility], profile: Profile) -> ScorePart | None:
    """Whole-day checks for things that build up: total distance, total climbing, and the longest
    stretch with no bench or no accessible toilet near the route. None if this profile has none.
    Toilets count if OpenStreetMap says wheelchair=yes, or a venue's checklist says accessible_toilet=yes;
    toilets whose access isn't known lower how sure, not the score."""
    limits = DAY_LIMITS.get(profile)
    if limits is None:
        return None
    pieces = [p for leg in legs for p in leg.pieces]
    length = sum(p.length_m for p in pieces)
    line = [point for leg in legs for point in leg.line()]

    toilets = [f for f in facilities if f.kind == "toilets"]
    benches = [f for f in facilities if f.kind in ("bench", "picnic_table")]
    venue_toilets = [v for v in venues if v.checklist and v.checklist.answers["accessible_toilet"].answer == "yes"]
    drawn_length, found = along_line(line, toilets + benches + venue_toilets)
    scale = length / drawn_length if drawn_length else 0  # positions in route metres, like length
    where = dict(zip(map(id, toilets + benches + venue_toilets), found))

    def gap(places, within_m):
        return longest_gap([where[id(p)][1] * scale for p in places if where[id(p)][0] <= within_m], length)

    usable_toilets = [t for t in toilets if t.wheelchair == "yes"] + venue_toilets
    measured = {
        "distance_m": length,
        "climb_m": sum(p.length_m * p.slope_percent / 100 for p in pieces if p.slope_percent > 0),
        "bench_gap_m": gap(benches, WALKING_BENCH_WITHIN_M),
        "toilet_gap_m": gap(usable_toilets, TOILET_WITHIN_M),
    }
    words = {
        "distance_m": lambda v: f"{v:,.0f} m in all",
        "climb_m": lambda v: f"{v:,.0f} m of climbing",
        "bench_gap_m": lambda v: f"longest stretch: {v:,.0f} m with no bench within {WALKING_BENCH_WITHIN_M} m",
        "toilet_gap_m": lambda v: f"longest stretch: {v:,.0f} m with no accessible toilet within {TOILET_WITHIN_M} m",
    }
    points_off, reasons = 0, []
    for check, limit in limits.items():
        value = measured[check]
        if value > limit:
            points = min(DAY_MAX_POINTS, round(100 * (value / limit - 1)))
            points_off += points
            reasons.append(f"−{points}: {words[check](value)} (more than {limit:,} m)")
        else:
            reasons.append(f"OK: {words[check](value)}")

    near = [t for t in toilets if where[id(t)][0] <= TOILET_WITHIN_M]
    unknown = [t for t in near if t.wheelchair is None]
    if "toilet_gap_m" in limits and unknown:
        reasons.append(f"Not known if {len(unknown)} of the {len(near)} toilets near the route are accessible")
    sure = 1 - len(unknown) / len(near) if "toilet_gap_m" in limits and near else 1.0
    percent = max(0, 100 - points_off)
    return ScorePart(kind="day", name="Whole day", percent=percent,
                     sure_percent=round(sure * 100), reasons=reasons, band=band(percent))
