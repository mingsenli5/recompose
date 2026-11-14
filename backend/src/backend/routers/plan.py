"""POST /api/plan: the user's profile and request in, a day plan out."""

from typing import Annotated

from fastapi import APIRouter, Depends

from backend.planner import Planner, get_planner
from backend.schemas import Plan, PlanRequest

router = APIRouter(prefix="/api")


@router.post("/plan")
def make_plan(request: PlanRequest, planner: Annotated[Planner, Depends(get_planner)]) -> Plan:
    """Ask the planner for a plan. FastAPI has already checked the request's shape."""
    return planner(request.profile, request.text)
