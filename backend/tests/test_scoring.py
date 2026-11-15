"""Tests for scoring.py (feature 8). Small fake venues, made up here; no files or internet needed."""

from backend.schemas import AI_REVIEWER, CHECKLIST_ITEMS, Checklist, ChecklistAnswer, Venue
from backend.scoring import score_venue
from backend.scoring_rules import NO_ANSWER_POINTS, NO_ANSWER_WORDS, PROFILES


def checklist(checked_by="Team member", default="yes", **answers) -> Checklist:
    """FAKE: every item answered `default`, except the ones given, e.g. step_free_entrance="no"."""
    return Checklist(
        answers={item: ChecklistAnswer(answer=answers.get(item, default), reason="fake") for item in CHECKLIST_ITEMS},
        model="fake", checked_by=checked_by,
    )


def venue(checklist=None, no_photo_reason=None) -> Venue:
    """FAKE: a made-up café."""
    return Venue(id="fake-cafe", name="Fake Café", type="cafe", lat=54.77, lon=-1.58, osm="node/1",
                 checklist=checklist, no_photo_reason=no_photo_reason)


# ---- Feature 8's Done when

def test_a_venue_with_a_step_lowers_the_score_for_a_wheelchair_user_but_not_blind_low_vision():
    with_a_step = venue(checklist(step_free_entrance="no"))
    assert score_venue(with_a_step, "wheelchair").percent < 100
    assert score_venue(with_a_step, "blind_low_vision").percent == 100


def test_a_venue_with_no_data_lowers_how_sure_not_the_score():
    all_known = score_venue(venue(checklist()), "wheelchair")
    cant_tell = score_venue(venue(checklist(default="cant_tell")), "wheelchair")
    not_shown = score_venue(venue(checklist(default="not_shown")), "wheelchair")
    for unknown in (cant_tell, not_shown):
        assert unknown.percent == all_known.percent == 100
        assert unknown.sure_percent < all_known.sure_percent


# ---- More about venues

def test_a_venue_with_no_checklist_is_not_known_rather_than_a_number_and_says_why():
    part = score_venue(venue(no_photo_reason="no open photo shows the door"), "wheelchair")
    assert part.percent is None
    assert part.sure_percent == 0
    assert any("no open photo shows the door" in r for r in part.reasons)


def test_each_problem_says_how_many_points_it_took_off():
    part = score_venue(venue(checklist(step_free_entrance="no")), "walking_limited_energy")
    points = NO_ANSWER_POINTS["step_free_entrance"]["walking_limited_energy"]
    assert part.percent == 100 - points
    assert any(r.startswith(f"−{points}:") for r in part.reasons)


def test_the_score_never_goes_below_zero():
    part = score_venue(venue(checklist(default="no")), "wheelchair")
    assert part.percent == 0


def test_a_checklist_checked_by_an_ai_review_is_less_sure_than_one_checked_by_the_team():
    team = score_venue(venue(checklist(checked_by="Team member")), "wheelchair")
    ai_review = score_venue(venue(checklist(checked_by=AI_REVIEWER)), "wheelchair")
    unchecked = score_venue(venue(checklist(checked_by=None)), "wheelchair")
    assert team.sure_percent > ai_review.sure_percent > unchecked.sure_percent
    assert team.percent == ai_review.percent == unchecked.percent


def test_the_points_table_only_names_real_checklist_items_and_profiles_and_covers_every_profile():
    assert set(NO_ANSWER_POINTS) <= set(CHECKLIST_ITEMS)
    assert set(NO_ANSWER_POINTS) <= set(NO_ANSWER_WORDS)
    for item, points in NO_ANSWER_POINTS.items():
        assert set(points) <= set(PROFILES), item
    for profile in PROFILES:
        assert any(profile in points for points in NO_ANSWER_POINTS.values()), profile
