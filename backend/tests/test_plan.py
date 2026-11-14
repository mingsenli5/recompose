"""Tests for POST /api/plan.

Run from the backend folder:
    uv run python -m pytest
"""

import networkx as nx
import pytest

from backend.fake_plan import STOPS, route_between_stops
from backend.planner import get_planner
from backend.router.network import NETWORK_FILE, get_network, load_network
from backend.schemas import Plan, Score

REQUEST = {"profile": "wheelchair", "text": "Coffee near the cathedral, then the library, station by 4"}


@pytest.fixture(autouse=True)
def use_fake_network(app):
    """FAKE: every test here routes on a tiny network with one point at each stop, joined
    by straight footpaths, instead of loading real Durham."""
    graph = nx.MultiDiGraph(crs="epsg:4326")
    for i, stop in enumerate(STOPS):
        graph.add_node(i, y=stop.lat, x=stop.lon)
    for i in range(len(STOPS) - 1):
        piece = {"length": 500.0, "highway": "footway", "surface": "asphalt", "slope_sure": True,
                 "grade": 0.0, "grade_abs": 0.0, "busy_road_m": 500.0, "bench_m": 0.0}
        graph.add_edge(i, i + 1, key=0, **piece)
        graph.add_edge(i + 1, i, key=0, **piece)
    app.dependency_overrides[get_network] = lambda: graph


def test_plan_has_stops_route_and_score(client):
    response = client.post("/api/plan", json=REQUEST)
    assert response.status_code == 200
    plan = response.json()
    assert len(plan["stops"]) >= 2
    assert len(plan["route"]) >= 2
    assert 0 <= plan["score"]["percent"] <= 100
    assert 0 <= plan["score"]["sure_percent"] <= 100
    assert plan["score"]["reasons"]


def test_profile_and_text_come_back(client):
    plan = client.post("/api/plan", json={"profile": "blind_low_vision", "text": "  library  "}).json()
    assert plan["profile"] == "blind_low_vision"
    assert plan["request_text"] == "library"  # spaces at the ends removed


def test_empty_text_is_refused(client):
    response = client.post("/api/plan", json={"profile": "sensory", "text": "   "})
    assert response.status_code == 422


def test_unknown_profile_is_refused(client):
    response = client.post("/api/plan", json={"profile": "jetpack", "text": "library"})
    assert response.status_code == 422


def test_route_uses_the_planner_it_is_given(app, client):
    """The planner can be swapped for a fake: how feature 9 will test Gemini without a key."""

    def test_planner(profile, text):
        return Plan(
            profile=profile,
            request_text=text,
            stops=[],
            route=[],
            score=Score(percent=99, sure_percent=99, reasons=["from the test planner"]),
        )

    app.dependency_overrides[get_planner] = lambda: test_planner
    plan = client.post("/api/plan", json=REQUEST).json()
    assert plan["score"]["reasons"] == ["from the test planner"]


@pytest.mark.skipif(not NETWORK_FILE.exists(), reason="run backend.router.build_graph first")
def test_real_route_line_changes_with_the_profile():
    network = load_network()
    wheelchair = route_between_stops(network, "wheelchair")
    blind = route_between_stops(network, "blind_low_vision")
    assert len(wheelchair) > 10 and len(blind) > 10  # follows the streets, not a few hand-typed points
    assert wheelchair != blind
