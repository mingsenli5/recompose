"""Tests for POST /api/route, on the small fake network in conftest.py. No internet needed.

Run from the backend folder:
    uv run python -m pytest
"""

from conftest import FAKE_POINTS

A, B, C = (list(FAKE_POINTS[p]) for p in "ABC")


def test_wheelchair_route_goes_round_the_steps(client, fake_network):
    response = client.post("/api/route", json={"profile": "wheelchair", "start": A, "end": B})
    assert response.status_code == 200
    route = response.json()
    assert route["summary"]["flights_of_steps"] == 0
    assert route["summary"]["length_m"] == 300
    assert [p["name"] for p in route["pieces"]] == ["Palace Green", "Palace Green"]
    assert any("Avoided steps on Owengate (7 steps)" in r for r in route["summary"]["reasons"])


def test_blind_route_takes_the_steps(client, fake_network):
    route = client.post("/api/route", json={"profile": "blind_low_vision", "start": A, "end": B}).json()
    assert [p["name"] for p in route["pieces"]] == ["Owengate"]
    assert route["summary"]["reasons"] == ["Same as the ordinary shortest way"]


def test_route_has_a_summary_and_graded_pieces_with_lines(client, fake_network):
    route = client.post("/api/route", json={"profile": "wheelchair", "start": A, "end": B}).json()
    assert route["start"] == A and route["end"] == B
    assert route["pieces"][0]["line"][0] == A and route["pieces"][-1]["line"][-1] == B
    assert {p["grade"] for p in route["pieces"]} <= {"confirmed", "likely", "unknown"}
    assert set(route["summary"]["graded_m"]) == {"confirmed", "likely", "unknown"}


def test_unknown_profile_is_refused(client, fake_network):
    response = client.post("/api/route", json={"profile": "jetpack", "start": A, "end": B})
    assert response.status_code == 422


def test_start_must_be_two_numbers(client, fake_network):
    response = client.post("/api/route", json={"profile": "sensory", "start": [54.77], "end": B})
    assert response.status_code == 422


def test_route_keeps_the_ordinary_shortest_way_with_its_steps(client, fake_network):
    route = client.post("/api/route", json={"profile": "wheelchair", "start": A, "end": B}).json()
    assert route["shortest_line"] == [A, B]  # straight down the steps on Owengate
    assert route["summary"]["shortest_flights_of_steps"] == 1
    assert route["summary"]["flights_of_steps"] == 0


def test_each_piece_says_how_steep_it_is_and_has_details(client, fake_network):
    blind = client.post("/api/route", json={"profile": "blind_low_vision", "start": A, "end": B}).json()
    assert [p["steepness"] for p in blind["pieces"]] == ["steps"]
    assert blind["pieces"][0]["details"][0] == "7 steps, handrail not mapped"
