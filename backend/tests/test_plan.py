"""Tests for POST /api/plan.

Run from the backend folder:
    uv run python -m pytest
"""

import networkx as nx
import pytest

from backend.fake_plan import STOP_IDS, legs_between, stop_venues
from backend.planner import get_planner
from backend.router.network import NETWORK_FILE, get_network, load_network
from backend.schemas import CHECKLIST_ITEMS, Checklist, ChecklistAnswer, Facility, Plan, Score, Venue
from backend.venues import Places, get_places, load_places

REQUEST = {"profile": "wheelchair", "text": "Coffee near the cathedral, then the library, station by 4"}


def fake_venue(i: int, venue_id: str) -> Venue:
    """FAKE: a made-up venue with the stop's id, 500 m apart, with a step at the entrance and
    everything else fine (so it matters to a wheelchair user, not to a blind / low vision user)."""
    answers = {item: ChecklistAnswer(answer="no" if item == "step_free_entrance" else "yes", reason="fake")
               for item in CHECKLIST_ITEMS}
    return Venue(id=venue_id, name=f"Fake {venue_id}", type="cafe", lat=54.77 + i * 0.0045, lon=-1.58,
                 osm="node/1", checklist=Checklist(answers=answers, model="fake", checked_by="Team member"))


@pytest.fixture(autouse=True)
def use_fake_network_and_places(app):
    """FAKE: every test here uses made-up venues with the stops' ids, joined by straight flat
    footpaths, instead of loading real Durham."""
    venues = [fake_venue(i, venue_id) for i, venue_id in enumerate(STOP_IDS)]
    graph = nx.MultiDiGraph(crs="epsg:4326")
    for i, v in enumerate(venues):
        graph.add_node(i, y=v.lat, x=v.lon)
    for i in range(len(venues) - 1):
        piece = {"length": 500.0, "highway": "footway", "surface": "asphalt", "slope_sure": True,
                 "grade": 0.0, "grade_abs": 0.0, "busy_road_m": 500.0, "bench_m": 0.0}
        graph.add_edge(i, i + 1, key=0, **piece)
        graph.add_edge(i + 1, i, key=0, **piece)
    toilets = [Facility(kind="toilets", osm="node/2", lat=v.lat, lon=v.lon, wheelchair="yes") for v in venues]
    app.dependency_overrides[get_network] = lambda: graph
    app.dependency_overrides[get_places] = lambda: Places(venues=venues, facilities=toilets)


def test_plan_has_stops_route_and_score(client):
    response = client.post("/api/plan", json=REQUEST)
    assert response.status_code == 200
    plan = response.json()
    assert len(plan["stops"]) >= 2
    assert len(plan["route"]) >= 2
    assert 0 <= plan["score"]["percent"] <= 100
    assert 0 <= plan["score"]["sure_percent"] <= 100
    assert plan["score"]["reasons"]


def test_the_score_is_the_real_score_with_a_breakdown_of_legs_venues_and_the_whole_day(client):
    score = client.post("/api/plan", json=REQUEST).json()["score"]
    kinds = [part["kind"] for part in score["parts"]]
    assert kinds == ["venue", "leg", "venue", "leg", "venue", "day"]
    assert score["percent"] == min(p["percent"] for p in score["parts"] if p["percent"] is not None)


def test_the_same_request_scores_differently_for_each_profile(client):
    wheelchair = client.post("/api/plan", json=REQUEST).json()["score"]
    blind = client.post("/api/plan", json={**REQUEST, "profile": "blind_low_vision"}).json()["score"]
    assert wheelchair["percent"] < blind["percent"]  # the fake venues have a step at the entrance
    assert any("a step at the entrance" in r for r in wheelchair["reasons"])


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
            score=Score(percent=99, sure_percent=99, reasons=["from the test planner"], band="good"),
        )

    app.dependency_overrides[get_planner] = lambda: test_planner
    plan = client.post("/api/plan", json=REQUEST).json()
    assert plan["score"]["reasons"] == ["from the test planner"]


@pytest.mark.skipif(not NETWORK_FILE.exists(), reason="run backend.router.build_graph first")
def test_real_route_line_changes_with_the_profile():
    network, venues = load_network(), stop_venues(load_places())
    wheelchair = [p for leg in legs_between(network, "wheelchair", venues) for p in leg.line()]
    blind = [p for leg in legs_between(network, "blind_low_vision", venues) for p in leg.line()]
    assert len(wheelchair) > 10 and len(blind) > 10  # follows the streets, not a few hand-typed points
    assert wheelchair != blind
