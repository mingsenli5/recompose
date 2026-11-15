"""Tests for the 4 profiles' cost rules, on small fake networks. No internet needed.

Each fake network has a start A, an end B, and two ways between them: a short one with
something hard on it, and a longer one without. The test checks which way each profile takes.
"""

import networkx as nx
import pytest

from backend.router.profiles import (
    BEEPS_OR_VIBRATES, NO_SIGNALS, SIGNALS, WALKING_BENCH_WITHIN_M, cost_weight, crossing_kind, piece_extras,
)


def add_path(graph, u, v, length, grade=0.0, **tags):
    """Add a piece of path both ways (the slope flips sign going back), with harmless defaults:
    flat, far from busy roads, a bench right beside it."""
    piece = {"length": length, "highway": "footway", "busy_road_m": 500.0, "bench_m": 0.0, **tags}
    graph.add_edge(u, v, key=0, grade=grade, grade_abs=abs(grade), **piece)
    graph.add_edge(v, u, key=0, grade=-grade, grade_abs=abs(grade), **piece)


def two_ways(short: dict, long_m: float = 2000, short_m: float = 10, point_tags: dict | None = None):
    """A -> S -> B is short (with the tags in 'short'); A -> L -> B is long and plain.
    point_tags go on S, the point in the middle of the short way (e.g. a crossing)."""
    graph = nx.MultiDiGraph(crs="epsg:4326")
    graph.add_nodes_from(["A", "L", "B"])
    graph.add_node("S", **(point_tags or {}))
    add_path(graph, "A", "S", short_m / 2, **short)
    add_path(graph, "S", "B", short_m / 2, **short)
    add_path(graph, "A", "L", long_m / 2)
    add_path(graph, "L", "B", long_m / 2)
    return graph


def route(graph, profile):
    return nx.shortest_path(graph, "A", "B", weight=cost_weight(graph, profile))


def pieces_on(graph, path):
    return [graph[u][v][0] for u, v in zip(path, path[1:])]


# ---- Wheelchair

def test_wheelchair_never_uses_steps_even_when_much_shorter():
    graph = two_ways({"highway": "steps"}, short_m=10, long_m=5000)
    assert route(graph, "wheelchair") == ["A", "L", "B"]


def test_wheelchair_never_uses_a_path_over_its_slope_limit():
    graph = two_ways({"grade": 0.09}, short_m=10, long_m=5000)  # 9%, just over 1 in 12
    path = route(graph, "wheelchair")
    assert path == ["A", "L", "B"]
    assert all(p["grade_abs"] <= 1 / 12 for p in pieces_on(graph, path))


@pytest.mark.parametrize("point", [{"barrier": "stile"}, {"barrier": "kissing_gate"}, {"kerb": "raised"}])
def test_wheelchair_never_passes_stiles_kissing_gates_or_raised_kerbs(point):
    graph = two_ways({}, short_m=10, long_m=5000, point_tags=point)
    assert route(graph, "wheelchair") == ["A", "L", "B"]


def test_wheelchair_has_no_route_if_steps_are_the_only_way():
    graph = nx.MultiDiGraph()
    add_path(graph, "A", "B", 10, highway="steps")
    with pytest.raises(nx.NetworkXNoPath):
        route(graph, "wheelchair")


def test_wheelchair_avoids_cobbles_when_the_detour_is_short_enough():
    # 100 m of cobbles counts as 300 m, so a 250 m detour wins, but a 400 m one doesn't.
    assert route(two_ways({"surface": "sett"}, short_m=100, long_m=250), "wheelchair") == ["A", "L", "B"]
    assert route(two_ways({"surface": "sett"}, short_m=100, long_m=400), "wheelchair") == ["A", "S", "B"]


# ---- Walking aid / limited energy

def test_walking_route_passes_a_bench_every_so_often_where_one_exists():
    # The short way has no bench near it; the way past benches is a bit longer.
    graph = two_ways({"bench_m": 200.0}, short_m=400, long_m=500)
    path = route(graph, "walking_limited_energy")
    assert path == ["A", "L", "B"]
    assert all(p["bench_m"] <= WALKING_BENCH_WITHIN_M for p in pieces_on(graph, path))


