"""Feature 6: venues and facilities, read from files and searched in Python (no database).

    venues:      test-data/venues/venues.json (21 places, drafted from OpenStreetMap, checked by the team),
                 plus each venue's photos and checklist in test-data/venues/<id>/ (feature 7);
                 then the team's changes from the Places page (feature 18), kept apart in
                 test-data/uploaded-images/ (added.json, removed.json, a folder of photos per added venue),
                 so "Reset to defaults" only has to empty that folder (keeping tlc-demo/, the TLC's demo photos)
    facilities:  backend/data/raw_facilities.json (benches, picnic tables, toilets; saved in feature 5)

The data is tiny (about 25 venues and 370 facilities), so every search simply measures the
distance to every place. All distances go through metres_from(), so "within 300 m" means the
same thing everywhere: on the map, in the score and in Gemini's answers.
"""

import json
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path
from typing import Annotated

from fastapi import Depends

import geopandas as gpd  # comes with OSMnx
from shapely.geometry import LineString, Point
from shapely.geometry.base import BaseGeometry

from backend.router.build_graph import RAW_FACILITIES_FILE
from backend.schemas import Checklist, Facility, Venue, VenuePhoto, VenueType

VENUES_FILE = Path(__file__).resolve().parents[3] / "test-data" / "venues" / "venues.json"
CHANGES_DIR = VENUES_FILE.parents[1] / "uploaded-images"  # only tlc-demo/ is in git
ADDED_FILE, REMOVED_FILE = "added.json", "removed.json"


@dataclass(frozen=True)
class Places:
    venues: list[Venue]
    facilities: list[Facility]
    folders: dict[str, Path] = field(default_factory=dict)  # venue id -> its folder (photos, checklist)


def get_changes_dir() -> Path:
    """Where the Places page keeps its changes (tests swap in a temporary folder)."""
    return CHANGES_DIR


def read_list(changes_dir: Path, name: str) -> list:
    path = changes_dir / name
    return json.loads(path.read_text()) if path.exists() else []


def load_venue_folder(folder: Path) -> tuple[list[VenuePhoto], Checklist | None, str | None]:
    """Feature 7: a venue's photos, checklist and (if it has no photos) why not, from its own folder
    (test-data/venues/<id>/: photos.json, checklist.json, no_photo.txt).

    A missing folder or file just means "none yet". A photo listed but not on disk, a checklist
    pointing at a photo that isn't listed, or a no-photo reason next to photos stops here, naming the folder."""
    photos_file, checklist_file, reason_file = folder / "photos.json", folder / "checklist.json", folder / "no_photo.txt"
    photos = [VenuePhoto(**p) for p in json.loads(photos_file.read_text())] if photos_file.exists() else []
    reason = reason_file.read_text().strip() or None if reason_file.exists() else None
    if photos and reason:
        raise ValueError(f"{folder.name} has photos and no_photo.txt: delete one")
    for photo in photos:
        if not (folder / photo.file).exists():
            raise ValueError(f"{folder.name}/photos.json lists {photo.file}, but the file isn't there")
    if not checklist_file.exists():
        return photos, None, reason
    checklist = Checklist(**json.loads(checklist_file.read_text()))
    listed = {p.file for p in photos}
    used = {f for a in checklist.answers.values() for f in a.photos} | {p.photo for p in checklist.problems}
    if used - listed:
        raise ValueError(f"{folder.name}/checklist.json uses photos not in photos.json: {', '.join(sorted(used - listed))}")
    return photos, checklist, reason


def load_places(venues_file: Path = VENUES_FILE, facilities_file: Path = RAW_FACILITIES_FILE,
                changes_dir: Path | None = None) -> Places:
    """Read both files, and each venue's folder next to venues.json (feature 7); then, if changes_dir is
    given, the Places page's changes (feature 18): default venues removed, and venues added, each with
    its own folder in changes_dir. A mistake in venues.json (e.g. "9am" for a time) stops here, naming the venue."""
    venues, folders = [], {}
    removed = set(read_list(changes_dir, REMOVED_FILE)) if changes_dir else set()
    for v in json.loads(venues_file.read_text()):
        written_here = v.pop("photos", None), v.pop("checklist", None), v.pop("no_photo_reason", None)  # empty = defaults
        if any(written_here):
            raise ValueError(f"{v.get('id')}: photos and checklist go in the venue's folder, not in {venues_file.name}")
        if v["id"] in removed:
            continue
        # A starting place whose photos were changed on the Places page has a copy in changes_dir (feature 18).
        copy = changes_dir / v["id"] if changes_dir else None
        folders[v["id"]] = copy if copy and copy.is_dir() else venues_file.parent / v["id"]
        photos, checklist, reason = load_venue_folder(folders[v["id"]])
        venues.append(Venue(**v, photos=photos, checklist=checklist, no_photo_reason=reason))
    for v in read_list(changes_dir, ADDED_FILE) if changes_dir else []:
        folders[v["id"]] = changes_dir / v["id"]
        photos, checklist, reason = load_venue_folder(folders[v["id"]])
        venues.append(Venue(**v, photos=photos, checklist=checklist, no_photo_reason=reason))
    ids = [v.id for v in venues]
    if len(ids) != len(set(ids)):
        raise ValueError(f"Two venues share an id in {venues_file.name}")
    facilities = [Facility(**f) for f in json.loads(facilities_file.read_text())]
    return Places(venues, facilities, folders)


