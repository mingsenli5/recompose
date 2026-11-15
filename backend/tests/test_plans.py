"""Tests for plans.py: building a plan (routes + score) from venues in order.
Small fake network and venues, made up here; no files or internet needed."""

import networkx as nx

from backend.plans import build_plan, to_plan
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


def test_a_plan_has_a_leg_from_the_start_and_between_each_stop_with_its_parts_in_the_order_of_the_day():
    plan = build_plan(fake_network(), PLACES, "wheelchair", VENUES, HOME)
    assert len(plan.legs) == len(VENUES)
    assert [(p.kind, p.name) for p in plan.score.parts] == [
        ("leg", "Leg 1"), ("venue", "Venue 0"), ("leg", "Leg 2"), ("venue", "Venue 1"), ("leg", "Leg 3"),
        ("venue", "Venue 2"), ("day", "Whole day")]


def test_a_profile_with_no_whole_day_checks_has_no_whole_day_part():
    plan = build_plan(fake_network(), PLACES, "blind_low_vision", VENUES, HOME)
    assert "day" not in [p.kind for p in plan.score.parts]


def test_the_line_runs_from_the_start_to_the_last_stop_without_repeating_the_joins():
    plan = build_plan(fake_network(), PLACES, "wheelchair", VENUES, HOME)
    assert plan.line() == [HOME] + [(v.lat, v.lon) for v in VENUES]


def test_a_one_stop_plan_has_one_leg_and_the_whole_day_checks():
    plan = build_plan(fake_network(), PLACES, "wheelchair", VENUES[:1], HOME)
    assert len(plan.legs) == 1
    assert [p.kind for p in plan.score.parts] == ["leg", "venue", "day"]


def test_a_one_stop_plan_at_a_venue_we_have_no_photo_of_is_scored_from_its_walk_and_says_the_venue_is_not_known():
    no_photo = VENUES[0].model_copy(update={"checklist": None, "no_photo_reason": "no open photo shows the door"})
    plan = build_plan(fake_network(), PLACES, "wheelchair", [no_photo], HOME)
    venue = [p for p in plan.score.parts if p.kind == "venue"][0]
    assert venue.percent is None
    assert plan.score.percent is not None  # from the leg and the whole day; the venue lowers how sure


# ---- Feature 10: what the page needs to colour the route by grade and open a venue's details.

def test_the_page_gets_every_route_piece_with_its_grade_and_leg_in_walking_order():
    built = build_plan(fake_network(), PLACES, "wheelchair", VENUES, HOME)
    plan = to_plan(built, "wheelchair", "coffee")
    expected = [(i, p.line, p.grade, p.name, p.notes, p.cannot_use)
                for i, leg in enumerate(built.legs, start=1) for p in leg.pieces]
    assert [(p.leg, p.line, p.grade, p.name, p.notes, p.cannot_use) for p in plan.route_pieces] == expected
    assert [p.leg for p in plan.route_pieces] == [1, 2, 3]  # the fake network has one piece per leg


def test_each_stop_and_each_venue_part_of_the_score_says_which_venue_it_is():
    plan = to_plan(build_plan(fake_network(), PLACES, "wheelchair", VENUES, HOME), "wheelchair", "coffee")
    assert [s.venue_id for s in plan.stops] == ["venue-0", "venue-1", "venue-2"]
    assert [p.venue_id for p in plan.score.parts if p.kind == "venue"] == ["venue-0", "venue-1", "venue-2"]
    assert all(p.venue_id is None for p in plan.score.parts if p.kind != "venue")


def test_a_piece_the_profile_cant_use_says_so_for_the_map():
    network = fake_network()
    for a, b in [(0, 1), (1, 0)]:  # FAKE: make leg 2 steeper than 1 in 12, with no other way round
        network.edges[a, b, 0].update(grade=0.12 if a == 0 else -0.12, grade_abs=0.12)
    plan = to_plan(build_plan(network, PLACES, "wheelchair", VENUES, HOME), "wheelchair", "coffee")
    assert [bool(p.cannot_use) for p in plan.route_pieces] == [False, True, False]
    assert "1 in 12" in plan.route_pieces[1].cannot_use[0]


def test_the_page_gets_the_ordinary_shortest_way_and_both_lengths():
    built = build_plan(fake_network(), PLACES, "wheelchair", VENUES, HOME)
    plan = to_plan(built, "wheelchair", "coffee")
    assert plan.ordinary_route.length_m == sum(leg.summary.shortest_length_m for leg in built.legs)
    assert plan.ordinary_route.line == [HOME] + [(v.lat, v.lon) for v in VENUES]  # only one way in the fake network
    assert (plan.length_m, plan.flights_of_steps, plan.ordinary_route.flights_of_steps) == (1500, 0, 0)


def test_one_warning_per_street_the_profile_cant_use():
    network = fake_network()
    for a, b in [(0, 1), (1, 0), (1, 2), (2, 1)]:  # FAKE: legs 2 and 3 steeper than 1 in 12, both "Steep Street"
        network.edges[a, b, 0].update(grade=0.10 if a < b else -0.10, grade_abs=0.10, name="Steep Street")
    plan = to_plan(build_plan(network, PLACES, "wheelchair", VENUES, HOME), "wheelchair", "coffee")
    assert [(w.label, abs(w.slope_percent)) for w in plan.warnings] == [("Steep Street: slope over 1 in 12 (10%)", 10.0)]


def test_the_page_gets_a_verdict_and_what_to_expect():
    plan = to_plan(build_plan(fake_network(), PLACES, "wheelchair", VENUES, HOME), "wheelchair", "coffee")
    assert plan.verdict.headline in ("Manageable on your own", "Manageable with help")
    assert [f.label for f in plan.expect][0] == "Distance and time"
