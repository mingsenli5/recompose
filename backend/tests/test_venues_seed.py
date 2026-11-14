"""Tests for venues_seed.py (Gemini fills a venue's checklist), with a FAKE Gemini: no key or internet needed."""

import json

import pytest
from pydantic import ValidationError

from backend.schemas import CHECKLIST_ITEMS
from backend.venues import load_places
from backend.venues_seed import INSTRUCTIONS, seed_venue

PHOTOS = ["door.jpg", "lift.jpg"]


@pytest.fixture
def venues_dir(tmp_path):
    """A venue "cafe" with two photos, and venues.json, so the result can be loaded like the real thing."""
    (tmp_path / "venues.json").write_text(json.dumps(
        [{"id": "cafe", "name": "Cafe", "type": "cafe", "lat": 54.77, "lon": -1.58, "osm": "node/1"}]))
    (tmp_path / "facilities.json").write_text("[]")
    folder = tmp_path / "cafe"
    folder.mkdir()
    for name in PHOTOS:
        (folder / name).write_bytes(f"bytes of {name}".encode())
    (folder / "photos.json").write_text(json.dumps(
        [{"file": name, "author": "Recompose team", "licence": "Own photo", "date": "2026-11"} for name in PHOTOS]))
    return tmp_path


def reply(problems=None, **answers):
    """A FAKE Gemini reply: every item not_shown, unless given; one step boxed on photo 1."""
    full = {item: {"answer": "not_shown", "reason": "not in the photos", "photos": []} for item in CHECKLIST_ITEMS}
    full |= answers
    if problems is None:
        problems = [{"photo": 1, "label": "Step at the entrance", "affects": ["wheelchair"], "box_2d": [600, 300, 800, 700]}]
    return {"answers": full, "problems": problems}


def fake_gemini(answer):
    calls = []

    def ask(photos, instructions):
        calls.append((photos, instructions))
        return answer
    return ask, calls


def test_all_photos_go_in_one_call_with_the_instructions(venues_dir):
    ask, calls = fake_gemini(reply())
    seed_venue("cafe", ask, venues_dir)
    [(photos, instructions)] = calls
    assert [name for name, _ in photos] == PHOTOS
    assert photos[1][1] == b"bytes of lift.jpg"
    assert instructions == INSTRUCTIONS


def test_the_instructions_carry_every_item_and_the_lessons_from_the_photo_test():
    assert all(f"- {item}:" in INSTRUCTIONS for item in CHECKLIST_ITEMS)
    assert "ALL its photos together" in INSTRUCTIONS  # the TLC's stairs and lift
    assert "Braille" in INSTRUCTIONS and "cant_tell" in INSTRUCTIONS
    assert "seats_with_armrests" in INSTRUCTIONS
    assert "WHOLE PLACE" in INSTRUCTIONS  # one ordinary toilet isn't "no accessible toilet" (TLC run 1)


def test_photo_numbers_become_file_names_and_the_result_loads(venues_dir):
    ask, _ = fake_gemini(reply(ramp_or_lift={"answer": "yes", "reason": "stairs, but a lift too", "photos": [1, 2]}))
    assert seed_venue("cafe", ask, venues_dir) == "1 problems boxed"
    cafe = load_places(venues_dir / "venues.json", venues_dir / "facilities.json").venues[0]
    assert cafe.checklist.answers["ramp_or_lift"].photos == PHOTOS
    assert cafe.checklist.answers["ramp_or_lift"].by == "ai"
    assert cafe.checklist.problems[0].photo == "door.jpg" and cafe.checklist.problems[0].box == (600, 300, 800, 700)
    assert cafe.checklist.model == "gemini-3.5-flash" and cafe.checklist.checked_by is None


def test_bad_boxes_and_photo_numbers_are_dropped_and_reported(venues_dir):
    problems = [{"photo": 1, "label": "Upside-down box", "affects": ["wheelchair"], "box_2d": [800, 300, 600, 700]},
                {"photo": 7, "label": "No such photo", "affects": ["wheelchair"], "box_2d": [1, 1, 2, 2]},
                {"photo": 2, "label": "Good one", "affects": ["sensory"], "box_2d": [100, 100, 200, 200]}]
    ask, _ = fake_gemini(reply(problems, seating={"answer": "yes", "reason": "chairs", "photos": [2, 9]}))
    result = seed_venue("cafe", ask, venues_dir)
    assert result.startswith("1 problems boxed; dropped:")
    assert "Upside-down box" in result and "No such photo" in result and "[9]" in result
    saved = json.loads((venues_dir / "cafe" / "checklist.json").read_text())
    assert [p["label"] for p in saved["problems"]] == ["Good one"]
    assert saved["answers"]["seating"]["photos"] == ["lift.jpg"]


def test_a_reply_missing_an_item_is_refused_and_nothing_is_saved(venues_dir):
    answer = reply()
    del answer["answers"]["quiet"]
    ask, _ = fake_gemini(answer)
    with pytest.raises(ValidationError, match="quiet"):
        seed_venue("cafe", ask, venues_dir)
    assert not (venues_dir / "cafe" / "checklist.json").exists()


def test_an_answer_outside_the_four_is_refused(venues_dir):
    ask, _ = fake_gemini(reply(quiet={"answer": "probably", "reason": "?", "photos": []}))
    with pytest.raises(ValidationError):
        seed_venue("cafe", ask, venues_dir)


def test_a_checklist_the_team_checked_is_never_overwritten(venues_dir):
    checked = venues_dir / "cafe" / "checklist.json"
    checked.write_text(json.dumps({"checked_by": "Sam", "answers": {}, "model": "x"}))
    ask, calls = fake_gemini(reply())
    assert seed_venue("cafe", ask, venues_dir) == "skipped: already checked by the team"
    assert calls == [] and json.loads(checked.read_text())["checked_by"] == "Sam"


def test_an_unchecked_checklist_can_be_filled_again(venues_dir):
    ask, _ = fake_gemini(reply())
    seed_venue("cafe", ask, venues_dir)
    ask, calls = fake_gemini(reply(problems=[]))
    assert seed_venue("cafe", ask, venues_dir) == "0 problems boxed" and len(calls) == 1


def test_a_venue_with_no_photos_costs_no_call(venues_dir):
    (venues_dir / "empty").mkdir()
    ask, calls = fake_gemini(reply())
    assert seed_venue("empty", ask, venues_dir) == "skipped: no photos (stays unknown)"
    assert seed_venue("not-even-a-folder", ask, venues_dir) == "skipped: no photos (stays unknown)"
    assert calls == []
