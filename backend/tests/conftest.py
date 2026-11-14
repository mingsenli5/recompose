"""Shared set-up for the tests: pytest finds this file by itself."""

import networkx as nx
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.router.network import get_network


@pytest.fixture
def app():
    """A fresh app for each test, so one test's fakes can't leak into another."""
    return create_app()


@pytest.fixture
def client(app):
    """A pretend browser that calls the app's routes without starting a server."""
    return TestClient(app)


# ---- A small fake network for POST /api/route (FAKE: made up, not real Durham streets).
# A to B is 60 m by 7 steps on "Owengate", or 300 m round by C on "Palace Green".

FAKE_POINTS = {"A": (54.770, -1.580), "B": (54.770, -1.579), "C": (54.772, -1.5795)}


@pytest.fixture
def fake_network(app):
    """Swap the real Durham network for the small fake one, for this test only."""
    graph = nx.MultiDiGraph(crs="epsg:4326")
    for name, (lat, lon) in FAKE_POINTS.items():
        graph.add_node(name, y=lat, x=lon)
    for u, v, length, tags in [
        ("A", "B", 60, {"highway": "steps", "name": "Owengate", "step_count": "7"}),
        ("A", "C", 150, {"highway": "footway", "name": "Palace Green"}),
        ("C", "B", 150, {"highway": "footway", "name": "Palace Green"}),
    ]:
        piece = {"length": length, "surface": "asphalt", "slope_sure": True, "grade": 0.0, "grade_abs": 0.0,
                 "busy_road_m": 500.0, "bench_m": 0.0, **tags}
        graph.add_edge(u, v, key=0, **piece)
        graph.add_edge(v, u, key=0, **piece)
    app.dependency_overrides[get_network] = lambda: graph
    return graph
