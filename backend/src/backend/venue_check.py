"""Feature 7 step 8: is Feature 7 done? Checks the brief's "Done when" against the venue files.

Run from backend/ (no internet or key needed):
    uv run python -m backend.venue_check

Done when (BRIEF.md): every venue has at least one credited photo and a checklist, or is marked
unknown (⚪) with the reason; every checklist is checked by the team; every problem Gemini finds is
boxed on its photo and checked by the team.

How the team checks a venue: open cache/review/<id>/review.md (made by backend.venue_review), fix
any wrong answer or box in test-data/venues/<id>/checklist.json (set its "by" to "team"), then put
your name in "checked_by". Checking a venue covers its problem boxes too. A check done by an AI
instead of a person is signed AI_REVIEWER, its changes are marked "ai_review", and this report
says how many checklists were checked that way. Boxes that aren't valid
can't be saved at all (schemas.Problem), so every problem in a checklist has a box.
A venue with no usable photo gets test-data/venues/<id>/no_photo.txt saying why.
"""

import sys

from backend.schemas import AI_REVIEWER, Venue
from backend.venues import load_places


def still_to_do(venues: list[Venue]) -> list[str]:
    """What's left before Feature 7 is done, one line per venue (empty = done)."""
    left = []
    for v in venues:
        if not v.photos and not v.no_photo_reason:
            left.append(f"{v.id}: no photo, and no no_photo.txt saying why")
        elif v.photos and not v.checklist:
            left.append(f"{v.id}: has photos but no checklist (run backend.venues_seed {v.id})")
        elif v.checklist and not v.checklist.checked_by:
            left.append(f"{v.id}: checklist not checked by the team yet "
                        f"({len(v.checklist.problems)} problem box(es) to check)")
    return left


if __name__ == "__main__":
    venues = load_places().venues  # also checks every venue file and box
    left = still_to_do(venues)
    checked = [v for v in venues if v.checklist and v.checklist.checked_by]
    unknown = [v for v in venues if v.no_photo_reason]
    boxed = {(v.id, p.photo) for v in venues if v.checklist for p in v.checklist.problems}
    by_ai = [v for v in checked if v.checklist.checked_by == AI_REVIEWER]
    print(f"{len(venues)} venues: {len(checked)} checked ({len(by_ai)} by an AI review, not a person), "
          f"{len(unknown)} unknown (⚪) with a reason, {len(left)} still to do. "
          f"{len(boxed)} photos have problems boxed.")
    for v in unknown:
        print(f"  ⚪ {v.id}: {v.no_photo_reason}")
    if left:
        print("\nStill to do:")
        print("\n".join(f"  - {line}" for line in left))
        sys.exit(1)
    if by_ai:
        print(f"\nFeature 7 is done, but {len(by_ai)} checklists were checked by an AI review, not by the team.")
    else:
        print("\nFeature 7 is done.")
