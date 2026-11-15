"""Tests for the Places page (feature 18): add a venue, choose where it is, add photos (Gemini fills its
checklist and boxes the problems), delete venues, use the TLC's ready-made result, and reset to the defaults.
Changes go in a temporary folder and Gemini is a fake, so the real data and the real Gemini are never touched."""

import json

import cv2
import numpy as np
import pytest

from backend.place_changes import DEMO_TLC, GEMINI_WAIT_S, get_changes_dir, get_photo_checker
from backend.schemas import CHECKLIST_ITEMS
from backend.venues import VENUES_FILE

TLC_ISH = {"name": "Teaching and Learning Centre", "type": "library", "lat": 54.767221, "lon": -1.5762218}
OUTSIDE = {"name": "Far away", "type": "cafe", "lat": 51.5, "lon": -0.12}  # London


def gemini_reply(photos, instructions):
    """FAKE Gemini: every item "yes" except a step at the entrance, boxed on photo 1."""
    answers = {item: {"answer": "no" if item == "step_free_entrance" else "yes", "reason": "fake", "photos": [1]}
               for item in CHECKLIST_ITEMS}
    return {"answers": answers,
            "problems": [{"photo": 1, "label": "Step at the entrance", "affects": ["wheelchair"],
                          "box_2d": [500, 100, 900, 600]}]}


def gemini_down(photos, instructions):
    raise RuntimeError("503 high demand")


@pytest.fixture(autouse=True)
def changes(app, tmp_path):
    app.dependency_overrides[get_changes_dir] = lambda: tmp_path
    app.dependency_overrides[get_photo_checker] = lambda: gemini_reply
    return tmp_path


def jpeg() -> bytes:
    """FAKE: a small grey photo."""
    return cv2.imencode(".jpg", np.full((60, 80, 3), 128, np.uint8))[1].tobytes()


def ids(client) -> list[str]:
    return [v["id"] for v in client.get("/api/venues").json()]


def add(client, **venue):
    response = client.post("/api/venues", json={**TLC_ISH, **venue})
    assert response.status_code == 200, response.text
    return response.json()


def upload(client, venue_id, count=2):
    files = [("photos", (f"photo-{i}.jpg", jpeg(), "image/jpeg")) for i in range(count)]
    return client.post(f"/api/venues/{venue_id}/photos", files=files)


# ---- Add a venue and choose where it is

def test_a_new_venue_appears_on_the_map_and_is_not_known_until_it_has_photos(client):
    venue = add(client)
    assert venue["id"] == "teaching-and-learning-centre" and venue["id"] in ids(client)
    assert venue["photos"] == [] and venue["checklist"] is None
    assert "no photo" in venue["no_photo_reason"].lower()


def test_a_venue_outside_the_area_we_cover_is_refused(client):
    response = client.post("/api/venues", json=OUTSIDE)
    assert response.status_code == 400 and "outside" in response.json()["detail"]


def test_two_venues_with_the_same_name_get_different_ids(client):
    assert add(client)["id"] != add(client)["id"]


# ---- Photos: Gemini fills the checklist and boxes the problems

def test_photos_get_a_checklist_and_boxes_from_gemini_marked_not_checked_yet(client):
    venue_id = add(client)["id"]
    result = upload(client, venue_id).json()
    assert result["gemini"] == "done"
    venue = result["venue"]
    assert len(venue["photos"]) == 2 and venue["no_photo_reason"] is None
    assert venue["checklist"]["checked_by"] is None  # filled by Gemini, not checked by anyone yet
    assert venue["checklist"]["problems"][0]["label"] == "Step at the entrance"
    photo = venue["photos"][0]
    assert photo["author"] == "Recompose team" and photo["licence"] == "Own photo"
    assert client.get(f"/api/venues/{venue_id}/photos/{photo['file']}").status_code == 200


