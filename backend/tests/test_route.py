"""Tests for plan_route (snap, route, least-steep fallback, reasons) and grade_piece.
Small fake networks; no internet needed."""

import networkx as nx
import pytest

from backend.router.grading import CONFIRMED, LIKELY, UNKNOWN, grade_piece
from backend.router.network import NETWORK_FILE, load_network
from backend.router.route import NoWayRound, plan_route

LAT, LON = 54.77, -1.58
STEP = 0.001  # about 110 m north, or 64 m east


def at(east: float, north: float) -> tuple[float, float]:
    """(lat, lon) of a grid point, e.g. at(2, 0) is two steps east of the corner."""
    return (LAT + north * STEP, LON + east * STEP)


def network(points: dict) -> nx.MultiDiGraph:
    graph = nx.MultiDiGraph(crs="epsg:4326")
    for name, (east, north) in points.items():
        y, x = at(east, north)
        graph.add_node(name, y=y, x=x)
    return graph


def add_path(graph, u, v, length, grade=0.0, **tags):
    """A piece of path both ways, with harmless defaults: flat, sure, tarmac, quiet, by a bench."""
    piece = {"length": length, "highway": "footway", "surface": "asphalt", "slope_sure": True,
             "busy_road_m": 500.0, "bench_m": 0.0, **tags}
    graph.add_edge(u, v, key=0, grade=grade, grade_abs=abs(grade), **piece)
    graph.add_edge(v, u, key=0, grade=-grade, grade_abs=abs(grade), **piece)


# ---- Snap

def test_start_snaps_past_a_dead_end_this_profile_cannot_reach():
    # D is right where we ask to start, but only steps lead to it from A.
    graph = network({"D": (0, 0), "A": (0, 1), "B": (3, 1)})
    add_path(graph, "D", "A", 110, highway="steps")
    add_path(graph, "A", "B", 200)
    wheelchair = plan_route(graph, "wheelchair", at(0, 0), at(3, 1))
    assert wheelchair.start == at(0, 1)  # A, 110 m away
    assert any("starts 111 m from where you asked" in w for w in wheelchair.summary.warnings)
    blind = plan_route(graph, "blind_low_vision", at(0, 0), at(3, 1))
    assert blind.start == at(0, 0)  # steps are fine, so D itself


# ---- Slope limit and fallback

def slope_network(gentle_grade: float):
    """A -> B straight is 10% (over the limit); A -> C -> B is longer at gentle_grade."""
    graph = network({"A": (0, 0), "B": (2, 0), "C": (1, 1)})
    add_path(graph, "A", "B", 130, grade=0.10, name="Station Approach")
    add_path(graph, "A", "C", 150, grade=gentle_grade, name="Back Lane")
    add_path(graph, "C", "B", 150, grade=-gentle_grade, name="Back Lane")
    return graph


def test_wheelchair_takes_the_longer_way_that_stays_within_the_slope_limit():
    route = plan_route(slope_network(0.04), "wheelchair", at(0, 0), at(2, 0))
    assert [p.name for p in route.pieces] == ["Back Lane", "Back Lane"]
    assert route.summary.within_slope_limit
    assert route.summary.steepest_percent <= 100 / 12


def test_wheelchair_gets_the_least_steep_route_and_a_warning_when_nothing_is_within_the_limit():
    # Back Lane is 12%, steeper than Station Approach's 10%, so Station Approach is least steep.
    route = plan_route(slope_network(0.12), "wheelchair", at(0, 0), at(2, 0))
    assert [p.name for p in route.pieces] == ["Station Approach"]
    assert not route.summary.within_slope_limit
    assert any("least steep" in w and "Station Approach" in w for w in route.summary.warnings)


def test_walking_and_blind_have_no_slope_limit():
    route = plan_route(slope_network(0.12), "blind_low_vision", at(0, 0), at(2, 0))
    assert route.summary.within_slope_limit


# ---- Reasons and the line

def steps_network():
    """A -> B by 7 steps on Owengate (60 m), or round by C (300 m)."""
    graph = network({"A": (0, 0), "B": (1, 0), "C": (0.5, 2)})
    add_path(graph, "A", "B", 60, highway="steps", name="Owengate", step_count="7", grade=0.2)
    add_path(graph, "A", "C", 150, name="Palace Green")
    add_path(graph, "C", "B", 150, name="Palace Green")
    return graph


def test_route_says_what_it_avoided_and_what_it_cost():
    route = plan_route(steps_network(), "wheelchair", at(0, 0), at(1, 0))
    reasons = route.summary.reasons
    assert any("Avoided steps on Owengate (7 steps)" in r for r in reasons)
    assert any("240 m longer than the ordinary shortest way (60 m)" in r for r in reasons)
    assert route.summary.shortest_length_m == 60 and route.summary.length_m == 300


