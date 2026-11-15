"""Tests for router/area.py: the area we cover, i.e. the network's own outline plus a margin.
A small fake network (made up here), and the real one if it has been built. No internet needed."""

import networkx as nx
import pytest

from backend.router.area import AREA_MARGIN_M, covers, outline
from backend.router.network import NETWORK_FILE, load_network

LAT, LON = 54.77, -1.58
M_PER_DEGREE_LAT = 111_200  # roughly
M_PER_DEGREE_LON = 64_200  # roughly, at Durham's latitude


def at(east_m: float, north_m: float) -> tuple[float, float]:
    """(lat, lon) this many metres east and north of the fake square's corner."""
    return LAT + north_m / M_PER_DEGREE_LAT, LON + east_m / M_PER_DEGREE_LON


def fake_square() -> nx.MultiDiGraph:
    """FAKE: four points on the corners of a 1 km square (the outline only needs the points)."""
    graph = nx.MultiDiGraph(crs="epsg:4326")
    for i, (east, north) in enumerate([(0, 0), (1000, 0), (1000, 1000), (0, 1000)]):
        lat, lon = at(east, north)
        graph.add_node(i, y=lat, x=lon)
    return graph


def test_a_point_inside_the_network_is_covered():
    assert covers(fake_square(), *at(500, 500))


def test_a_point_just_outside_the_paths_is_covered_by_the_margin():
    assert covers(fake_square(), *at(500, -AREA_MARGIN_M / 2))


def test_a_point_beyond_the_margin_is_not_covered():
    assert not covers(fake_square(), *at(500, -AREA_MARGIN_M * 3))
    assert not covers(fake_square(), 51.5072, -0.1276)  # London


def test_the_outline_is_a_closed_ring_of_lat_lon_points_for_the_map():
    ring = outline(fake_square())
    assert ring[0] == ring[-1] and len(ring) > 4
    assert all(54 < lat < 55 and -2 < lon < -1 for lat, lon in ring)


@pytest.mark.skipif(not NETWORK_FILE.exists(), reason="run backend.router.build_graph first")
def test_the_real_network_covers_the_centre_but_not_newcastle():
    graph = load_network()
    for lat, lon in [(54.7672211, -1.5762136), (54.7799643, -1.5819682), (54.7735, -1.5765)]:  # TLC, station, cathedral
        assert covers(graph, lat, lon)
    assert not covers(graph, 54.9783, -1.6178)  # Newcastle


# ---- GET /api/area: the outline for the start map (the page draws what the back end checks)

def test_the_area_outline_is_served_for_the_map(client, fake_network):
    response = client.get("/api/area")
    assert response.status_code == 200
    ring = response.json()["outline"]
    assert ring[0] == ring[-1] and len(ring) > 4