def test_walking_still_goes_without_benches_when_there_is_no_other_way():
    graph = nx.MultiDiGraph()
    add_path(graph, "A", "B", 400, bench_m=300.0)
    assert route(graph, "walking_limited_energy") == ["A", "B"]


def test_walking_uphill_costs_more_than_downhill():
    graph = nx.MultiDiGraph()
    add_path(graph, "A", "B", 100, grade=0.06)  # uphill from A to B (under 1 in 12, so no steep warning)
    weight = cost_weight(graph, "walking_limited_energy")
    assert weight("A", "B", graph["A"]["B"]) == pytest.approx(160)  # 6% uphill counts 1.6 times
    assert weight("B", "A", graph["B"]["A"]) == 100  # downhill: no extra


def test_walking_steps_without_a_handrail_cost_more():
    with_rail = two_ways({"highway": "steps", "handrail": "yes"}, short_m=100, long_m=400)
    no_rail = two_ways({"highway": "steps"}, short_m=100, long_m=400)
    assert route(with_rail, "walking_limited_energy") == ["A", "S", "B"]  # 300 m < 400 m
    assert route(no_rail, "walking_limited_energy") == ["A", "L", "B"]  # 500 m > 400 m


# ---- Blind / low vision

def test_crossing_kinds():
    assert crossing_kind({}) is None
    assert crossing_kind({"highway": "traffic_signals"}) is None  # car lights at a junction
    assert crossing_kind({"highway": "crossing", "traffic_signals:sound": "yes"}) == BEEPS_OR_VIBRATES
    assert crossing_kind({"crossing": "traffic_signals", "traffic_signals:vibration": "yes"}) == BEEPS_OR_VIBRATES
    assert crossing_kind({"crossing": "traffic_signals"}) == SIGNALS
    assert crossing_kind({"highway": "crossing", "crossing": "uncontrolled"}) == NO_SIGNALS
    assert crossing_kind({"highway": "crossing"}) == NO_SIGNALS  # kind unknown


def test_blind_route_prefers_a_crossing_with_sound_signals_where_there_is_a_choice():
    graph = two_ways({}, short_m=100, long_m=200, point_tags={"highway": "crossing", "crossing": "uncontrolled"})
    graph.add_node("L", highway="crossing", crossing="traffic_signals", **{"traffic_signals:sound": "yes"})
    assert route(graph, "blind_low_vision") == ["A", "L", "B"]
    # ...while the ordinary shortest route would take the crossing with no lights.
    assert nx.shortest_path(graph, "A", "B", weight="length") == ["A", "S", "B"]


def test_blind_route_takes_steps_when_they_are_shorter():
    graph = two_ways({"highway": "steps"}, short_m=100, long_m=200)
    assert route(graph, "blind_low_vision") == ["A", "S", "B"]


# ---- Sensory

def test_sensory_route_stays_further_from_busy_roads_than_the_ordinary_route():
    graph = two_ways({"busy_road_m": 5.0}, short_m=500, long_m=900)
    ordinary = nx.shortest_path(graph, "A", "B", weight="length")
    quiet = route(graph, "sensory")
    closest = lambda path: min(p["busy_road_m"] for p in pieces_on(graph, path))  # noqa: E731
    assert closest(quiet) > closest(ordinary)


@pytest.mark.parametrize("grade, shown", [(0.084, "(8.4%)"), (0.10, "(10%)"), (0.129, "(12.9%)")])
def test_slope_over_the_limit_shows_one_decimal_so_it_never_looks_under_it(grade, shown):
    # 8.4% used to show as "8%", which looks as if it's under the 1 in 12 (8.3%) limit
    piece = {"grade_abs": grade, "length": 10, "highway": "footway", "busy_road_m": 500.0, "bench_m": 0.0}
    reasons = [e.reason for e in piece_extras("wheelchair", piece, {})]
    assert f"slope over 1 in 12 {shown}" in reasons
