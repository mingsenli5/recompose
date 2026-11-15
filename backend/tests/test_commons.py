"""Tests for commons.py (finding venue photos on Wikimedia Commons), with FAKE Commons answers.
No internet needed."""

from backend.commons import date_taken, find_candidates, plain_text, write_lists
from backend.schemas import Venue

VENUE = Venue(id="vennels", name="Vennels", type="cafe", lat=54.7763, lon=-1.5754, osm="way/1")
M_PER_DEGREE_LAT = 111_200  # roughly


def NO_GEOGRAPH(params):
    """A FAKE Geograph with no photos, so these tests never ask the real one."""
    return {"items": []}


def page(title, licence="CC BY-SA 2.0", metres_north=None, mime="image/jpeg", taken="2014-05-21 10:00:00"):
    """One photo as Commons describes it (the parts we use)."""
    found = {"title": f"File:{title}", "imageinfo": [{
        "url": f"https://upload.example/{title}", "thumburl": f"https://thumb.example/{title}",
        "descriptionurl": f"https://commons.example/{title}", "mime": mime,
        "extmetadata": {"Artist": {"value": '<a href="https://www.geograph.org.uk/profile/1">Jo Bloggs</a>'},
                        "LicenseShortName": {"value": licence},
                        "LicenseUrl": {"value": "https://creativecommons.org/licenses/by-sa/2.0"},
                        "DateTimeOriginal": {"value": taken}}}]}
    if metres_north is not None:
        found["coordinates"] = [{"lat": VENUE.lat + metres_north / M_PER_DEGREE_LAT, "lon": VENUE.lon}]
    return found


def fake_commons(near_pages, name_pages):
    asked = []

    def get(params):
        asked.append(params)
        return {"query": {"pages": near_pages if params["generator"] == "geosearch" else name_pages}}
    return get, asked


def test_only_photos_with_a_free_licence_are_kept():
    get, _ = fake_commons([page("a.jpg"), page("b.jpg", licence="Fair use"), page("c.pdf", mime="application/pdf"),
                           page("d.jpg", licence="CC0"), page("e.jpg", licence="Public domain")], [])
    assert sorted(c.title for c in find_candidates(VENUE, get, NO_GEOGRAPH)) == ["File:a.jpg", "File:d.jpg", "File:e.jpg"]


def test_credit_details_are_read_and_cleaned():
    get, _ = fake_commons([page("a.jpg", metres_north=50)], [])
    found = find_candidates(VENUE, get, NO_GEOGRAPH)[0]
    assert found.author == "Jo Bloggs"  # the HTML link is removed
    assert found.licence == "CC BY-SA 2.0" and found.date == "2014-05-21"
    assert found.page_url == "https://commons.example/a.jpg"
    assert abs(found.distance_m - 50) <= 2


def test_entrance_photos_come_first_then_nearest():
    get, _ = fake_commons([page("Street view.jpg", metres_north=10), page("Far view.jpg", metres_north=80),
                           page("Vennels entrance.jpg", metres_north=60)], [])
    assert [c.title for c in find_candidates(VENUE, get, NO_GEOGRAPH)] == [
        "File:Vennels entrance.jpg", "File:Street view.jpg", "File:Far view.jpg"]


def test_name_matches_far_away_are_other_places():
    get, _ = fake_commons([], [page("Vennels, York.jpg", metres_north=90_000), page("Vennels cafe.jpg"),
                               page("Vennels close.jpg", metres_north=300)])
    assert sorted(c.title for c in find_candidates(VENUE, get, NO_GEOGRAPH)) == ["File:Vennels cafe.jpg", "File:Vennels close.jpg"]


def test_the_name_search_adds_durham_once():
    get, asked = fake_commons([], [])
    find_candidates(VENUE, get, NO_GEOGRAPH)
    find_candidates(VENUE.model_copy(update={"name": "Durham Castle"}), get, NO_GEOGRAPH)
    assert [p["gsrsearch"] for p in asked if p["generator"] == "search"] == ["Vennels Durham", "Durham Castle"]


def test_a_photo_found_both_ways_is_listed_once():
    get, _ = fake_commons([page("a.jpg", metres_north=20)], [page("a.jpg", metres_north=20)])
    assert len(find_candidates(VENUE, get, NO_GEOGRAPH)) == 1


def test_dates_and_authors():
    assert date_taken("2007-08-07") == "2007-08-07"
    assert date_taken("taken in May 2014") == "2014"
    assert date_taken("") is None and date_taken(None) is None
    assert plain_text("Jo &amp; <b>Sam</b>") == "Jo & Sam"


def test_the_lists_are_written(tmp_path):
    get, _ = fake_commons([page("a.jpg", metres_north=20)], [])
    write_lists(VENUE, find_candidates(VENUE, get, NO_GEOGRAPH), tmp_path)
    assert "Jo Bloggs · CC BY-SA 2.0 · taken 2014-05-21 · 20 m away" in (tmp_path / "vennels.md").read_text()
    assert (tmp_path / "vennels.json").exists()


def test_entrance_words_must_be_whole_words():
    # "Owengate" is a street, not a gate.
    get, _ = fake_commons([page("Owengate.jpg", metres_north=5), page("Castle gate.jpg", metres_north=60)], [])
    assert [c.title for c in find_candidates(VENUE, get, NO_GEOGRAPH)][0] == "File:Castle gate.jpg"


def test_photos_naming_the_venue_come_first():
    get, _ = fake_commons([page("Shop door.jpg", metres_north=5), page("Vennels Cafe, Durham.jpg")], [])
    assert [c.title for c in find_candidates(VENUE, get, NO_GEOGRAPH)][0] == "File:Vennels Cafe, Durham.jpg"
