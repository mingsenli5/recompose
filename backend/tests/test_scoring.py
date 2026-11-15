"""Tests for scoring.py (feature 8). Small fake venues, made up here; no files or internet needed."""

from backend.schemas import (AI_REVIEWER, CHECKLIST_ITEMS, Checklist, ChecklistAnswer, Route, RoutePiece,
                             RouteSummary, Venue)
from backend.scoring import score_leg, score_plan, score_venue
from backend.scoring_rules import CANNOT_USE_CAP, NO_ANSWER_POINTS, NO_ANSWER_WORDS, PROFILES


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


# ---- Legs of the route

def piece(length_m=100, extra_m=0, grade="confirmed", cannot_use=(), name="Fake Street") -> RoutePiece:
    """FAKE: one made-up piece of path (the line doesn't matter to the leg score)."""
    return RoutePiece(line=[(54.77, -1.58), (54.771, -1.58)], length_m=length_m, name=name, grade=grade, notes=[],
                      slope_percent=0.0, extra_m=extra_m, cannot_use=list(cannot_use))


def leg(*pieces: RoutePiece, warnings=()) -> Route:
    """FAKE: a made-up route from its pieces (only what the leg score reads is filled in)."""
    summary = RouteSummary(length_m=round(sum(p.length_m for p in pieces)), shortest_length_m=0, flights_of_steps=0,
                           steepest_percent=0, within_slope_limit=True, graded_m={}, reasons=[],
                           warnings=list(warnings))
    return Route(profile="wheelchair", start=(54.77, -1.58), end=(54.771, -1.58), summary=summary, pieces=list(pieces))


def test_an_easy_confirmed_leg_scores_100_and_is_sure():
    part = score_leg(leg(piece(), piece()), "Leg 1")
    assert (part.kind, part.name, part.percent, part.sure_percent) == ("leg", "Leg 1", 100, 100)


def test_hard_bits_lower_the_leg_score_by_their_extra_metres():
    # 100 m that counts as 200 m for this profile (e.g. steep, from router/profiles.py): half as good.
    part = score_leg(leg(piece(length_m=100, extra_m=100)), "Leg 1")
    assert part.percent == 50


def test_a_leg_with_a_piece_the_profile_cannot_use_scores_no_higher_than_the_cap_and_says_where():
    part = score_leg(leg(piece(length_m=1000), piece(length_m=10, cannot_use=["slope over 1 in 12 (11%)"],
                                                      name="Station Approach")), "Leg 1")
    assert part.percent <= CANNOT_USE_CAP
    assert any("Station Approach" in r and "slope over 1 in 12" in r for r in part.reasons)


def test_likely_and_unknown_metres_lower_how_sure_not_the_leg_score():
    sure = score_leg(leg(piece(), piece()), "Leg 1")
    likely = score_leg(leg(piece(), piece(grade="likely")), "Leg 1")
    unknown = score_leg(leg(piece(), piece(grade="unknown")), "Leg 1")
    assert sure.percent == likely.percent == unknown.percent == 100
    assert sure.sure_percent > likely.sure_percent > unknown.sure_percent


def test_the_leg_passes_on_the_routes_own_warnings():
    part = score_leg(leg(piece(), warnings=["Still on the route: cobbles on Saddler Street (80 m)"]), "Leg 1")
    assert "Still on the route: cobbles on Saddler Street (80 m)" in part.reasons


# ---- The whole plan: as good as its weakest part

def test_a_plan_with_one_leg_the_user_cant_manage_scores_no_higher_than_that_leg_however_good_the_rest():
    cant_manage = score_leg(leg(piece(cannot_use=["slope over 1 in 12 (11%)"], name="Station Approach")), "Leg 1")
    parts = [score_venue(venue(checklist()), "wheelchair"), cant_manage, score_leg(leg(piece()), "Leg 2"),
             score_venue(venue(checklist()), "wheelchair")]
    assert score_plan(parts).percent <= cant_manage.percent


def test_a_venue_that_is_not_known_lowers_how_sure_not_the_plan_score():
    good_leg = score_leg(leg(piece()), "Leg 1")
    plan = score_plan([good_leg, score_venue(venue(no_photo_reason="no photo"), "wheelchair")])
    assert plan.percent == good_leg.percent
    assert plan.sure_percent < good_leg.sure_percent


def test_the_plan_names_its_weakest_part_and_keeps_the_breakdown():
    weak = score_leg(leg(piece(length_m=100, extra_m=100, name="Silver Street")), "Leg 2")
    parts = [score_leg(leg(piece()), "Leg 1"), weak, score_venue(venue(no_photo_reason="no photo"), "wheelchair")]
    plan = score_plan(parts)
    assert plan.parts == parts
    assert plan.reasons[0].startswith("Weakest part: Leg 2 (50%)")
    assert any("Fake Café: not known" in r for r in plan.reasons)


def test_when_two_parts_are_equally_weak_the_earlier_one_is_named():
    # Leg 2 can only be reached by doing leg 1, so the first problem of the day is the one to fix.
    plan = score_plan([score_leg(leg(piece(extra_m=100)), "Leg 1"), score_leg(leg(piece(extra_m=100)), "Leg 2")])
    assert plan.reasons[0].startswith("Weakest part: Leg 1")
