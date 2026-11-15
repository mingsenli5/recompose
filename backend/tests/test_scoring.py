"""Tests for scoring.py (feature 8). Small fake venues, made up here; no files or internet needed."""

from backend.schemas import (AI_REVIEWER, CHECKLIST_ITEMS, Checklist, ChecklistAnswer, Facility, Route,
                             RoutePiece, RouteSummary, Venue)
from backend.scoring import band, score_day, score_leg, score_plan, score_venue
from backend.scoring_rules import (CANNOT_USE_CEILING, CANNOT_USE_FLOOR, DAY_LIMITS, NO_ANSWER_POINTS, NO_ANSWER_WORDS,
                                   PROFILES)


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

# FAKE: what the map needs about a piece (the score doesn't read it).
MAP_FIELDS = dict(steepness="level", slope_sure=True, surface_kind="paved", busy_road=None, details=[])


def piece(length_m=100, extra_m=0, grade="confirmed", cannot_use=(), name="Fake Street", slope_percent=0.0,
          slope_sure=True) -> RoutePiece:
    """FAKE: one made-up piece of path (the line doesn't matter to the leg score)."""
    fields = {**MAP_FIELDS, "slope_sure": slope_sure}
    return RoutePiece(line=[(54.77, -1.58), (54.771, -1.58)], length_m=length_m, name=name, grade=grade, notes=[],
                      slope_percent=slope_percent, extra_m=extra_m, cannot_use=list(cannot_use), **fields)


def over(length_m, slope_percent=10.0, sure=True, name="Station Approach") -> RoutePiece:
    """FAKE: a piece steeper than the wheelchair limit (1 in 12), as on the least-steep fallback route."""
    return piece(length_m=length_m, slope_percent=slope_percent, slope_sure=sure, name=name,
                 cannot_use=[f"slope over 1 in 12 ({slope_percent}%)"])


def leg(*pieces: RoutePiece, warnings=()) -> Route:
    """FAKE: a made-up route from its pieces (only what the leg score reads is filled in)."""
    summary = RouteSummary(length_m=round(sum(p.length_m for p in pieces)), shortest_length_m=0, flights_of_steps=0,
                           shortest_flights_of_steps=0,
                           steepest_percent=0, within_slope_limit=True, graded_m={}, reasons=[],
                           warnings=list(warnings))
    return Route(profile="wheelchair", start=(54.77, -1.58), end=(54.771, -1.58), summary=summary, pieces=list(pieces),
                 points=[], shortest_line=[])


def test_an_easy_confirmed_leg_scores_100_and_is_sure():
    part = score_leg(leg(piece(), piece()), "Leg 1")
    assert (part.kind, part.name, part.percent, part.sure_percent) == ("leg", "Leg 1", 100, 100)


def test_hard_bits_lower_the_leg_score_by_their_extra_metres():
    # 100 m that counts as 200 m for this profile (e.g. steep, from router/profiles.py): half as good.
    part = score_leg(leg(piece(length_m=100, extra_m=100)), "Leg 1")
    assert part.percent == 50


def test_a_leg_with_a_piece_the_profile_cannot_use_is_never_better_than_likely_problems_and_says_where():
    part = score_leg(leg(piece(length_m=1000), over(1, slope_percent=8.4)), "Leg 1")
    assert part.percent <= CANNOT_USE_CEILING and band(part.percent) == "poor"
    assert any("Station Approach" in r and "slope over 1 in 12" in r for r in part.reasons)


# ---- The sliding cap: the more of a leg is over the limit, and the further over, the lower its ceiling

def test_more_metres_over_the_limit_score_lower():
    short, long = (score_leg(leg(piece(length_m=1000), over(m)), "Leg 1").percent for m in (20, 200))
    assert short > long


def test_further_over_the_limit_scores_lower():
    just_over, far_over = (score_leg(leg(piece(length_m=1000), over(100, s)), "Leg 1").percent for s in (8.5, 13.0))
    assert just_over > far_over


def test_a_slope_we_are_not_sure_of_counts_less_than_one_we_are_sure_of():
    sure = score_leg(leg(piece(length_m=1000), over(100, sure=True)), "Leg 1").percent
    unsure = score_leg(leg(piece(length_m=1000), over(100, sure=False)), "Leg 1").percent
    assert unsure > sure


def test_the_sliding_cap_never_goes_below_its_floor():
    part = score_leg(leg(over(5000, slope_percent=20.0)), "Leg 1")
    assert part.percent == CANNOT_USE_FLOOR


def test_the_cap_says_how_much_is_over_the_limit():
    part = score_leg(leg(piece(length_m=1000), over(120)), "Leg 1")
    assert any(r.startswith(f"At most {part.percent}%") and "120 m" in r for r in part.reasons)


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


# ---- Whole-day checks: things that build up over the day

LAT, LON = 54.77, -1.58
M_PER_DEGREE_LAT = 111_200  # roughly


def north(metres):
    return LAT + metres / M_PER_DEGREE_LAT