def test_when_gemini_fails_the_photos_are_kept_and_it_can_be_asked_again(app, client):
    venue_id = add(client)["id"]
    app.dependency_overrides[get_photo_checker] = lambda: gemini_down
    result = upload(client, venue_id).json()
    assert result["gemini"] == "failed" and "503" in result["message"]
    assert len(result["venue"]["photos"]) == 2 and result["venue"]["checklist"] is None
    app.dependency_overrides[get_photo_checker] = lambda: gemini_reply
    again = client.post(f"/api/venues/{venue_id}/check").json()
    assert again["gemini"] == "done" and again["venue"]["checklist"] is not None


def test_without_a_gemini_key_the_photos_are_kept_and_it_says_why(app, client):
    venue_id = add(client)["id"]
    app.dependency_overrides[get_photo_checker] = lambda: None
    result = upload(client, venue_id).json()
    assert result["gemini"] == "failed" and "key" in result["message"].lower()
    assert len(result["venue"]["photos"]) == 2 and venue_id in ids(client)


def test_more_photos_later_are_all_checked_again_together(client):
    venue_id = add(client)["id"]
    upload(client, venue_id, count=1)
    venue = upload(client, venue_id, count=2).json()["venue"]
    assert len(venue["photos"]) == 3 and venue["checklist"] is not None and venue_id in ids(client)


def test_the_tlc_backup_is_only_for_places_added_on_this_page(client):
    assert client.post("/api/venues/vennels/backup").status_code == 400


# ---- The TLC's ready-made result (the backup if Gemini fails on stage)

def test_the_backup_loads_the_tlcs_photos_and_finished_checklist(client):
    venue_id = add(client)["id"]
    venue = client.post(f"/api/venues/{venue_id}/backup").json()
    assert len(venue["photos"]) == 4 and venue["checklist"]["problems"]
    assert venue["checklist"]["checked_by"] is not None  # the ready-made one was checked by an AI review


# ---- Delete, and reset to the defaults

def test_an_added_venue_can_be_deleted_with_its_photos(client, changes):
    venue_id = add(client)["id"]
    upload(client, venue_id)
    assert client.delete(f"/api/venues/{venue_id}").status_code == 200
    assert venue_id not in ids(client) and not (changes / venue_id).exists()


def test_a_default_venue_can_be_deleted(client):
    assert client.delete("/api/venues/vennels").status_code == 200
    assert "vennels" not in ids(client)


def test_reset_brings_back_exactly_the_defaults(client):
    defaults = ids(client)
    add(client)
    client.delete("/api/venues/vennels")
    assert client.post("/api/venues/reset").status_code == 200
    assert ids(client) == defaults and "tlc" not in defaults and len(defaults) == 21


def test_reset_never_touches_the_tlc_demo_folder_and_no_venue_can_take_its_name(client, changes):
    demo = changes / "tlc-demo"
    demo.mkdir()
    (demo / "photo.jpg").write_bytes(b"keep me")
    assert add(client, name="TLC demo")["id"] != "tlc-demo"
    client.post("/api/venues/reset")
    assert (demo / "photo.jpg").read_bytes() == b"keep me"


def test_deleting_a_venue_that_isnt_there_says_so(client):
    assert client.delete("/api/venues/nowhere").status_code == 404


# ---- If Gemini fails on the TLC demo photos, the earlier result loads by itself, and says so

def demo_photos(count=4):
    """The real TLC demo photos, as a phone would upload them."""
    photos = json.loads((DEMO_TLC / "photos.json").read_text())[:count]
    return [("photos", (p["file"], (DEMO_TLC / p["file"]).read_bytes(), "image/jpeg")) for p in photos]


def test_when_gemini_fails_on_the_tlc_demo_photos_the_earlier_result_loads_by_itself(app, client):
    venue_id = add(client)["id"]
    app.dependency_overrides[get_photo_checker] = lambda: gemini_down
    result = client.post(f"/api/venues/{venue_id}/photos", files=demo_photos()).json()
    assert result["gemini"] == "backup"
    assert "earlier" in result["message"] and "AI review" in result["message"]  # said plainly, not hidden
    assert len(result["venue"]["photos"]) == 4 and result["venue"]["checklist"]["problems"]


def test_without_a_key_the_tlc_demo_photos_also_get_the_earlier_result(app, client):
    venue_id = add(client)["id"]
    app.dependency_overrides[get_photo_checker] = lambda: None
    assert client.post(f"/api/venues/{venue_id}/photos", files=demo_photos(3)).json()["gemini"] == "backup"


