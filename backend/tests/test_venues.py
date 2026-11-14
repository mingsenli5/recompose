"""Tests for venues.py: loading the files, and the two searches. Small fake lists; no internet needed."""

import json
from collections import Counter

import pytest
from pydantic import ValidationError

from backend.router.network import NETWORK_FILE, load_network
from backend.router.route import plan_route
from backend.schemas import Facility, Venue
from backend.venues import Places, facilities_near_route, find_venues, load_places

LAT, LON = 54.77, -1.58
M_PER_DEGREE_LAT = 111_200  # roughly


def north(metres):
    return LAT + metres / M_PER_DEGREE_LAT


def venue(id, type, metres_north):
    return Venue(id=id, name=id.title(), type=type, lat=north(metres_north), lon=LON, osm="node/1")


def toilet(metres_north, lon=LON):
    return Facility(kind="toilets", osm="node/2", lat=north(metres_north), lon=lon, wheelchair="yes")


PLACES = Places(
    venues=[venue("near-cafe", "cafe", 100), venue("far-cafe", "cafe", 500), venue("library", "library", 50)],
    facilities=[toilet(150), Facility(kind="bench", osm="node/3", lat=north(10), lon=LON)],
)


# ---- find_venues

def test_finds_venues_of_one_type_within_the_distance_nearest_first():
    found = find_venues(PLACES, (LAT, LON), 300, "cafe")
    assert [v.id for v, _ in found] == ["near-cafe"]
    assert abs(found[0][1] - 100) < 2


def test_all_types_when_no_type_is_given():
    assert [v.id for v, _ in find_venues(PLACES, (LAT, LON), 1000)] == ["library", "near-cafe", "far-cafe"]


def test_latitude_and_longitude_are_not_swapped():
    # The trap: map tools mix (lat, lon) and (lon, lat). Swapped, this point would be in the sea off Somalia.
    assert find_venues(PLACES, (north(100), LON), 5, "cafe")[0][0].id == "near-cafe"


# ---- facilities_near_route

def test_finds_facilities_near_any_part_of_the_route_line_not_just_its_corners():
    # The route runs 2 km east-west; the toilet is 150 m north of its middle, far from both ends.
    line = [(LAT, LON - 0.015), (LAT, LON + 0.015)]
    found = facilities_near_route(PLACES, line, 200, "toilets")
    assert len(found) == 1 and abs(found[0][1] - 150) < 3
    assert facilities_near_route(PLACES, line, 100, "toilets") == []


def test_facilities_of_one_kind_only():
    line = [(LAT, LON - 0.001), (LAT, LON + 0.001)]
    assert [f.kind for f, _ in facilities_near_route(PLACES, line, 200)] == ["bench", "toilets"]
    assert [f.kind for f, _ in facilities_near_route(PLACES, line, 200, "bench")] == ["bench"]


def test_a_route_of_one_point_still_works():
    assert len(facilities_near_route(PLACES, [(LAT, LON)], 200, "toilets")) == 1


# ---- Loading the files

def test_a_mistyped_opening_time_is_caught_when_loading(tmp_path):
    bad = venue("cafe", "cafe", 0).model_dump() | {"opening_hours": {"mon": ["9am", "17:00"]}}
    (tmp_path / "venues.json").write_text(json.dumps([bad]))
    (tmp_path / "facilities.json").write_text("[]")
    with pytest.raises(ValidationError, match="opening_hours.mon"):
        load_places(tmp_path / "venues.json", tmp_path / "facilities.json")


def test_two_venues_with_the_same_id_are_refused(tmp_path):
    same = venue("cafe", "cafe", 0).model_dump()
    (tmp_path / "venues.json").write_text(json.dumps([same, same]))
    (tmp_path / "facilities.json").write_text("[]")
    with pytest.raises(ValueError, match="share an id"):
        load_places(tmp_path / "venues.json", tmp_path / "facilities.json")


def test_the_real_venue_list_loads_with_at_least_3_of_each_type():
    places = load_places()
    counts = Counter(v.type for v in places.venues)
    assert all(counts[t] >= 3 for t in ["cafe", "food", "attraction", "library", "shop"])
    assert counts["station"] == 1
    assert Counter(f.kind for f in places.facilities)["toilets"] > 0


# ---- The brief's "Done when", on real Durham data

def test_cafes_within_300_m_of_the_cathedral():
    places = load_places()
    cathedral = next(v for v in places.venues if v.id == "durham-cathedral")
    found = find_venues(places, (cathedral.lat, cathedral.lon), 300, "cafe")
    assert found and all(v.type == "cafe" and d <= 300 for v, d in found)


@pytest.mark.skipif(not NETWORK_FILE.exists(), reason="run backend.router.build_graph first")
def test_toilets_within_200_m_of_a_real_route():
    route = plan_route(load_network(), "wheelchair", (54.7672211, -1.5762136), (54.7799643, -1.5819682))
    found = facilities_near_route(load_places(), route.line(), 200, "toilets")
    assert found and all(f.kind == "toilets" and d <= 200 for f, d in found)
