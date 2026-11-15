"""GET /api/area: the outline of the area we cover, for the start map (feature 21).

The page draws this outline; it never decides the area itself (router/area.py does).
"""

from typing import Annotated

import networkx as nx
from fastapi import APIRouter, Depends

from backend.router.area import outline
from backend.router.network import get_network

router = APIRouter(prefix="/api")


@router.get("/area")
def area(network: Annotated[nx.MultiDiGraph, Depends(get_network)]) -> dict[str, list[tuple[float, float]]]:
    """The area's edge as a closed ring of (lat, lon) points."""
    return {"outline": outline(network)}
