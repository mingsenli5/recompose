"""Tests for venue_photos.py (adding picked photos to a venue's folder). FAKE Commons and downloads;
no internet needed."""

import json

import cv2
import numpy as np
import pytest

from backend.venue_photos import add_commons, add_own, file_name

CANDIDATE = {"title": "File:Vennels Cafe, Durham - geograph.org.uk - 3841582.jpg",
             "page_url": "https://commons.example/vennels", "image_url": "https://upload.example/full.jpg",
             "thumb_url": "https://thumb.example/small.jpg", "author": "Jim Barton", "licence": "CC BY-SA 2.0",
             "licence_url": "https://creativecommons.org/licenses/by-sa/2.0", "date": "2014-02-07",
             "lat": 54.7763, "lon": -1.5754, "distance_m": 9, "found_by": "near"}


@pytest.fixture
def folders(tmp_path):
    cache, venues = tmp_path / "cache", tmp_path / "venues"
    cache.mkdir(), venues.mkdir()
    undated = CANDIDATE | {"title": "File:Old door.JPG", "date": None}
    (cache / "vennels.json").write_text(json.dumps([CANDIDATE, undated]))
    return cache, venues


def fakes():
    downloads = []

    def get(params):
        return {"query": {"pages": [{"imageinfo": [{"thumburl": f"https://thumb.example/1600px-{params['titles']}"}]}]}}

    def fetch(url):
        downloads.append(url)
        return b"photo bytes"
    return get, fetch, downloads


def test_a_picked_photo_is_saved_with_its_credit(folders):
    cache, venues = folders
    get, fetch, downloads = fakes()
    assert add_commons("vennels", [1], venues, cache, get, fetch) == ["vennels-cafe-durham-geograph-org-uk-3841582.jpg"]
    assert downloads == [f"https://thumb.example/1600px-{CANDIDATE['title']}"]  # the 1600 px copy, not the original
    [photo] = json.loads((venues / "vennels" / "photos.json").read_text())
    assert photo == {"file": "vennels-cafe-durham-geograph-org-uk-3841582.jpg", "author": "Jim Barton",
                     "licence": "CC BY-SA 2.0", "licence_url": "https://creativecommons.org/licenses/by-sa/2.0",
                     "date": "2014-02-07", "source_url": "https://commons.example/vennels"}


def test_adding_the_same_photo_twice_does_nothing(folders):
    cache, venues = folders
    get, fetch, downloads = fakes()
    add_commons("vennels", [1], venues, cache, get, fetch)
    assert add_commons("vennels", [1], venues, cache, get, fetch) == []
    assert len(downloads) == 1
    assert len(json.loads((venues / "vennels" / "photos.json").read_text())) == 1


def test_a_photo_with_no_date_says_unknown(folders):
    cache, venues = folders
    get, fetch, _ = fakes()
    add_commons("vennels", [2], venues, cache, get, fetch)
    assert json.loads((venues / "vennels" / "photos.json").read_text())[0]["date"] == "unknown"


def test_a_number_not_on_the_list_is_refused(folders):
    cache, venues = folders
    get, fetch, _ = fakes()
    with pytest.raises(ValueError, match="photos 1 to 2, not 3"):
        add_commons("vennels", [3], venues, cache, get, fetch)


def test_file_names_are_safe():
    assert file_name("File:Café & Bar (2021) 03.JPG") == "caf-bar-2021-03.jpg"


def jpeg_with_hidden_details(width):
    """A plain JPEG with an Exif block (where phones keep location and time) carrying a marker."""
    ok, jpeg = cv2.imencode(".jpg", np.full((width // 2, width, 3), 128, np.uint8))
    exif = b"Exif\x00\x00II*\x00\x08\x00\x00\x00\x00\x00\x00\x00\x00\x00GPS-54.77,-1.58"
    segment = b"\xff\xe1" + (len(exif) + 2).to_bytes(2, "big") + exif
    return jpeg.tobytes()[:2] + segment + jpeg.tobytes()[2:]


def test_a_team_photo_loses_its_hidden_details_and_is_resized(tmp_path):
    original = tmp_path / "Cosy Club door.jpg"
    original.write_bytes(jpeg_with_hidden_details(3000))
    assert b"GPS-54.77" in original.read_bytes()
    name = add_own("cosy-club", original, "2026-11", tmp_path)
    saved = (tmp_path / "cosy-club" / name).read_bytes()
    assert name == "team-cosy-club-door.jpg"
    assert b"GPS-54.77" not in saved and b"Exif" not in saved
    assert cv2.imread(str(tmp_path / "cosy-club" / name)).shape[1] == 1600
    [photo] = json.loads((tmp_path / "cosy-club" / "photos.json").read_text())
    assert photo["author"] == "Recompose team" and photo["licence"] == "Own photo" and photo["date"] == "2026-11"


def test_a_file_that_is_not_a_photo_is_refused(tmp_path):
    (tmp_path / "notes.txt").write_text("hello")
    with pytest.raises(ValueError, match="can't read"):
        add_own("cosy-club", tmp_path / "notes.txt", "2026-11", tmp_path)
