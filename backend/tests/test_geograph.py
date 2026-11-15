"""Tests for geograph.py, and Geograph inside the finder and the add command. FAKE answers; no internet."""

import json

from backend.commons import find_candidates
from backend.geograph import geograph_candidates, geograph_id
from backend.schemas import Venue
from backend.venue_photos import add_commons

VENUE = Venue(id="vennels", name="Vennels", type="cafe", lat=54.7763, lon=-1.5754, osm="way/1")
THUMB = "https://s2.geograph.org.uk/geophotos/02/26/42/2264206_c539f85d_120x120.jpg"


def item(guid="2264206", title="NZ2742 : Vennels Cafe doorway", taken="2010-10-21"):
    """One photo as Geograph describes it (the parts we use)."""
    return {"title": title, "link": f"https://www.geograph.org.uk/photo/{guid}", "author": "Richard Webb",
            "guid": guid, "imageTaken": taken, "lat": 54.7764, "long": -1.5754, "thumb": THUMB,
            "licence": "http://creativecommons.org/licenses/by-sa/2.0/"}


def fake_geograph(*items):
    asked = []

    def get(params):
        asked.append(params)
        return {"items": list(items)}
    return get, asked


def no_commons(params):
    return {"query": {"pages": []}}


def test_a_geograph_photo_becomes_a_candidate_with_its_credit():
    get, asked = fake_geograph(item())
    [c] = geograph_candidates(VENUE, get)
    assert asked == [{"location": "54.7763,-1.5754", "distance": 0.1, "perpage": 100}]
    assert c.title == "Vennels Cafe doorway (geograph 2264206).jpg"  # grid reference dropped
    assert c.author == "Richard Webb" and c.licence == "CC BY-SA 2.0" and c.date == "2010-10-21"
    assert c.image_url == "https://s2.geograph.org.uk/geophotos/02/26/42/2264206_c539f85d.jpg"
    assert c.thumb_url.endswith("_213x160.jpg") and c.found_by == "geograph"


def test_an_unknown_day_or_month_is_left_off_the_date():
    get, _ = fake_geograph(item(taken="2010-10-00"), item(guid="2", taken="2010-00-00"), item(guid="3", taken=""))
    assert [c.date for c in geograph_candidates(VENUE, get)] == ["2010-10", "2010", None]


def test_geograph_numbers_are_found_in_commons_titles():
    assert geograph_id("File:Vennels Cafe, Durham - geograph.org.uk - 3841582.jpg") == "3841582"
    assert geograph_id("File:Durham Railway Station (geograph 7530686).jpg") == "7530686"
    assert geograph_id("File:Durham station geograph-3849917-by-Ben-Brooksbank.jpg") == "3849917"
    assert geograph_id("File:Durham-Cathedral.jpg") is None


def test_the_finder_adds_geograph_photos_but_not_ones_commons_already_has():
    commons_copy = {"title": "File:Vennels Cafe, Durham - geograph.org.uk - 3841582.jpg", "imageinfo": [{
        "url": "u", "thumburl": "t", "descriptionurl": "d", "mime": "image/jpeg",
        "extmetadata": {"LicenseShortName": {"value": "CC BY-SA 2.0"}}}]}

    def commons(params):
        return {"query": {"pages": [commons_copy] if params["generator"] == "geosearch" else []}}
    get, _ = fake_geograph(item(guid="3841582"), item(guid="9999999", title="NZ2742 : Back lane"))
    titles = [c.title for c in find_candidates(VENUE, commons, get)]
    assert titles == ["File:Vennels Cafe, Durham - geograph.org.uk - 3841582.jpg", "Back lane (geograph 9999999).jpg"]


def test_a_picked_geograph_photo_is_downloaded_from_geograph(tmp_path):
    get, _ = fake_geograph(item())
    [c] = geograph_candidates(VENUE, get)
    (tmp_path / "vennels.json").write_text(json.dumps([c.model_dump()]))
    downloads = []

    def fetch(url):
        downloads.append(url)
        return b"photo"
    [name] = add_commons("vennels", [1], tmp_path, tmp_path, no_commons, fetch)
    assert downloads == ["https://s2.geograph.org.uk/geophotos/02/26/42/2264206_c539f85d.jpg"]
    assert name == "vennels-cafe-doorway-geograph-2264206.jpg"
    [photo] = json.loads((tmp_path / "vennels" / "photos.json").read_text())
    assert photo["source_url"] == "https://www.geograph.org.uk/photo/2264206" and photo["author"] == "Richard Webb"
