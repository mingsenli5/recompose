"""Tests for the venue and facility addresses, on the fake lists in conftest.py. No internet needed."""

import pytest

from backend.schemas import Venue, VenuePhoto
from backend.venues import Places, get_places, get_venues_dir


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


# ---- Feature 10: one venue's details, and its photos for the page.

def test_one_venue_by_its_id(client, fake_places):
    venue = client.get("/api/venues/library").json()
    assert venue["id"] == "library" and venue["name"] == "Library"


def test_a_venue_we_dont_have_is_not_found(client, fake_places):
    answer = client.get("/api/venues/oriental-museum")
    assert answer.status_code == 404
    assert answer.json()["detail"] == "We don't have a venue called oriental-museum."


@pytest.fixture
def venue_with_a_photo(app, tmp_path):
    """FAKE: one venue with one listed photo, plus a file in its folder that photos.json doesn't list."""
    folder = tmp_path / "cafe-a"
    folder.mkdir()
    (folder / "door.jpg").write_bytes(b"fake jpeg")
    (folder / "not-listed.jpg").write_bytes(b"not for the page")
    (tmp_path / "venues.json").write_text("[]")
    photo = VenuePhoto(file="door.jpg", author="Someone", licence="CC BY-SA 2.0", date="2014")
    venue = Venue(id="cafe-a", name="Cafe A", type="cafe", lat=54.77, lon=-1.58, osm="node/1", photos=[photo])
    app.dependency_overrides[get_places] = lambda: Places(venues=[venue], facilities=[])
    app.dependency_overrides[get_venues_dir] = lambda: tmp_path


def test_a_listed_photo_is_sent_as_a_picture(client, venue_with_a_photo):
    answer = client.get("/api/venues/cafe-a/photos/door.jpg")
    assert answer.status_code == 200
    assert answer.content == b"fake jpeg"
    assert answer.headers["content-type"] == "image/jpeg"


@pytest.mark.parametrize("path", [
    "/api/venues/cafe-a/photos/not-listed.jpg",  # in the folder, but not in photos.json
    "/api/venues/cafe-a/photos/..%2Fvenues.json",  # trying to climb out of the folder
    "/api/venues/cafe-b/photos/door.jpg",  # a venue we don't have
])
def test_only_photos_listed_for_that_venue_are_sent(client, venue_with_a_photo, path):
    assert client.get(path).status_code == 404
