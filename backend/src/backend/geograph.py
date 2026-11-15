"""Feature 7: Geograph (geograph.org.uk) as a second source of venue photos, alongside Wikimedia Commons.

Every Geograph photo is CC BY-SA 2.0. Commons holds copies of only some of them, and few of the newest,
so asking Geograph directly finds more and newer photos. No key is needed. backend.commons calls
geograph_candidates() for each venue, so the team still gets one list per venue.

One request per venue: the photos nearest the venue's point (Geograph returns them nearest first).
Its search by name was too loose to use: "Collected Books Durham" matched photos from Wolsingham.
"""

import re
import time
from collections.abc import Callable

import httpx

from backend.commons import USER_AGENT, Candidate
from backend.schemas import Venue

API = "https://www.geograph.org.uk/syndicator.php"
NEAR_KM = 0.1  # 100 m, like the Commons search
MOST = 100  # photos per venue

GetJson = Callable[[dict], dict]  # asks Geograph one question; tests pass a fake


def geograph_get(params: dict) -> dict:
    time.sleep(1)  # politely: one request a second
    response = httpx.get(API, params={"format": "JSON"} | params, headers={"User-Agent": USER_AGENT}, timeout=30)
    response.raise_for_status()
    return response.json()


def geograph_id(title: str) -> str | None:
    """The Geograph photo number in a Commons title, e.g. '... - geograph.org.uk - 3841582.jpg' → '3841582'."""
    match = re.search(r"geograph\D{1,20}(\d{4,8})", title, re.IGNORECASE)
    return match.group(1) if match else None


def geograph_candidates(venue: Venue, get: GetJson = geograph_get) -> list[Candidate]:
    answer = get({"location": f"{venue.lat},{venue.lon}", "distance": NEAR_KM, "perpage": MOST})
    found = []
    for item in answer.get("items", []):
        name = re.sub(r"^[A-Z]{1,2}\d{2,8}\s*:\s*", "", item["title"])  # drop the grid reference, e.g. "NZ2742 : "
        thumb = item["thumb"]
        found.append(Candidate(
            title=f"{name} (geograph {item['guid']}).jpg",
            page_url=item["link"],
            image_url=thumb.replace("_120x120.jpg", ".jpg"),  # Geograph's standard size, 640 px wide
            thumb_url=thumb.replace("_120x120.jpg", "_213x160.jpg"),  # a bigger preview to pick from
            author=item["author"],
            licence="CC BY-SA 2.0",
            licence_url=item.get("licence") or "https://creativecommons.org/licenses/by-sa/2.0/",
            date=re.sub(r"(-00)+$", "", item.get("imageTaken") or "") or None,  # "2010-10-00" = day not known
            lat=item["lat"], lon=item["long"], found_by="geograph"))
    return found
