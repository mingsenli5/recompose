"""Feature 7 step 3: find openly licensed photos of each venue on Wikimedia Commons, for the team to pick from.

Run from backend/ (needs internet; no key):
    uv run python -m backend.commons            every venue that has no photos yet
    uv run python -m backend.commons vennels    one venue (by id), asking Commons again

For each venue it asks Commons twice: photos taken within 100 m of the venue's map point, and photos
whose name matches the venue's name. It also asks Geograph for photos within 100 m (geograph.py). It keeps only photos with a free licence (public domain, CC0,
CC BY, CC BY-SA) and writes, to cache/commons/ (not committed):
    <id>.md     previews with author, licence, date and distance, for a person to look through
    <id>.json   the same list, which step 4 reads to download the photos the team picks

Commons blocks callers who ask too fast (we got "429 Too Many Requests" after about a dozen quick
searches), so this waits 1 second between requests, waits longer when told to, and never asks
again about a venue it already has a list for. The User-Agent says who is asking, as Wikimedia asks.
"""

import html
import json
import re
import sys
import time
from collections.abc import Callable
from pathlib import Path

import httpx
from pydantic import BaseModel
from shapely.geometry import Point

from backend.schemas import Venue
from backend.venues import load_places, metres_from

API = "https://commons.wikimedia.org/w/api.php"
USER_AGENT = "RecomposeVenuePhotos/0.1 (https://github.com/mingsenli5/recompose)"
CACHE = Path(__file__).resolve().parents[3] / "cache" / "commons"
NEAR_M = 100  # photos taken this close to the venue's map point
NAME_MATCH_WITHIN_M = 500  # a name match further away than this is another place (e.g. "Leonards" elsewhere)
FREE_LICENCES = ("CC0", "CC BY", "Public domain", "PD")  # "CC BY" also covers "CC BY-SA ..."
ENTRANCE_WORDS = ("entrance", "door", "front", "gate", "porch", "shop", "cafe", "café", "exterior")
# What we ask Commons for about each photo.
PHOTO_INFO = {"prop": "imageinfo|coordinates", "colimit": "max", "iiprop": "url|extmetadata|mime", "iiurlwidth": 400,
              "iiextmetadatafilter": "Artist|LicenseShortName|LicenseUrl|DateTimeOriginal"}

Get = Callable[[dict], dict]  # asks Commons one question and returns its answer; tests pass a fake


class Candidate(BaseModel):
    title: str  # e.g. "File:Vennels Cafe, Durham - geograph.org.uk - 3841582.jpg"
    page_url: str  # the Commons page (the credit links here)
    image_url: str  # the full-size photo
    thumb_url: str  # a small preview
    author: str
    licence: str
    licence_url: str | None
    date: str | None  # when it was taken: "2014", "2014-05" or "2014-05-21"; None = Commons doesn't say
    lat: float | None  # where it was taken; None = Commons doesn't say
    lon: float | None
    distance_m: float | None = None  # from the venue's map point
    found_by: str  # "near" or "name" (on Commons), or "geograph"


def commons_get(params: dict) -> dict:
    """Ask Commons one question, politely: 1 s between requests, and wait when told "too many"."""
    for _ in range(4):
        time.sleep(1)
        response = httpx.get(API, params={"action": "query", "format": "json", "formatversion": 2} | params,
                             headers={"User-Agent": USER_AGENT}, timeout=30)
        if response.status_code == 429:
            wait = int(response.headers.get("retry-after", 30))
            print(f"  Commons says too many requests; waiting {wait} s")
            time.sleep(wait)
            continue
        response.raise_for_status()
        return response.json()
    raise RuntimeError("Commons kept saying too many requests; try again later")


def plain_text(value: str) -> str:
    """Commons gives authors as HTML links, e.g. '<a href="...">Kenneth Yarham</a>' → 'Kenneth Yarham'."""
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", value)).split())


def date_taken(value: str | None) -> str | None:
    """The first date in Commons' DateTimeOriginal, e.g. '2007-08-07 10:22:33' → '2007-08-07'."""
    match = re.search(r"\b(18|19|20)\d\d(-\d\d(-\d\d)?)?", value or "")
    return match.group(0) if match else None


def candidates_from(answer: dict, found_by: str) -> list[Candidate]:
    """Turn a Commons answer into candidates: JPEG or PNG photos with a free licence only."""
    found = []
    for page in answer.get("query", {}).get("pages", []):
        info = (page.get("imageinfo") or [{}])[0]
        meta = {key: item.get("value", "") for key, item in info.get("extmetadata", {}).items()}
        licence = meta.get("LicenseShortName", "")
        if info.get("mime") not in ("image/jpeg", "image/png") or not licence.startswith(FREE_LICENCES):
            continue
        where = (page.get("coordinates") or [{}])[0]
        found.append(Candidate(
            title=page["title"], page_url=info["descriptionurl"], image_url=info["url"], thumb_url=info["thumburl"],
            author=plain_text(meta.get("Artist", "")) or "unknown", licence=licence,
            licence_url=meta.get("LicenseUrl") or None, date=date_taken(meta.get("DateTimeOriginal")),
            lat=where.get("lat"), lon=where.get("lon"), found_by=found_by))
    return found


