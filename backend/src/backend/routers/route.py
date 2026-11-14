"""POST /api/route: a profile, a start and an end in; a graded, explained route out."""

from typing import Annotated

import networkx as nx
from fastapi import APIRouter, Depends

from backend.router.network import get_network
from backend.router.route import plan_route
from backend.schemas import Route, RouteRequest

router = APIRouter(prefix="/api")


@router.post("/route")
def make_route(request: RouteRequest, network: Annotated[nx.MultiDiGraph, Depends(get_network)]) -> Route:
    """Find the route for this profile. FastAPI has already checked the request's shape."""
    return plan_route(network, request.profile, request.start, request.end)
