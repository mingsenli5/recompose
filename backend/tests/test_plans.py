"""Tests for plans.py: building a plan (routes + score) from venues in order.
Small fake network and venues, made up here; no files or internet needed."""

import networkx as nx

from backend.plans import build_plan
from backend.schemas import CHECKLIST_ITEMS, Checklist, ChecklistAnswer, Facility, Venue
from backend.venues import Places

STEP = 0.0045  # about 500 m north


def fake_venue(i: int) -> Venue:
    """FAKE: a made-up venue, 500 m north of the last one, with every checklist item fine."""
    answers = {item: ChecklistAnswer(answer="yes", reason="fake") for item in CHECKLIST_ITEMS}
    return Venue(id=f"venue-{i}", name=f"Venue {i}", type="cafe", lat=54.77 + i * STEP, lon=-1.58, osm="node/1",
                 checklist=Checklist(answers=answers, model="fake", checked_by="Team member"))


VENUES = [fake_venue(i) for i in range(3)]
PLACES = Places(venues=VENUES, facilities=[Facility(kind="toilets", osm="node/2", lat=v.lat, lon=v.lon,
                                                    wheelchair="yes") for v in VENUES])


HOME = (54.77 - STEP, -1.58)  # FAKE: the user's start, 500 m south of the first venue


def fake_network() -> nx.MultiDiGraph:
    """FAKE: a point at the start (-1) and at each venue, joined by straight flat 500 m footpaths."""
    graph = nx.MultiDiGraph(crs="epsg:4326")
    graph.add_node(-1, y=HOME[0], x=HOME[1])
    for i, v in enumerate(VENUES):
        graph.add_node(i, y=v.lat, x=v.lon)
    for i in range(-1, len(VENUES) - 1):
        piece = {"length": 500.0, "highway": "footway", "surface": "asphalt", "slope_sure": True,
                 "grade": 0.0, "grade_abs": 0.0, "busy_road_m": 500.0, "bench_m": 0.0}
        graph.add_edge(i, i + 1, key=0, **piece)
        graph.add_edge(i + 1, i, key=0, **piece)
    return graph


def test_a_plan_has_a_leg_between_each_stop_and_its_parts_in_the_order_of_the_day():
    plan = build_plan(fake_network(), PLACES, "wheelchair", VENUES)
    assert len(plan.legs) == 2
    assert [(p.kind, p.name) for p in plan.score.parts] == [
        ("venue", "Venue 0"), ("leg", "Leg 1"), ("venue", "Venue 1"), ("leg", "Leg 2"), ("venue", "Venue 2"),
        ("day", "Whole day")]


def test_a_profile_with_no_whole_day_checks_has_no_whole_day_part():
    plan = build_plan(fake_network(), PLACES, "blind_low_vision", VENUES)
    assert "day" not in [p.kind for p in plan.score.parts]


def test_the_line_runs_from_the_first_stop_to_the_last_without_repeating_the_joins():
    plan = build_plan(fake_network(), PLACES, "wheelchair", VENUES)
    assert plan.line() == [(v.lat, v.lon) for v in VENUES]


def test_a_one_stop_plan_has_no_legs():
    plan = build_plan(fake_network(), PLACES, "wheelchair", VENUES[:1])
    assert plan.legs == [] and plan.line() == []
    assert [p.kind for p in plan.score.parts] == ["venue"]


def test_a_one_stop_plan_at_a_venue_we_have_no_photo_of_is_not_known_rather_than_a_crash():
    no_photo = VENUES[0].model_copy(update={"checklist": None, "no_photo_reason": "no open photo shows the door"})
    plan = build_plan(fake_network(), PLACES, "wheelchair", [no_photo])
    assert plan.score.percent is None


# ---- Feature 21: the plan starts from the user's start point

def test_with_a_start_the_first_leg_goes_from_the_start_to_the_first_stop():
    plan = build_plan(fake_network(), PLACES, "wheelchair", VENUES, start=HOME)
    assert len(plan.legs) == len(VENUES)
    assert [p.name for p in plan.score.parts][:2] == ["Leg 1", "Venue 0"]
    assert plan.line()[0] == HOME and plan.line()[-1] == (VENUES[-1].lat, VENUES[-1].lon)


def test_a_one_stop_plan_with_a_start_has_one_leg_and_the_whole_day_checks():
    plan = build_plan(fake_network(), PLACES, "wheelchair", VENUES[:1], start=HOME)
    assert [p.kind for p in plan.score.parts] == ["leg", "venue", "day"]