def test_when_gemini_works_on_the_tlc_demo_photos_its_live_result_is_used(client):
    venue_id = add(client)["id"]
    result = client.post(f"/api/venues/{venue_id}/photos", files=demo_photos()).json()
    assert result["gemini"] == "done" and result["venue"]["checklist"]["checked_by"] is None


def test_other_photos_never_get_the_tlc_result(app, client):
    venue_id = add(client)["id"]
    app.dependency_overrides[get_photo_checker] = lambda: gemini_down
    mixed = demo_photos(2) + [("photos", ("other.jpg", jpeg(), "image/jpeg"))]
    assert client.post(f"/api/venues/{venue_id}/photos", files=mixed).json()["gemini"] == "failed"


def test_gemini_is_given_a_time_limit_for_photos():
    assert GEMINI_WAIT_S <= 60  # so a stuck request falls back within a minute, not after five


# ---- Deleting a photo (from the place's pop-up on the Places map)

def test_deleting_a_photo_removes_it_and_gemini_checks_the_rest_again(client, changes):
    venue_id = add(client)["id"]
    photos = upload(client, venue_id, count=2).json()["venue"]["photos"]
    gone = photos[0]["file"]
    result = client.delete(f"/api/venues/{venue_id}/photos/{gone}").json()
    assert result["gemini"] == "done"
    assert [p["file"] for p in result["venue"]["photos"]] == [photos[1]["file"]]
    used = {p["photo"] for p in result["venue"]["checklist"]["problems"]}
    assert gone not in used and not (changes / venue_id / gone).exists()
    assert client.get(f"/api/venues/{venue_id}/photos/{gone}").status_code == 404


def test_deleting_the_last_photo_makes_the_place_not_known_again(client):
    venue_id = add(client)["id"]
    [photo] = upload(client, venue_id, count=1).json()["venue"]["photos"]
    result = client.delete(f"/api/venues/{venue_id}/photos/{photo['file']}").json()
    assert result["gemini"] == "no_photos"
    assert result["venue"]["photos"] == [] and result["venue"]["checklist"] is None
    assert result["venue"]["no_photo_reason"]


# ---- A starting place's photos can be changed too: on a copy, so Reset to defaults brings the originals back

def original_files(venue_id="vennels"):
    folder = VENUES_FILE.parent / venue_id
    return {f.name: f.stat().st_mtime for f in folder.iterdir()}


def vennels(client):
    return next(v for v in client.get("/api/venues").json() if v["id"] == "vennels")


def test_photos_can_be_added_to_a_starting_place_and_gemini_checks_them_all(client, changes):
    before, originals = vennels(client), original_files()
    result = upload(client, "vennels", count=1).json()
    assert result["gemini"] == "done"
    assert len(result["venue"]["photos"]) == len(before["photos"]) + 1
    assert result["venue"]["checklist"]["checked_by"] is None  # Gemini's new result, not checked yet
    assert (changes / "vennels").is_dir() and original_files() == originals  # a copy changed, not the original


def test_a_starting_places_photo_can_be_deleted_and_reset_brings_it_back(client):
    before, originals = vennels(client), original_files()
    first = before["photos"][0]["file"]
    result = client.delete(f"/api/venues/vennels/photos/{first}").json()
    assert first not in [p["file"] for p in result["venue"]["photos"]]
    assert original_files() == originals
    client.post("/api/venues/reset")
    assert vennels(client) == before  # the original photos and checked checklist, as they were


def test_a_starting_place_with_no_photo_can_get_its_first(client):
    cafedral = next(v for v in client.get("/api/venues").json() if v["id"] == "cafedral")
    assert cafedral["photos"] == []
    venue = upload(client, "cafedral", count=1).json()["venue"]
    assert len(venue["photos"]) == 1 and venue["no_photo_reason"] is None and venue["checklist"] is not None


def test_deleting_a_photo_that_isnt_there_says_so(client):
    venue_id = add(client)["id"]
    assert client.delete(f"/api/venues/{venue_id}/photos/nothere.jpg").status_code == 404
