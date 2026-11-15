"""Tests for venue_check.py (is Feature 7 done?). FAKE venues; no internet or key needed."""

from backend.schemas import CHECKLIST_ITEMS, Checklist, Venue, VenuePhoto
from backend.venue_check import still_to_do

PHOTO = VenuePhoto(file="door.jpg", author="Recompose team", licence="Own photo", date="2026-11")


def venue(id, **fields):
    return Venue(id=id, name=id, type="cafe", lat=54.77, lon=-1.58, osm="node/1", **fields)


def checklist(checked_by=None):
    answers = {item: {"answer": "not_shown", "reason": "-"} for item in CHECKLIST_ITEMS}
    return Checklist(answers=answers, model="fake", checked_by=checked_by)


def test_done_venues_are_not_listed():
    assert still_to_do([venue("a", photos=[PHOTO], checklist=checklist("Sam")),
                        venue("b", no_photo_reason="No open photo shows it")]) == []


def test_what_is_left_is_listed_with_what_to_do():
    left = still_to_do([venue("no-photo"), venue("no-checklist", photos=[PHOTO]),
                        venue("unchecked", photos=[PHOTO], checklist=checklist())])
    assert left == ["no-photo: no photo, and no no_photo.txt saying why",
                    "no-checklist: has photos but no checklist (run backend.venues_seed no-checklist)",
                    "unchecked: checklist not checked by the team yet (0 problem box(es) to check)"]


def test_an_ai_review_counts_as_checked_and_its_changes_are_labelled():
    from backend.schemas import AI_REVIEWER
    reviewed = checklist(AI_REVIEWER)
    reviewed.answers["quiet"].by = "ai_review"
    assert still_to_do([venue("a", photos=[PHOTO], checklist=reviewed)]) == []