def straight_leg(from_m, to_m, slope_percent=0.0) -> Route:
    """FAKE: a made-up leg running straight north, from from_m to to_m metres north of (LAT, LON),
    as ONE piece with only its two end points (so a place beside its middle is near no point)."""
    p = RoutePiece(line=[(north(from_m), LON), (north(to_m), LON)], length_m=to_m - from_m, name="Fake Street",
                   grade="confirmed", notes=[], slope_percent=slope_percent, extra_m=0,
                   cannot_use=[], **MAP_FIELDS)
    return leg(p)


def bench(metres_north, metres_east=0):
    return Facility(kind="bench", osm="node/1", lat=north(metres_north), lon=LON + metres_east / 64_000)


def toilet(metres_north, wheelchair="yes"):
    return Facility(kind="toilets", osm="node/2", lat=north(metres_north), lon=LON, wheelchair=wheelchair)


def benches_every(metres, up_to):
    return [bench(m) for m in range(0, up_to + 1, metres)]


def toilets_every(metres, up_to):
    return [toilet(m) for m in range(0, up_to + 1, metres)]


def test_a_long_day_lowers_the_score_for_walking_aid_and_says_by_how_much():
    limit = DAY_LIMITS["walking_limited_energy"]["distance_m"]
    facilities = benches_every(100, 2 * limit) + toilets_every(500, 2 * limit)
    short = score_day([straight_leg(0, limit)], [], facilities, "walking_limited_energy")
    long = score_day([straight_leg(0, limit), straight_leg(limit, 2 * limit)], [], facilities, "walking_limited_energy")
    assert short.percent == 100
    assert long.percent < 100
    assert any(r.startswith("−") and f"{2 * limit:,} m in all" in r for r in long.reasons)


def test_profiles_with_no_whole_day_checks_get_no_day_part():
    assert score_day([straight_leg(0, 10_000)], [], [], "blind_low_vision") is None


def test_climbing_adds_up_over_the_day():
    flat = score_day([straight_leg(0, 500)], [], benches_every(100, 500) + toilets_every(500, 500),
                     "walking_limited_energy")
    hilly = score_day([straight_leg(0, 500, slope_percent=20)], [], benches_every(100, 500) + toilets_every(500, 500),
                      "walking_limited_energy")
    assert hilly.percent < flat.percent
    assert any("100 m of climbing" in r for r in hilly.reasons)


def test_a_long_stretch_with_no_bench_lowers_the_score():
    every_100 = score_day([straight_leg(0, 1000)], [], benches_every(100, 1000) + toilets_every(500, 1000),
                          "walking_limited_energy")
    only_at_start = score_day([straight_leg(0, 1000)], [], [bench(0)] + toilets_every(500, 1000),
                              "walking_limited_energy")
    assert every_100.percent == 100
    assert only_at_start.percent < 100
    assert any("1,000 m with no bench" in r for r in only_at_start.reasons)


def test_a_bench_too_far_from_the_route_does_not_count():
    far = [bench(m, metres_east=300) for m in range(0, 1001, 100)]
    part = score_day([straight_leg(0, 1000)], [], far + toilets_every(500, 1000), "walking_limited_energy")
    assert any("1,000 m with no bench" in r for r in part.reasons)


def test_gaps_are_measured_along_the_line_not_just_at_its_points():
    # The leg's only points are its two ends, 3,000 m apart; the toilet is beside the middle.
    part = score_day([straight_leg(0, 3000)], [], [toilet(1500)], "wheelchair")
    assert any("1,500 m with no accessible toilet" in r for r in part.reasons)


def test_a_venue_with_an_accessible_toilet_counts_as_a_toilet():
    cafe = venue(checklist(accessible_toilet="yes"))
    cafe = cafe.model_copy(update={"lat": north(1500), "lon": LON})
    part = score_day([straight_leg(0, 3000)], [cafe], [], "wheelchair")
    assert any("1,500 m with no accessible toilet" in r for r in part.reasons)


def test_toilets_whose_access_is_not_known_lower_how_sure_not_the_score():
    known = score_day([straight_leg(0, 1000)], [], toilets_every(500, 1000), "wheelchair")
    with_unknown = score_day([straight_leg(0, 1000)], [], toilets_every(500, 1000) + [toilet(250, wheelchair=None)],
                             "wheelchair")
    assert with_unknown.percent == known.percent
    assert with_unknown.sure_percent < known.sure_percent


# ---- Bands: the score in words, decided here only (the front end just shows them)

def test_bands_are_decided_by_fixed_cut_offs_not_by_ranking():
    assert [band(p) for p in (100, 75, 74, 50, 49, 0)] == ["good", "good", "some", "some", "poor", "poor"]
    assert band(None) is None


def test_the_plan_and_each_part_carry_their_band():
    plan = score_plan([score_leg(leg(piece(extra_m=100)), "Leg 1"),
                       score_venue(venue(no_photo_reason="no photo"), "wheelchair")])
    assert plan.band == "some"  # 50%
    assert [p.band for p in plan.parts] == ["some", None]


def test_a_plan_with_no_known_parts_is_not_known_overall_and_says_why():
    plan = score_plan([score_venue(venue(no_photo_reason="no open photo shows the door"), "wheelchair")])
    assert plan.percent is None and plan.band is None
    assert plan.sure_percent == 0
    assert any("no open photo shows the door" in r for r in plan.reasons)
