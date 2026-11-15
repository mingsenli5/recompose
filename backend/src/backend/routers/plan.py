"""POST /api/plan: the user's profile and request in, a day plan out."""

from typing import Annotated

import networkx as nx
from fastapi import APIRouter, Depends, HTTPException

from backend.planner import Planner, get_planner
from backend.router.area import OUTSIDE_MESSAGE, covers
from backend.router.network import get_network
from backend.schemas import PlanAnswer, PlanRequest

router = APIRouter(prefix="/api")


@router.post("/plan")
def make_plan(request: PlanRequest, planner: Annotated[Planner, Depends(get_planner)],
              network: Annotated[nx.MultiDiGraph, Depends(get_network)]) -> PlanAnswer:
    """Ask the planner for a plan (or an honest "I don't know"). FastAPI has already checked the request's shape; a start
    outside the area we cover is refused politely (error 400, with the reason)."""
    if not covers(network, *request.start):
        raise HTTPException(400, OUTSIDE_MESSAGE)
    return planner(request.profile, request.text, request.start)
