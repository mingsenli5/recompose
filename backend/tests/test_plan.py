"""Tests for POST /api/plan.

Run from the backend folder:
    uv run python -m pytest
"""

from backend.planner import get_planner
from backend.schemas import Plan, Score

REQUEST = {"profile": "manual_wheelchair", "text": "Coffee near the cathedral, then the library, station by 4"}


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
    plan = client.post("/api/plan", json={"profile": "walking_aid", "text": "  library  "}).json()
    assert plan["profile"] == "walking_aid"
    assert plan["request_text"] == "library"  # spaces at the ends removed


def test_empty_text_is_refused(client):
    response = client.post("/api/plan", json={"profile": "walking_aid", "text": "   "})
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
