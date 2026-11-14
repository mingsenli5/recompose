"""Tests for add_bench_distance, using a small fake network. No internet needed."""

import networkx as nx
import pytest
from shapely.geometry import LineString  # comes with OSMnx

from backend.router.benches import add_bench_distance

LAT = 54.77
M_PER_DEGREE_LAT = 111_200  # roughly, so 0.0009 degrees north is about 100 m


def north(metres):
    return LAT + metres / M_PER_DEGREE_LAT


def fake_network():
    """Three footpaths running east-west, and one that bends:
    - 'on' runs right past the bench,
    - 'far' runs parallel 100 m north of it,
    - 'dips' has both ends 200 m north, but bends down to 10 m from the bench in its middle."""
    graph = nx.MultiDiGraph(crs="epsg:4326")
    points = {
        "o1": (LAT, -1.580), "o2": (LAT, -1.570),
        "f1": (north(100), -1.580), "f2": (north(100), -1.570),
        "d1": (north(200), -1.580), "d2": (north(200), -1.570),
    }
    for name, (y, x) in points.items():
        graph.add_node(name, y=y, x=x)
    graph.add_edge("o1", "o2", key=0, highway="footway", length=650)
    graph.add_edge("f1", "f2", key=0, highway="footway", length=650)
    dip = LineString([(-1.580, north(200)), (-1.575, north(10)), (-1.570, north(200))])
    graph.add_edge("d1", "d2", key=0, highway="footway", length=800, geometry=dip)
    return graph


# One bench in the middle of the 'on' path, a toilet right next to the 'far' path.
FACILITIES = [
    {"kind": "bench", "osm": "node/1", "lat": LAT, "lon": -1.575, "name": None, "wheelchair": None},
    {"kind": "toilets", "osm": "node/2", "lat": north(100), "lon": -1.575, "name": None, "wheelchair": "yes"},
]


def test_distances_to_the_bench():
    graph = fake_network()
    add_bench_distance(graph, FACILITIES)
    assert graph["o1"]["o2"][0]["bench_m"] < 1  # passes right by it
    assert abs(graph["f1"]["f2"][0]["bench_m"] - 100) < 5  # a toilet is not somewhere to sit


def test_distance_is_measured_from_the_whole_line_not_just_its_ends():
    graph = fake_network()
    add_bench_distance(graph, FACILITIES)
    assert abs(graph["d1"]["d2"][0]["bench_m"] - 10) < 3  # ends 200 m away, middle 10 m


def test_picnic_tables_count_as_somewhere_to_sit():
    graph = fake_network()
    table = {"kind": "picnic_table", "osm": "way/3", "lat": north(100), "lon": -1.575, "name": None, "wheelchair": None}
    add_bench_distance(graph, [table])
    assert graph["f1"]["f2"][0]["bench_m"] < 1


def test_no_benches_at_all_is_an_error_not_a_silent_zero():
    with pytest.raises(ValueError):
        add_bench_distance(fake_network(), [FACILITIES[1]])
