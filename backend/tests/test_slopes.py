"""Tests for add_slopes, using small fake streets. No internet needed."""

import networkx as nx

from backend.router.slopes import add_slopes


def fake_hill(pieces=12, piece_m=5, true_slope=0.10, name="Hill Street"):
    """A straight street of short pieces on an even 10% hill, with heights rounded to whole
    metres like the real height data. Both directions, as on the real walking network."""
    graph = nx.MultiDiGraph()
    for i in range(pieces + 1):
        graph.add_node(i, elevation=float(round(true_slope * i * piece_m)))
    for i in range(pieces):
        graph.add_edge(i, i + 1, length=piece_m, name=name, highway="residential")
        graph.add_edge(i + 1, i, length=piece_m, name=name, highway="residential")
    return graph


def raw_grade(graph, u, v):
    return (graph.nodes[v]["elevation"] - graph.nodes[u]["elevation"]) / graph[u][v][0]["length"]


def test_short_pieces_get_the_hills_slope_not_noise():
    graph = fake_hill()
    # Without the 30 m rule, rounding makes some 5 m pieces look like 20% and others flat.
    assert max(abs(raw_grade(graph, i, i + 1)) for i in range(12)) >= 0.2
    add_slopes(graph)
    for i in range(12):
        piece = graph[i][i + 1][0]
        assert abs(piece["grade"] - 0.10) <= 0.035  # rounding to whole metres over 30 m: at most 1/30
        assert piece["slope_sure"]
        assert piece["slope_measured_m"] >= 30


def test_downhill_direction_is_negative():
    graph = fake_hill()
    add_slopes(graph)
    assert graph[6][5][0]["grade"] < 0
    assert graph[5][6][0]["grade"] > 0


def test_short_piece_on_its_own_is_not_sure():
    graph = nx.MultiDiGraph()
    graph.add_node("a", elevation=40.0)
    graph.add_node("b", elevation=42.0)
    graph.add_edge("a", "b", length=8, name=None, highway="footway")
    add_slopes(graph)
    piece = graph["a"]["b"][0]
    assert piece["slope_measured_m"] == 8
    assert not piece["slope_sure"]


def test_measuring_stops_at_a_different_street():
    graph = fake_hill(pieces=2)  # Hill Street is only 10 m long...
    graph.add_node(99, elevation=50.0)
    graph.add_edge(2, 99, length=100, name="Other Street", highway="residential")  # ...then it turns
    add_slopes(graph)
    assert graph[0][1][0]["slope_measured_m"] == 10  # didn't borrow Other Street's height
    assert not graph[0][1][0]["slope_sure"]


def test_bridges_are_never_sure():
    graph = fake_hill()
    graph[5][6][0]["bridge"] = "yes"
    add_slopes(graph)
    assert not graph[5][6][0]["slope_sure"]
    assert graph[4][5][0]["slope_sure"]
