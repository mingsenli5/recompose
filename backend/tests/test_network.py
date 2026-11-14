"""Tests for saving and loading the path network. No internet needed."""

import time

import networkx as nx
import pytest

from backend.router.network import NETWORK_FILE, load_network, save_network


def test_values_come_back_as_they_were_saved(tmp_path):
    graph = nx.MultiDiGraph(crs="epsg:4326")
    graph.add_node(1, x=-1.58, y=54.77, elevation=40.0, elevation_raw=38.0)
    graph.add_node(2, x=-1.57, y=54.77, elevation=41.0, elevation_raw=41.0)
    graph.add_edge(1, 2, key=0, osmid=5, length=30.0, grade=0.0333, grade_abs=0.0333,
                   slope_measured_m=30.0, slope_sure=False, busy_road_m=12.5, bench_m=40.0)
    path = tmp_path / "network.graphml"
    save_network(graph, path)
    piece = load_network(path)[1][2][0]
    assert piece["slope_sure"] is False  # the trap: bool("False") would be True
    assert piece["busy_road_m"] == 12.5
    assert piece["bench_m"] == 40.0
    assert piece["grade"] == 0.0333
    assert load_network(path).nodes[1]["elevation_raw"] == 38.0


@pytest.mark.skipif(not NETWORK_FILE.exists(), reason="run backend.router.build_graph first")
def test_saved_durham_network_is_complete_and_quick_to_load():
    start = time.perf_counter()
    graph = load_network()
    assert time.perf_counter() - start < 3  # feature 4's "Done when": loads in under a few seconds
    for _, _, piece in graph.edges(data=True):
        assert isinstance(piece["grade"], float)
        assert isinstance(piece["slope_sure"], bool)
        assert isinstance(piece["busy_road_m"], float)
        assert isinstance(piece["bench_m"], float)
    for _, point in graph.nodes(data=True):
        assert isinstance(point["elevation"], float)