VENUES_DIR = VENUES_FILE.parent  # each venue's photos are in VENUES_DIR/<id>/


def get_venues_dir() -> Path:
    """Where the venue folders are, for serving photos (feature 10). Tests swap in a folder of their own."""
    return VENUES_DIR


@cache
def get_places(changes_dir: Annotated[Path, Depends(get_changes_dir)] = CHANGES_DIR) -> Places:
    """The venues and facilities for the API (with the Places page's changes), read on the first request
    and then kept until a change clears them (get_places.cache_clear() in place_changes.py).

    Routes ask for them with Depends(get_places), so tests can swap in small fake lists."""
    return load_places(changes_dir=changes_dir)


def metres_from(target: BaseGeometry, places: list) -> list[float]:
    """Metres from the target (a point or a line, in lon/lat) to each place (anything with lat and lon).

    Works on the local map grid in metres (the right UTM zone for wherever the places are)."""
    if not places:
        return []
    points = gpd.GeoSeries(gpd.points_from_xy([p.lon for p in places], [p.lat for p in places]), crs="epsg:4326")
    grid = points.estimate_utm_crs()
    target_m = gpd.GeoSeries([target], crs="epsg:4326").to_crs(grid).iloc[0]
    return [float(d) for d in points.to_crs(grid).distance(target_m)]


def along_line(line: list[tuple[float, float]], places: list) -> tuple[float, list[tuple[float, float]]]:
    """For a route line [(lat, lon), ...]: its length in metres, and for each place (anything with lat
    and lon), (metres from the line, metres along the line to the nearest point on it).

    Measured from the whole line, not just its corners, on the same map grid as metres_from()."""
    shape = gpd.GeoSeries([LineString([(lon, lat) for lat, lon in line])], crs="epsg:4326")
    grid = shape.estimate_utm_crs()
    line_m = shape.to_crs(grid).iloc[0]
    found = []
    if places:
        points = gpd.GeoSeries(gpd.points_from_xy([p.lon for p in places], [p.lat for p in places]), crs="epsg:4326")
        found = [(float(line_m.distance(pt)), float(line_m.project(pt))) for pt in points.to_crs(grid)]
    return float(line_m.length), found


def within(target: BaseGeometry, places: list, within_m: float) -> list[tuple[object, float]]:
    """The places within within_m of the target, nearest first, each with its distance in metres."""
    found = [(p, round(d, 1)) for p, d in zip(places, metres_from(target, places)) if d <= within_m]
    return sorted(found, key=lambda pair: pair[1])


def find_venues(places: Places, near: tuple[float, float], within_m: float,
                venue_type: VenueType | None = None) -> list[tuple[Venue, float]]:
    """Venues (of one type, or all) within within_m of a point (lat, lon), nearest first.
    e.g. find_venues(places, cathedral, 300, "cafe")."""
    lat, lon = near
    candidates = [v for v in places.venues if venue_type is None or v.type == venue_type]
    return within(Point(lon, lat), candidates, within_m)


def facilities_near_route(places: Places, line: list[tuple[float, float]], within_m: float,
                          kind: str | None = None) -> list[tuple[Facility, float]]:
    """Facilities (of one kind, or all) within within_m of any part of a route line [(lat, lon), ...],
    nearest first. Measured from the whole line, not just its corners, like bench_m in feature 5."""
    shape = LineString([(lon, lat) for lat, lon in line]) if len(line) > 1 else Point(line[0][1], line[0][0])
    candidates = [f for f in places.facilities if kind is None or f.kind == kind]
    return within(shape, candidates, within_m)
