"""Feature 8: the accessibility score, worked out in code (never by Gemini).

Each part of the day (each leg of the route, each venue, and the whole-day checks) gets a score
from 0 to 100 for one profile, with reasons, and a separate "how sure we are" figure. Unknown
counts as unknown, not as bad: it lowers "how sure", never the score.

Everything is passed in, so tests use small fake data. Every number is in scoring_rules.py.
"""

from backend.schemas import AI_REVIEWER, Profile, ScorePart, Venue
from backend.scoring_rules import NO_ANSWER_POINTS, NO_ANSWER_WORDS, SURE_FACTOR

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
