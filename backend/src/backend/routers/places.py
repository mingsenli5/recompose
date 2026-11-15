"""Feature 18: the Places page. Anyone who can open the app can use these (no team code, by the team's choice).
Photos can be changed for any place; a starting place's are changed on a copy, so "Reset to defaults" restores them.

    POST   /api/venues                 add a venue (name, type, where it is); "not known" until it has photos
    DELETE /api/venues/{id}            delete a venue (an added one, or a default one until a reset)
    POST   /api/venues/{id}/photos     add photos to an added venue; Gemini fills its checklist and boxes problems
    DELETE /api/venues/{id}/photos/{file}  delete a photo; Gemini checks the rest again (none left: not known)
    POST   /api/venues/{id}/check      ask Gemini again (e.g. after it failed)
    POST   /api/venues/{id}/backup     use the TLC's ready-made result instead (if Gemini fails on stage)
    POST   /api/venues/reset           back to the defaults
"""

from pathlib import Path
from typing import Annotated

import networkx as nx
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from backend.place_changes import (NO_PHOTO_YET, PhotoChecker, add_photos, add_venue, check_photos, delete_photo,
                                   get_photo_checker, is_added, make_editable, remove_venue, reset, use_backup)
from backend.router.area import OUTSIDE_MESSAGE, covers
from backend.router.network import get_network
from backend.schemas import NewVenue, PhotoCheck, Venue
from backend.venues import get_changes_dir, load_places

router = APIRouter(prefix="/api")
ChangesDir = Annotated[Path, Depends(get_changes_dir)]


def venues_now(changes_dir: Path) -> dict[str, Venue]:
    return {v.id: v for v in load_places(changes_dir=changes_dir).venues}


def known_venue(changes_dir: Path, venue_id: str) -> None:
    if venue_id not in venues_now(changes_dir):
        raise HTTPException(404, f"We don't have a venue called {venue_id}.")


def added_venue(changes_dir: Path, venue_id: str) -> None:
    known_venue(changes_dir, venue_id)
    if not is_added(changes_dir, venue_id):
        raise HTTPException(400, "The TLC's ready-made result can only be used for places added on this page.")


# "reset" must come before the {venue_id} routes below.
@router.post("/venues/reset")
def reset_places(changes_dir: ChangesDir) -> dict:
    reset(changes_dir)
    return {"venues": len(venues_now(changes_dir))}


@router.post("/venues")
def new_venue(new: NewVenue, changes_dir: ChangesDir,
              network: Annotated[nx.MultiDiGraph, Depends(get_network)]) -> Venue:
    if not covers(network, new.lat, new.lon):
        raise HTTPException(400, OUTSIDE_MESSAGE)
    venue_id = add_venue(changes_dir, new, set(venues_now(changes_dir)))
    return venues_now(changes_dir)[venue_id]


@router.delete("/venues/{venue_id}")
def delete_venue(venue_id: str, changes_dir: ChangesDir) -> dict:
    if venue_id not in venues_now(changes_dir):
        raise HTTPException(404, f"We don't have a venue called {venue_id}.")
    remove_venue(changes_dir, venue_id)
    return {"removed": venue_id}


@router.post("/venues/{venue_id}/photos")
async def venue_photos(venue_id: str, changes_dir: ChangesDir,
                       checker: Annotated[PhotoChecker | None, Depends(get_photo_checker)],
                       photos: Annotated[list[UploadFile], File()]) -> PhotoCheck:
    known_venue(changes_dir, venue_id)
    try:
        add_photos(changes_dir, venue_id, [(p.filename or "photo", await p.read()) for p in photos])
    except ValueError as error:
        raise HTTPException(400, f"That doesn't look like a photo ({error}).") from None
    gemini, message = check_photos(changes_dir, venue_id, checker)
    return PhotoCheck(venue=venues_now(changes_dir)[venue_id], gemini=gemini, message=message)


@router.delete("/venues/{venue_id}/photos/{file}")
def delete_venue_photo(venue_id: str, file: str, changes_dir: ChangesDir,
                       checker: Annotated[PhotoChecker | None, Depends(get_photo_checker)]) -> PhotoCheck:
    known_venue(changes_dir, venue_id)
    try:
        left = delete_photo(changes_dir, venue_id, file)
    except KeyError:
        raise HTTPException(404, f"There's no photo called {file} here.") from None
    if left == 0:
        return PhotoCheck(venue=venues_now(changes_dir)[venue_id], gemini="no_photos",
                          message=f"No photos left, so it's not known again. {NO_PHOTO_YET}")
    gemini, message = check_photos(changes_dir, venue_id, checker)
    return PhotoCheck(venue=venues_now(changes_dir)[venue_id], gemini=gemini, message=message)


@router.post("/venues/{venue_id}/check")
def check_again(venue_id: str, changes_dir: ChangesDir,
                checker: Annotated[PhotoChecker | None, Depends(get_photo_checker)]) -> PhotoCheck:
    known_venue(changes_dir, venue_id)
    make_editable(changes_dir, venue_id)
    gemini, message = check_photos(changes_dir, venue_id, checker)
    return PhotoCheck(venue=venues_now(changes_dir)[venue_id], gemini=gemini, message=message)


@router.post("/venues/{venue_id}/backup")
def backup(venue_id: str, changes_dir: ChangesDir) -> Venue:
    added_venue(changes_dir, venue_id)
    use_backup(changes_dir, venue_id)
    return venues_now(changes_dir)[venue_id]