def test_same_as_shortest_when_nothing_to_avoid():
    route = plan_route(steps_network(), "blind_low_vision", at(0, 0), at(1, 0))
    assert route.summary.reasons == ["Same as the ordinary shortest way"]
    assert route.summary.flights_of_steps == 1


# ---- What the score (feature 8) needs from each piece

def test_each_piece_says_its_slope_in_the_walking_direction():
    route = plan_route(slope_network(0.04), "wheelchair", at(0, 0), at(2, 0))
    assert [p.slope_percent for p in route.pieces] == [4.0, -4.0]  # up Back Lane, then down


def test_each_piece_says_its_extra_metres_from_the_profile_rules():
    # Walking aid: Station Approach (130 m at 10%, over 1 in 12) counts 3 times (uphill + steep warning), so the
    # route takes Back Lane: 150 m uphill at 4% counts 1.4 times (60 extra metres), then 150 m downhill (none).
    route = plan_route(slope_network(0.04), "walking_limited_energy", at(0, 0), at(2, 0))
    assert [p.name for p in route.pieces] == ["Back Lane", "Back Lane"]
    assert [p.extra_m for p in route.pieces] == [pytest.approx(60), 0]
    assert all(p.cannot_use == [] for p in route.pieces)


def test_a_piece_over_the_limit_on_the_least_steep_route_says_the_profile_cannot_use_it():
    route = plan_route(slope_network(0.12), "wheelchair", at(0, 0), at(2, 0))
    assert any("slope over 1 in 12" in c for c in route.pieces[0].cannot_use)


def test_the_line_runs_from_start_to_end():
    route = plan_route(steps_network(), "wheelchair", at(0, 0), at(1, 0))
    line = route.line()
    assert line[0] == at(0, 0) and line[-1] == at(1, 0)
    assert at(0.5, 2) in line  # goes round by C


# ---- Grading (✅ confirmed / 🟡 likely / ⚪ unknown)

PIECE = {"length": 50, "highway": "footway", "surface": "asphalt", "slope_sure": True,
         "grade": 0.0, "grade_abs": 0.0, "busy_road_m": 500.0, "bench_m": 0.0}


@pytest.mark.parametrize("profile, change, point, expected", [
    ("wheelchair", {}, {}, CONFIRMED),
    ("wheelchair", {"slope_sure": False}, {}, LIKELY),
    ("wheelchair", {"surface": None, "highway": "residential"}, {}, LIKELY),  # roads: usually tarmac
    ("wheelchair", {"surface": None}, {}, UNKNOWN),  # a footpath could be anything
    ("wheelchair", {}, {"highway": "crossing"}, LIKELY),  # kerb not mapped
    ("wheelchair", {}, {"highway": "crossing", "kerb": "lowered"}, CONFIRMED),
    ("walking_limited_energy", {"surface": None}, {}, LIKELY),
    ("walking_limited_energy", {"highway": "steps"}, {}, LIKELY),  # handrail not mapped
    ("blind_low_vision", {"slope_sure": False, "surface": None}, {}, CONFIRMED),  # not what matters here
    ("blind_low_vision", {}, {"highway": "crossing"}, UNKNOWN),
    ("blind_low_vision", {}, {"highway": "crossing", "tactile_paving": "yes"}, LIKELY),
    ("blind_low_vision", {}, {"highway": "crossing", "traffic_signals:sound": "yes"}, CONFIRMED),
    ("sensory", {}, {}, LIKELY),  # quiet is estimated, never confirmed
])
def test_grades(profile, change, point, expected):
    piece = {**PIECE, **change}
    piece = {k: v for k, v in piece.items() if v is not None}
    grade, notes = grade_piece(profile, piece, point)
    assert grade == expected
    assert bool(notes) == (expected != CONFIRMED)  # every grade below ✅ says why


def test_unknown_crossings_show_up_as_warnings():
    graph = network({"A": (0, 0), "X": (1, 0), "B": (2, 0)})
    graph.nodes["X"]["highway"] = "crossing"
    add_path(graph, "A", "X", 60, name="North Road")
    add_path(graph, "X", "B", 60, name="North Road")
    route = plan_route(graph, "blind_low_vision", at(0, 0), at(2, 0))
    assert [p.grade for p in route.pieces] == [UNKNOWN, CONFIRMED]
    assert route.summary.graded_m == {CONFIRMED: 60, LIKELY: 0, UNKNOWN: 60}
    assert any(w.startswith("Not known: crossing with no tactile paving") for w in route.summary.warnings)


# ---- The real Durham network

