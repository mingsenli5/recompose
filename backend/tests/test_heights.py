"""Tests for add_heights' saved file: a rebuild must not need the internet. No internet used."""

import json

import networkx as nx

from backend.router import heights


def tiny_graph():
    graph = nx.MultiDiGraph()
    graph.add_node(1, y=54.77, x=-1.58)
    graph.add_node(2, y=54.78, x=-1.57)
    return graph


def test_saved_heights_are_used_without_asking_the_service(tmp_path, monkeypatch):
    cache = tmp_path / "heights.json"
    cache.write_text(json.dumps({"1": 40.0, "2": 55.0}))

    def no_internet(points):
        raise AssertionError("asked Open Topo Data although every height was saved")

    monkeypatch.setattr(heights, "fetch_heights", no_internet)
    graph = tiny_graph()
    heights.add_heights(graph, cache)
    assert graph.nodes[1]["elevation"] == 40.0
    assert graph.nodes[2]["elevation"] == 55.0


def test_only_missing_points_are_fetched_and_then_saved(tmp_path, monkeypatch):
    cache = tmp_path / "heights.json"
    cache.write_text(json.dumps({"1": 40.0}))
    asked = []

    def fake_service(points):
        asked.extend(points)
        return [99.0] * len(points)

    monkeypatch.setattr(heights, "fetch_heights", fake_service)
    monkeypatch.setattr(heights, "PAUSE_S", 0)
    graph = tiny_graph()
    heights.add_heights(graph, cache)
    assert asked == [(54.78, -1.57)]  # only point 2
    assert graph.nodes[2]["elevation"] == 99.0
    assert json.loads(cache.read_text()) == {"1": 40.0, "2": 99.0}
