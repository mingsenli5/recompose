"""Venues and facilities (feature 6), for the map and for Gemini's tools (feature 9).

    GET  /api/venues                    every venue (optionally of one type), for map pins
    GET  /api/venues/near               venues within a distance of a point, nearest first
    GET  /api/venues/{id}               one venue, with its photos' credits and checklist (feature 10)
    GET  /api/venues/{id}/photos/{file} one of its photos, only if photos.json lists it (feature 10)
    POST /api/facilities/near-route     benches / toilets within a distance of a route line
"""

from pathlib import Path
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import FileResponse

from backend.schemas import FacilityNearby, NearRouteRequest, Venue, VenueNearby, VenueType
from backend.venues import Places, facilities_near_route, find_venues, get_places, get_venues_dir

router = APIRouter(prefix="/api")
PlacesDep = Annotated[Places, Depends(get_places)]


@router.get("/venues")
def all_venues(places: PlacesDep, type: VenueType | None = None) -> list[Venue]:
    return [v for v in places.venues if type is None or v.type == type]


@router.get("/venues/near")
def venues_near(places: PlacesDep, lat: float, lon: float,
                within_m: Annotated[float, Query(gt=0, le=2000)] = 300,
                type: VenueType | None = None) -> list[VenueNearby]:
    """e.g. /api/venues/near?lat=54.7733&lon=-1.5763&within_m=300&type=cafe"""
    found = find_venues(places, (lat, lon), within_m, type)
    return [VenueNearby(venue=v, distance_m=d) for v, d in found]


# These two must stay below /venues/near, or FastAPI would read "near" as a venue id.

def venue_by_id(places: Places, venue_id: str) -> Venue:
    venue = next((v for v in places.venues if v.id == venue_id), None)
    if venue is None:
        raise HTTPException(status_code=404, detail=f"We don't have a venue called {venue_id}.")
    return venue


@router.get("/venues/{venue_id}")
def one_venue(places: PlacesDep, venue_id: str) -> Venue:
    return venue_by_id(places, venue_id)


@router.get("/venues/{venue_id}/photos/{file}")
def venue_photo(places: PlacesDep, venues_dir: Annotated[Path, Depends(get_venues_dir)],
                venue_id: str, file: str) -> FileResponse:
    """Only a file the venue's photos.json lists is sent, so nothing else in the folder can be asked for."""
    venue = venue_by_id(places, venue_id)
    if file not in [photo.file for photo in venue.photos]:
        raise HTTPException(status_code=404, detail=f"{venue.name} has no photo called {file}.")
    return FileResponse(places.folders.get(venue.id, venues_dir / venue.id) / file)  # added venues: their own folder


@router.post("/facilities/near-route")
def facilities_near(request: NearRouteRequest, places: PlacesDep) -> list[FacilityNearby]:
    found = facilities_near_route(places, request.line, request.within_m, request.kind)
    return [FacilityNearby(facility=f, distance_m=d) for f, d in found]
