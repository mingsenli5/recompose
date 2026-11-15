"""Feature 7 step 4: put the photos the team picks into each venue's folder, with their credit.

Run from backend/:
    uv run python -m backend.venue_photos add vennels 1 3
        adds photos 1 and 3 from cache/commons/vennels.md (made by backend.commons, from Commons
        and Geograph; needs internet)
    uv run python -m backend.venue_photos add-own cosy-club ~/Desktop/cosy.jpg --date 2026-11
        adds a photo the team took (location, time and other hidden details removed; no internet)
    uv run python -m backend.venue_photos status
        which venues have photos, and which still have none

Each photo goes in test-data/venues/<id>/ and gets a line in that folder's photos.json.
Adding the same photo twice does nothing the second time.
"""

import argparse
import json
import re
from pathlib import Path

import cv2
import httpx

from backend.commons import CACHE, USER_AGENT, Candidate, commons_get
from backend.schemas import VenuePhoto
from backend.venues import VENUES_FILE, load_places

VENUES_DIR = VENUES_FILE.parent
WIDTH = 1600  # pixels wide: plenty for Gemini and a phone, and keeps the repo small
TEAM = "Recompose team"


def download(url: str) -> bytes:
    response = httpx.get(url, headers={"User-Agent": USER_AGENT}, follow_redirects=True, timeout=60)
    response.raise_for_status()
    return response.content


def file_name(title: str) -> str:
    """'File:Vennels Cafe, Durham - geograph.org.uk - 3841582.jpg' → 'vennels-cafe-durham-geograph-org-uk-3841582.jpg'."""
    stem, extension = title.removeprefix("File:").rsplit(".", 1)
    return re.sub(r"[^a-z0-9]+", "-", stem.lower()).strip("-")[:80] + "." + extension.lower()


def add_to_photos_json(folder: Path, photo: VenuePhoto) -> bool:
    """Add one line to photos.json; False if that file is already listed."""
    photos_file = folder / "photos.json"
    photos = json.loads(photos_file.read_text()) if photos_file.exists() else []
    if any(p["file"] == photo.file for p in photos):
        return False
    photos_file.write_text(json.dumps(photos + [photo.model_dump()], indent=1, ensure_ascii=False) + "\n")
    return True


def add_commons(venue_id: str, numbers: list[int], venues_dir: Path = VENUES_DIR, cache: Path = CACHE,
                get=commons_get, fetch=download) -> list[str]:
    """Add the photos with these numbers from the venue's Commons list. Returns the files added."""
    candidates = [Candidate(**c) for c in json.loads((cache / f"{venue_id}.json").read_text())]
    folder = venues_dir / venue_id
    folder.mkdir(exist_ok=True)
    added = []
    for number in numbers:
        if not 1 <= number <= len(candidates):
            raise ValueError(f"{venue_id}'s list has photos 1 to {len(candidates)}, not {number}")
        c = candidates[number - 1]
        name = file_name(c.title)
        if not (folder / name).exists() and c.found_by == "geograph":
            (folder / name).write_bytes(fetch(c.image_url))  # Geograph's standard size, 640 px wide
        elif not (folder / name).exists():
            # Ask Commons for a copy WIDTH pixels wide (or the original, if that's smaller).
            answer = get({"titles": c.title, "prop": "imageinfo", "iiprop": "url", "iiurlwidth": WIDTH})
            (folder / name).write_bytes(fetch(answer["query"]["pages"][0]["imageinfo"][0]["thumburl"]))
        photo = VenuePhoto(file=name, author=c.author, licence=c.licence, licence_url=c.licence_url,
                           date=c.date or "unknown", source_url=c.page_url)
        if add_to_photos_json(folder, photo):
            added.append(name)
    return added


def add_own(venue_id: str, photo_path: Path, date: str, venues_dir: Path = VENUES_DIR) -> str | None:
    """Add a photo the team took. It is saved afresh by OpenCV, which keeps only the picture:
    location, time and camera details are left behind. Turned the right way up and resized to WIDTH."""
    image = cv2.imread(str(photo_path))  # also applies the camera's "this way up" setting
    if image is None:
        raise ValueError(f"can't read {photo_path} as a photo")
    height, width = image.shape[:2]
    if width > WIDTH:
        image = cv2.resize(image, (WIDTH, round(height * WIDTH / width)), interpolation=cv2.INTER_AREA)
    folder = venues_dir / venue_id
    folder.mkdir(exist_ok=True)
    name = f"team-{re.sub(r'[^a-z0-9]+', '-', photo_path.stem.lower()).strip('-')}.jpg"
    cv2.imwrite(str(folder / name), image, [cv2.IMWRITE_JPEG_QUALITY, 85])
    photo = VenuePhoto(file=name, author=TEAM, licence="Own photo", date=date)
    return name if add_to_photos_json(folder, photo) else None


def status() -> tuple[list[str], list[str]]:
    """(venues with photos, venues with none)."""
    venues = load_places().venues  # also checks every photos.json and that its photos are there
    return [f"{v.id} ({len(v.photos)})" for v in venues if v.photos], [v.id for v in venues if not v.photos]


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Add venue photos (feature 7 step 4).")
    commands = parser.add_subparsers(dest="command", required=True)
    add = commands.add_parser("add", help="add photos by their numbers in cache/commons/<venue>.md")
    add.add_argument("venue")
    add.add_argument("numbers", nargs="+", type=int)
    own = commands.add_parser("add-own", help="add a photo the team took")
    own.add_argument("venue")
    own.add_argument("photo", type=Path)
    own.add_argument("--date", required=True, help='when it was taken, e.g. "2026-11"')
    commands.add_parser("status", help="which venues have photos")
    args = parser.parse_args()

    if args.command != "status" and args.venue not in {v.id for v in load_places().venues}:
        parser.error(f"no venue with id {args.venue!r} in venues.json")
    if args.command == "add":
        print("Added:", ", ".join(add_commons(args.venue, args.numbers)) or "nothing new")
    elif args.command == "add-own":
        print("Added:", add_own(args.venue, args.photo.expanduser(), args.date) or "nothing new")
    have, missing = status()
    print(f"\n{len(have)} venues have photos: {', '.join(have)}")
    print(f"{len(missing)} have none yet: {', '.join(missing) or '-'}")
