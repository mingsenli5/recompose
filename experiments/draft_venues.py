"""Feature 6, step 1: draft the venue list from OpenStreetMap, for the team to check.

Run once from the backend folder (needs internet):
    uv run python ../experiments/draft_venues.py

Writes test-data/venues/venues.json. It never overwrites that file: once it exists, the team
edits it by hand (opening hours, phone numbers, step-free entrances, "checked_by").

DRAFT, not checked: the places were chosen by Claude from well-known Durham venues found in
OpenStreetMap; each one says so until a team member checks it and fills in "checked_by".
The Oriental Museum is left out on purpose: the demo uses it as a place we haven't checked.
"""

import json
from pathlib import Path

import osmnx as ox

CENTRE, DISTANCE_M = (54.7765, -1.5757), 1500  # the same area as the path network (build_graph.py)
OUT = Path(__file__).resolve().parents[1] / "test-data" / "venues" / "venues.json"

# (id, type, OpenStreetMap id). Types: cafe, food, attraction, library (libraries and study
# spaces), shop, station. At least 3 of each, except the one station.
CHOSEN = [
    ("cafedral", "cafe", ("node", 6689604710)),
    ("flat-white-kitchen", "cafe", ("way", 104242096)),
    ("vennels", "cafe", ("way", 575645714)),
    ("leonards", "cafe", ("way", 582631280)),
    ("cafe-cenno", "cafe", ("node", 940851833)),
    ("cosy-club", "food", ("node", 7706946612)),
    ("whitechurch", "food", ("way", 86132269)),
    ("inshanghai", "food", ("node", 940823093)),
    ("bells-fish-and-chips", "food", ("way", 655031413)),
    ("durham-cathedral", "attraction", ("relation", 3584722)),
    ("durham-castle", "attraction", ("way", 81522967)),
    ("cathedral-museum", "attraction", ("node", 6689661473)),
    ("crook-hall-gardens", "attraction", ("way", 290823572)),
    ("tlc", "library", ("way", 737137413)),
    ("palace-green-library", "library", ("way", 1435108905)),
    ("clayport-library", "library", ("way", 95596515)),
    ("bill-bryson-library", "library", ("way", 142676681)),
    ("indoor-market", "shop", ("node", 10276319058)),
    ("sainsburys-local", "shop", ("node", 1602835188)),
    ("monsoon", "shop", ("node", 6854262849)),
    ("collected-books", "shop", ("node", 3778784121)),
    ("durham-station", "station", ("node", 7167810363)),
]

# The OpenStreetMap tags that cover every place above, to find them in one download.
TAGS = {
    "amenity": ["cafe", "restaurant", "library", "place_of_worship", "marketplace"],
    "tourism": ["museum", "attraction"], "historic": ["castle"], "railway": ["station"],
    "building": ["university"], "shop": True,
}


def text(row, *keys):
    """The first of these tags the place has, or None."""
    for key in keys:
        value = row.get(key)
        if isinstance(value, str):
            return value
    return None


def draft() -> list[dict]:
    found = ox.features_from_point(CENTRE, tags=TAGS, dist=DISTANCE_M)
    venues = []
    for venue_id, kind, osm in CHOSEN:
        row = found.loc[osm]
        point = row["geometry"].centroid  # a building outline gets its centre point
        hints = [f"OpenStreetMap {tag}: {value}" for tag, value in
                 (("opening_hours", text(row, "opening_hours")), ("wheelchair", text(row, "wheelchair")))
                 if value]
        venues.append({
            "id": venue_id,
            "name": row["name"],
            "type": kind,
            "lat": round(point.y, 7),
            "lon": round(point.x, 7),
            "entrance": None,  # the team adds the step-free entrance: {"lat", "lon", "note"}
            "opening_hours": None,  # the team adds e.g. {"mon": ["09:00", "17:00"], ...}; a missing day = closed
            "phone": text(row, "phone", "contact:phone"),
            "website": text(row, "website", "contact:website"),
            "osm": f"{osm[0]}/{osm[1]}",
            "checked_by": None,  # the team member who checked this place
            "draft_notes": hints,  # hints from OpenStreetMap for the person checking
        })
    return venues


if __name__ == "__main__":
    if OUT.exists():
        raise SystemExit(f"{OUT} already exists: edit it by hand (this script never overwrites it)")
    venues = draft()
    OUT.write_text(json.dumps(venues, indent=1, ensure_ascii=False) + "\n")
    print(f"Wrote {len(venues)} venues to {OUT}")
