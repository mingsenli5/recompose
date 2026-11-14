"""Tests for add_busy_road_distance, using a small fake network. No internet needed."""

import networkx as nx
from shapely.geometry import LineString  # comes with OSMnx

from backend.router.busy_roads import add_busy_road_distance

LAT = 54.77
M_PER_DEGREE_LAT = 111_200  # roughly, so 0.0009 degrees north is about 100 m


def fake_network():
    """A main road running east-west, and three footpaths:
    - 'touching' starts on the main road,
    - 'far' runs parallel 100 m north of it,
    - 'dips' has both ends 200 m north, but bends down to 10 m from the road in its middle."""
    graph = nx.MultiDiGraph(crs="epsg:4326")
    north = lambda metres: LAT + metres / M_PER_DEGREE_LAT  # noqa: E731
    points = {
        "r1": (LAT, -1.580), "r2": (LAT, -1.570),
        "t2": (north(50), -1.575),
        "f1": (north(100), -1.580), "f2": (north(100), -1.570),
        "d1": (north(200), -1.580), "d2": (north(200), -1.570),
    }
    for name, (y, x) in points.items():
        graph.add_node(name, y=y, x=x)
    graph.add_edge("r1", "r2", key=0, highway="primary", length=650)
    graph.add_edge("r1", "t2", key=0, highway="footway", length=80)
    graph.add_edge("f1", "f2", key=0, highway="footway", length=650)
    dip = LineString([(-1.580, north(200)), (-1.575, north(10)), (-1.570, north(200))])
    graph.add_edge("d1", "d2", key=0, highway="footway", length=800, geometry=dip)
    return graph


def test_distances_to_the_main_road():
    graph = fake_network()
    add_busy_road_distance(graph)
    assert graph["r1"]["r2"][0]["busy_road_m"] == 0  # the main road itself
    assert graph["r1"]["t2"][0]["busy_road_m"] == 0  # starts on it
    assert abs(graph["f1"]["f2"][0]["busy_road_m"] - 100) < 5


def test_distance_is_measured_from_the_whole_line_not_just_its_ends():
    graph = fake_network()
    add_busy_road_distance(graph)
    # Both ends are 200 m away, but the middle comes within 10 m.
    assert abs(graph["d1"]["d2"][0]["busy_road_m"] - 10) < 3
