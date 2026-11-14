"""Venues and facilities (feature 6), for the map and for Gemini's tools (feature 9).

    GET  /api/venues                    every venue (optionally of one type), for map pins
    GET  /api/venues/near               venues within a distance of a point, nearest first
    POST /api/facilities/near-route     benches / toilets within a distance of a route line
"""

from typing import Annotated

from fastapi import APIRouter, Depends, Query

from backend.schemas import FacilityNearby, NearRouteRequest, Venue, VenueNearby, VenueType
from backend.venues import Places, facilities_near_route, find_venues, get_places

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


@router.post("/facilities/near-route")
def facilities_near(request: NearRouteRequest, places: PlacesDep) -> list[FacilityNearby]:
    found = facilities_near_route(places, request.line, request.within_m, request.kind)
    return [FacilityNearby(facility=f, distance_m=d) for f, d in found]
