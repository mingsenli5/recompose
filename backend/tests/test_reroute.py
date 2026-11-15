"""Tests for POST /api/plan/reroute (feature 13): block a part of the route, get the plan re-routed round it
and the detour it costs. A small fake network; no internet or Gemini needed."""

import networkx as nx
import pytest

from backend.router.network import get_network
from backend.schemas import Venue
from backend.venues import Places, get_places

# FAKE: start S, a café C and the station T in a line north, 220 m apart (0.002° of latitude). S to C is
# Main Street (220 m), or round by Back Lane through X (2 x 300 m). C to T is Station Road (no way round).
POINTS = {"S": (54.770, -1.580), "X": (54.771, -1.583), "C": (54.772, -1.580), "T": (54.774, -1.580)}
START = POINTS["S"]


@pytest.fixture(autouse=True)
def fake_durham(app):
    graph = nx.MultiDiGraph(crs="epsg:4326")
    for name, (lat, lon) in POINTS.items():
        graph.add_node(name, y=lat, x=lon)
    for u, v, length, name in [("S", "C", 220, "Main Street"), ("S", "X", 300, "Back Lane"),
                               ("X", "C", 300, "Back Lane"), ("C", "T", 220, "Station Road")]:
        piece = {"length": length, "name": name, "highway": "footway", "surface": "asphalt", "slope_sure": True,
                 "grade": 0.0, "grade_abs": 0.0, "busy_road_m": 500.0, "bench_m": 0.0}
        graph.add_edge(u, v, key=0, **piece)
        graph.add_edge(v, u, key=0, **piece)
    venues = [Venue(id="cafe", name="Fake Café", type="cafe", lat=POINTS["C"][0], lon=POINTS["C"][1], osm="node/1"),
              Venue(id="station", name="Fake Station", type="station", lat=POINTS["T"][0], lon=POINTS["T"][1],
                    osm="node/2")]
    app.dependency_overrides[get_network] = lambda: graph
    app.dependency_overrides[get_places] = lambda: Places(venues=venues, facilities=[])


def reroute(client, blocked, **changes):
    body = {"profile": "wheelchair", "text": "coffee then the station", "start": list(START),
            "venue_ids": ["cafe", "station"], "blocked": blocked, "start_time": "10:00", "start_asked": True,
            "stays": {}, "arrive_by": {}, **changes}
    return client.post("/api/plan/reroute", json=body)


def names(plan):
    return [p["name"] for p in plan["route_pieces"]]


# ---- Feature 13's Done when: switching a barrier on changes the route and shows the extra metres

def test_blocking_a_part_changes_the_route_and_shows_the_extra_metres(client):
    before = reroute(client, []).json()
    assert names(before["plan"]) == ["Main Street", "Station Road"] and before["detour_m"] == 0
    after = reroute(client, ["S|C"]).json()
    assert names(after["plan"]) == ["Back Lane", "Back Lane", "Station Road"]
    assert after["detour_m"] == after["plan"]["length_m"] - before["plan"]["length_m"] == 380
    assert after["detour_minutes"] > 0
    assert after["blocked"] == ["Main Street"]


def test_a_detour_on_a_trip_straight_to_an_end_point_costs_minutes(client):
    """No stops, only the walk to the end ("Go"): the extra 380 m still costs time (it said 0 min)."""
    after = reroute(client, ["S|C"], venue_ids=[], end=list(POINTS["C"])).json()
    assert after["detour_m"] == 380
    assert after["detour_minutes"] > 0


def test_the_times_carry_on_from_the_same_start_and_stays(client):
    plan = reroute(client, ["S|C"], stays={"cafe": 90}).json()["plan"]
    assert plan["timing"]["start"] == "10:00" and plan["timing"]["start_asked"]
    assert plan["stops"][0]["stay_minutes"] == 90


def test_a_deadline_is_still_checked_after_a_detour(client):
    plan = reroute(client, ["S|C"], arrive_by={"station": "10:05"}).json()["plan"]
    assert any(p["kind"] == "deadline" for p in plan["timing"]["problems"])


def test_blocking_the_only_way_says_so(client):
    response = reroute(client, ["C|T"])
    assert response.status_code == 409
    assert "Station Road" in response.json()["detail"] and "no way round" in response.json()["detail"]


def test_a_venue_we_dont_have_is_refused(client):
    assert reroute(client, [], venue_ids=["nowhere"]).status_code == 400


# ---- Easier options for the same day (POST /api/plan/easier)

def test_easier_options_come_back_for_each_stop_in_order(client):
    body = {"profile": "wheelchair", "text": "coffee then the station", "start": list(START),
            "venue_ids": ["cafe", "station"], "blocked": [], "start_time": "10:00", "start_asked": True,
            "stays": {}, "arrive_by": {}}
    answer = client.post("/api/plan/easier", json=body).json()
    assert [(s["venue_id"], s["kind"]) for s in answer["stops"]][1] == ("station", "kept")
    assert answer["stops"][0]["kind"] in ("fine", "none", "swap")