@pytest.mark.skipif(not NETWORK_FILE.exists(), reason="run backend.router.build_graph first")
def test_tlc_to_station_gives_a_different_route_for_each_profile():
    graph = load_network()
    tlc, station = (54.7672211, -1.5762136), (54.7799643, -1.5819682)
    routes = {p: plan_route(graph, p, tlc, station)
              for p in ["wheelchair", "walking_limited_energy", "blind_low_vision", "sensory"]}
    lines = {tuple(r.line()) for r in routes.values()}
    assert len(lines) == 4
    assert routes["wheelchair"].summary.flights_of_steps == 0


# ---- Feature 20: gradients from the DfT's Inclusive Mobility guide, section 3.2
# (1 in 12 = 8.3% is the wheelchair maximum; 1 in 20 = 5% is preferred)

def one_or_two_ways(steep_grade: float, steep_name="Steep Hill", other_grade: float | None = 0.0):
    """A -> B straight is 100 m at steep_grade; A -> C -> B is 500 m at other_grade (None: no other way)."""
    graph = network({"A": (0, 0), "B": (2, 0), "C": (1, 1)})
    add_path(graph, "A", "B", 100, grade=steep_grade, name=steep_name)
    if other_grade is not None:
        add_path(graph, "A", "C", 250, grade=other_grade, name="Flat Lane")
        add_path(graph, "C", "B", 250, grade=-other_grade, name="Flat Lane")
    return graph


def test_wheelchair_never_uses_a_piece_over_1_in_12_where_a_route_under_it_exists():
    route = plan_route(one_or_two_ways(0.085), "wheelchair", at(0, 0), at(2, 0))  # 8.5%: just over 1 in 12
    assert [p.name for p in route.pieces] == ["Flat Lane", "Flat Lane"]
    assert route.summary.within_slope_limit


def test_a_1_in_20_to_1_in_12_piece_on_a_wheelchair_route_gives_a_warning_and_costs_extra():
    route = plan_route(one_or_two_ways(0.07, other_grade=None), "wheelchair", at(0, 0), at(2, 0))  # 7%
    assert route.summary.within_slope_limit
    assert any("over 1 in 20" in w and "Steep Hill" in w for w in route.summary.warnings)
    assert route.pieces[0].extra_m == pytest.approx(200)  # counts 3 times its 100 m
    assert route.pieces[0].cannot_use == []


def test_under_1_in_20_gives_no_slope_warning_for_a_wheelchair():
    route = plan_route(one_or_two_ways(0.04, other_grade=None), "wheelchair", at(0, 0), at(2, 0))
    assert not any("1 in" in w for w in route.summary.warnings)


def test_over_1_in_12_on_a_walking_route_gives_a_warning_but_is_allowed():
    route = plan_route(one_or_two_ways(0.10, other_grade=None), "walking_limited_energy", at(0, 0), at(2, 0))
    assert route.pieces[0].cannot_use == []
    assert any("over 1 in 12" in w and "Steep Hill" in w for w in route.summary.warnings)


def test_under_1_in_12_gives_no_slope_warning_for_walking():
    route = plan_route(one_or_two_ways(0.08, other_grade=None), "walking_limited_energy", at(0, 0), at(2, 0))
    assert not any("1 in" in w for w in route.summary.warnings)


def test_the_least_steep_fallback_names_the_1_in_12_limit():
    route = plan_route(slope_network(0.12), "wheelchair", at(0, 0), at(2, 0))
    assert any("1 in 12 (8.3%) slope limit" in w for w in route.summary.warnings)


# ---- Feature 13: blocking a part (e.g. roadworks) re-routes round it

def test_each_piece_knows_which_bit_of_path_it_is():
    route = plan_route(slope_network(0.0), "blind_low_vision", at(0, 0), at(2, 0))
    assert [p.edge for p in route.pieces] == ["A|B"]


def test_a_blocked_part_is_routed_round_in_both_directions():
    graph = slope_network(0.0)  # A -> B straight on Station Approach, or round by Back Lane
    there = plan_route(graph, "blind_low_vision", at(0, 0), at(2, 0), blocked={"A|B"})
    back = plan_route(graph, "blind_low_vision", at(2, 0), at(0, 0), blocked={"A|B"})
    assert [p.name for p in there.pieces] == [p.name for p in back.pieces] == ["Back Lane", "Back Lane"]


def test_blocking_the_only_way_says_there_is_no_way_round():
    graph = network({"A": (0, 0), "B": (2, 0)})
    add_path(graph, "A", "B", 130, name="Station Approach")
    with pytest.raises(NoWayRound):
        plan_route(graph, "blind_low_vision", at(0, 0), at(2, 0), blocked={"A|B"})