def looks_like_entrance(candidate: Candidate) -> bool:
    """Whole words only: "gate" is an entrance, "Owengate" is a street."""
    return any(re.search(rf"\b{word}\b", candidate.title.lower()) for word in ENTRANCE_WORDS)


def names_the_venue(candidate: Candidate, venue: Venue) -> bool:
    """e.g. "Vennels Cafe, Durham.jpg" names Vennels; "Durham Castle" is checked without the "Durham"."""
    name = venue.name.lower().replace("durham", "").strip(" '")
    return bool(name) and name in candidate.title.lower()


def find_candidates(venue: Venue, get: Get = commons_get, get_geograph: Get | None = None) -> list[Candidate]:
    """Photos near the venue and photos matching its name on Commons, plus Geograph's photos near it
    (leaving out any Commons already has a copy of), best first: titles naming the venue, then titles
    that sound like an entrance, then nearest, then newest. Tests pass fakes for both get and get_geograph."""
    from backend.geograph import geograph_candidates, geograph_get, geograph_id  # here: geograph.py imports this file
    near = get({"generator": "geosearch", "ggscoord": f"{venue.lat}|{venue.lon}", "ggsradius": NEAR_M,
                "ggsnamespace": 6, "ggslimit": 50} | PHOTO_INFO)
    name = venue.name if "durham" in venue.name.lower() else f"{venue.name} Durham"
    by_name = get({"generator": "search", "gsrsearch": name, "gsrnamespace": 6, "gsrlimit": 20} | PHOTO_INFO)
    found = {c.title: c for c in candidates_from(by_name, "name")} | {c.title: c for c in candidates_from(near, "near")}
    on_commons = {geograph_id(c.title) for c in found.values()} - {None}
    for c in geograph_candidates(venue, get_geograph or geograph_get):
        if geograph_id(c.title) not in on_commons:
            found[c.title] = c

    located = [c for c in found.values() if c.lat is not None]
    for candidate, metres in zip(located, metres_from(Point(venue.lon, venue.lat), located)):
        candidate.distance_m = round(metres)  # the same distance rule as everywhere else
    kept = [c for c in found.values()
            if c.found_by != "name" or c.distance_m is None or c.distance_m <= NAME_MATCH_WITHIN_M]
    return sorted(kept, key=lambda c: (not names_the_venue(c, venue), not looks_like_entrance(c),
                                       c.distance_m if c.distance_m is not None else 99_999,
                                       -int((c.date or "0")[:4])))


def write_lists(venue: Venue, candidates: list[Candidate], folder: Path = CACHE) -> None:
    """<id>.json for step 4, and <id>.md with previews for a person to look through."""
    folder.mkdir(parents=True, exist_ok=True)
    (folder / f"{venue.id}.json").write_text(json.dumps([c.model_dump() for c in candidates], indent=1))
    lines = [f"# {venue.name}: {len(candidates)} photos on Wikimedia Commons", "",
             "Pick the ones that clearly show the entrance (ideally with the ground at the door), "
             f"then add them by number: `uv run python -m backend.venue_photos add {venue.id} 1 3`. "
             "Newer is better: shopfronts change.", ""]
    for number, c in enumerate(candidates, 1):
        distance = f"{c.distance_m:.0f} m away" if c.distance_m is not None else "no location"
        lines += [f"## {number}. {c.title.removeprefix('File:')}",
                  f"![preview]({c.thumb_url})", "",
                  f"{c.author} · {c.licence} · taken {c.date or 'date unknown'} · {distance} · "
                  f"found by {c.found_by} · [Commons page]({c.page_url})", ""]
    (folder / f"{venue.id}.md").write_text("\n".join(lines))


if __name__ == "__main__":
    wanted = sys.argv[1:]
    venues = [v for v in load_places().venues if (v.id in wanted if wanted else not v.photos)]
    for venue in venues:
        if not wanted and (CACHE / f"{venue.id}.json").exists():
            print(f"{venue.id}: already have a list (give its id to ask again)")
            continue
        candidates = find_candidates(venue)
        write_lists(venue, candidates)
        entrances = sum(looks_like_entrance(c) for c in candidates)
        print(f"{venue.id}: {len(candidates)} photos ({entrances} with an entrance-like name)")
    print(f"\nLists are in {CACHE}")
