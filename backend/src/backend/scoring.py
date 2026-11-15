"""Feature 8: the accessibility score, worked out in code (never by Gemini).

Each part of the day (each leg of the route, each venue, and the whole-day checks) gets a score
from 0 to 100 for one profile, with reasons, and a separate "how sure we are" figure. Unknown
counts as unknown, not as bad: it lowers "how sure", never the score.

Everything is passed in, so tests use small fake data. Every number is in scoring_rules.py.
"""

from collections import defaultdict

from backend.router.grading import CONFIRMED, LIKELY
from backend.router.route import short_reason
from backend.schemas import AI_REVIEWER, Profile, Route, Score, ScorePart, Venue
from backend.scoring_rules import CANNOT_USE_CAP, LIKELY_SURE, NO_ANSWER_POINTS, NO_ANSWER_WORDS, SURE_FACTOR

KNOWN = ("yes", "no")  # "cant_tell" and "not_shown" are unknown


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
        return ScorePart(kind="venue", name=venue.name, percent=None, sure_percent=0,
                         reasons=[f"Not known: {why}"])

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
    return ScorePart(kind="venue", name=venue.name, percent=max(0, 100 - sum(problems.values())),
                     sure_percent=round(sure * 100), reasons=reasons)


def score_leg(route: Route, name: str) -> ScorePart:
    """A leg's score: 100 x its length / (its length + the extra metres the profile rules add for
    anything hard on it). A leg with something this profile can't use scores at most CANNOT_USE_CAP."""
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
        percent = min(percent, CANNOT_USE_CAP)
        where = "; ".join(f"{what} on {', '.join(streets)}" for what, streets in cannot_use.items())
        reasons.append(f"At most {CANNOT_USE_CAP}%: part of this leg is something you can't use ({where})")
    if counted_as > length:
        reasons.append(f"{length:,.0f} m, counted as {counted_as:,.0f} m for what's hard on it for you")
    reasons += route.summary.warnings

    metres = defaultdict(float)
    for piece in route.pieces:
        metres[piece.grade] += piece.length_m
    sure = (metres[CONFIRMED] + LIKELY_SURE * metres[LIKELY]) / length if length else 1.0
    return ScorePart(kind="leg", name=name, percent=percent, sure_percent=round(sure * 100), reasons=reasons)


def score_plan(parts: list[ScorePart]) -> Score:
    """The plan's score is its weakest part: a day out is a chain, so a perfect leg 2 can't rescue a
    leg 1 you can't manage. Parts that aren't known are left out of the score, but lower how sure.
    parts are in the order of the day; when two are equally weak, the earlier one is named."""
    known = [p for p in parts if p.percent is not None]
    weakest = min(known, key=lambda p: p.percent)
    reasons = [f"Weakest part: {weakest.name} ({weakest.percent}%)"
               + (f": {weakest.reasons[0]}" if weakest.reasons else "")]
    least_sure = min(parts, key=lambda p: p.sure_percent)
    if least_sure is not weakest:
        reasons.append(f"Least sure: {least_sure.name} ({least_sure.sure_percent}% sure)")
    reasons.append(" · ".join(f"{p.name}: {'not known' if p.percent is None else f'{p.percent}%'}" for p in parts))
    sure = sum(p.sure_percent for p in parts) / len(parts)
    return Score(percent=weakest.percent, sure_percent=round(sure), reasons=reasons, parts=parts)
