"""Tests for feature 7's venue folders: photos.json and checklist.json loaded with the venues.
Small fake folders made in a temporary directory; no internet or Gemini needed."""

import json

import pytest
from pydantic import ValidationError

from backend.schemas import CHECKLIST_ITEMS
from backend.venues import VENUES_FILE, load_places, load_venue_folder

VENUE = {"id": "cafe", "name": "Cafe", "type": "cafe", "lat": 54.77, "lon": -1.58, "osm": "node/1"}
PHOTO = {"file": "door.jpg", "author": "Recompose team", "licence": "Own photo", "date": "2026-11"}


def checklist(**changes):
    """A full checklist (FAKE answers for tests): every item "not_shown", plus one problem box."""
    answers = {item: {"answer": "not_shown", "reason": "no photo shows it"} for item in CHECKLIST_ITEMS}
    answers["step_free_entrance"] = {"answer": "no", "reason": "one step at the door", "photos": ["door.jpg"]}
    problem = {"photo": "door.jpg", "label": "Step at the entrance", "affects": ["wheelchair"], "box": [600, 300, 800, 700]}
    return {"answers": answers, "problems": [problem], "model": "fake"} | changes


def make_files(tmp_path, photos=None, checklist_data=None, photo_on_disk=True, venue=VENUE):
    (tmp_path / "venues.json").write_text(json.dumps([venue]))
    (tmp_path / "facilities.json").write_text("[]")
    folder = tmp_path / "cafe"
    folder.mkdir()
    if photo_on_disk:
        (folder / "door.jpg").write_bytes(b"not really a photo")
    if photos is not None:
        (folder / "photos.json").write_text(json.dumps(photos))
    if checklist_data is not None:
        (folder / "checklist.json").write_text(json.dumps(checklist_data))
    return lambda: load_places(tmp_path / "venues.json", tmp_path / "facilities.json")


def test_photos_and_checklist_are_loaded_with_the_venue(tmp_path):
    cafe = make_files(tmp_path, [PHOTO], checklist())().venues[0]
    assert [p.file for p in cafe.photos] == ["door.jpg"]
    assert cafe.checklist.answers["step_free_entrance"].answer == "no"
    assert cafe.checklist.answers["step_free_entrance"].by == "ai"  # not checked by the team yet
    assert cafe.checklist.problems[0].box == (600, 300, 800, 700)
    assert cafe.checklist.checked_by is None


def test_a_venue_with_no_folder_has_no_photos_and_no_checklist(tmp_path):
    (tmp_path / "venues.json").write_text(json.dumps([VENUE]))
    (tmp_path / "facilities.json").write_text("[]")
    cafe = load_places(tmp_path / "venues.json", tmp_path / "facilities.json").venues[0]
    assert cafe.photos == [] and cafe.checklist is None


def test_a_listed_photo_that_is_not_on_disk_is_refused(tmp_path):
    with pytest.raises(ValueError, match="cafe/photos.json lists door.jpg"):
        make_files(tmp_path, [PHOTO], photo_on_disk=False)()


def test_a_checklist_with_a_missing_item_is_refused(tmp_path):
    data = checklist()
    del data["answers"]["seats_with_armrests"]
    with pytest.raises(ValidationError, match="seats_with_armrests"):
        make_files(tmp_path, [PHOTO], data)()


@pytest.mark.parametrize("box", [[800, 300, 600, 700],   # top below bottom
                                 [600, 300, 800, 1200],  # off the photo
                                 [600, 300, 800]])       # only 3 numbers
def test_a_bad_box_is_refused(tmp_path, box):
    data = checklist()
    data["problems"][0]["box"] = box
    with pytest.raises(ValidationError):
        make_files(tmp_path, [PHOTO], data)()


def test_a_checklist_pointing_at_an_unlisted_photo_is_refused(tmp_path):
    data = checklist()
    data["problems"][0]["photo"] = "toilet.jpg"
    with pytest.raises(ValueError, match="toilet.jpg"):
        make_files(tmp_path, [PHOTO], data)()


def test_photos_written_in_venues_json_are_refused(tmp_path):
    # One rule in one place: photos live only in the venue's folder.
    with pytest.raises(ValueError, match="venue's folder"):
        make_files(tmp_path, venue=VENUE | {"photos": [PHOTO]})()


# ---- The real data

def test_the_tlc_is_kept_for_the_demo_with_4_of_the_teams_photos_and_a_checked_checklist():
    # Taken out of the default venues on purpose: the team adds it live in the demo
    # (test-data/uploaded-images/tlc-demo/README.md). Its other 9 photos are in test-data/tlc-more-photos/.
    assert "tlc" not in [v.id for v in load_places().venues]
    photos, checklist, _ = load_venue_folder(VENUES_FILE.parents[1] / "uploaded-images" / "tlc-demo")
    assert len(photos) == 4 and checklist is not None and checklist.checked_by is not None
    assert all(p.author == "Recompose team" and p.licence == "Own photo" for p in photos)


# ---- Venues with no usable photo (feature 7 step 8)

def test_a_no_photo_reason_is_loaded(tmp_path):
    load = make_files(tmp_path, photo_on_disk=False)
    (tmp_path / "cafe" / "no_photo.txt").write_text("No open photo shows the entrance.\n")
    cafe = load().venues[0]
    assert cafe.photos == [] and cafe.no_photo_reason == "No open photo shows the entrance."


def test_photos_and_a_no_photo_reason_together_are_refused(tmp_path):
    load = make_files(tmp_path, [PHOTO])
    (tmp_path / "cafe" / "no_photo.txt").write_text("No photo.")
    with pytest.raises(ValueError, match="delete one"):
        load()
