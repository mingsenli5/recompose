"""Tests for the venue and facility addresses, on the fake lists in conftest.py. No internet needed."""


def test_all_venues_and_one_type(client, fake_places):
    assert len(client.get("/api/venues").json()) == 3
    cafes = client.get("/api/venues", params={"type": "cafe"}).json()
    assert [v["id"] for v in cafes] == ["cafe-a", "cafe-b"]


def test_venues_near_a_point_nearest_first(client, fake_places):
    found = client.get("/api/venues/near", params={"lat": 54.77, "lon": -1.58, "within_m": 300}).json()
    assert [f["venue"]["id"] for f in found] == ["cafe-a", "library"]  # cafe-b is 1.1 km north
    assert found[0]["distance_m"] == 0


def test_venues_near_with_a_type(client, fake_places):
    found = client.get("/api/venues/near", params={"lat": 54.77, "lon": -1.58, "type": "library"}).json()
    assert [f["venue"]["id"] for f in found] == ["library"]


def test_facilities_near_a_route(client, fake_places):
    line = [[54.7700, -1.5810], [54.7700, -1.5780]]
    found = client.post("/api/facilities/near-route", json={"line": line, "within_m": 50, "kind": "toilets"}).json()
    assert [f["facility"]["kind"] for f in found] == ["toilets"]
    assert found[0]["facility"]["wheelchair"] == "yes"


def test_bad_requests_are_refused(client, fake_places):
    assert client.get("/api/venues", params={"type": "casino"}).status_code == 422
    assert client.get("/api/venues/near", params={"lat": 54.77}).status_code == 422  # no lon
    assert client.get("/api/venues/near", params={"lat": 54.77, "lon": -1.58, "within_m": 0}).status_code == 422
    assert client.post("/api/facilities/near-route", json={"line": []}).status_code == 422
