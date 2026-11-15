"""Shared set-up for the tests: pytest finds this file by itself."""

from pathlib import Path

import networkx as nx
import pytest
from fastapi.testclient import TestClient

from backend.main import create_app
from backend.place_changes import get_photo_checker
from backend.saved_answers import get_saved_file
from backend.planner import get_chat_maker
from backend.router.network import get_network
from backend.schemas import Facility, Venue
from backend.venues import Places, get_places


@pytest.fixture
def app():
    """A fresh app for each test, so one test's fakes can't leak into another.
    No test ever reaches the real Gemini: it's switched off here (as if there were no key), and tests
    that need Gemini swap in a fake one."""
    app = create_app()
    app.dependency_overrides[get_chat_maker] = lambda: None
    app.dependency_overrides[get_photo_checker] = lambda: None
    # No saved demo answers unless a test gives some (the real file would change what the plan tests get).
    app.dependency_overrides[get_saved_file] = lambda: Path("/nonexistent/saved_answers.json")
    return app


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


# ---- Small fake venue and facility lists for the venue addresses (FAKE: made up, not real Durham).

@pytest.fixture
def fake_places(app):
    """Swap the real venue and facility files for small fake lists, for this test only."""
    places = Places(
        venues=[
            Venue(id="cafe-a", name="Cafe A", type="cafe", lat=54.7700, lon=-1.5800, osm="node/1"),
            Venue(id="cafe-b", name="Cafe B", type="cafe", lat=54.7800, lon=-1.5800, osm="node/2"),
            Venue(id="library", name="Library", type="library", lat=54.7701, lon=-1.5800, osm="node/3"),
        ],
        facilities=[
            Facility(kind="toilets", osm="node/4", lat=54.7701, lon=-1.5790, wheelchair="yes"),
            Facility(kind="bench", osm="node/5", lat=54.7700, lon=-1.5795),
        ],
    )
    app.dependency_overrides[get_places] = lambda: places
    return places
