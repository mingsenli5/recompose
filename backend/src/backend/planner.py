"""Hands the plan route its planner, as a FastAPI dependency.

Routes ask for the planner with Depends(get_planner), so tests can swap it for a fake
with app.dependency_overrides. Feature 9 changes get_planner to return the Gemini planner.
"""

from collections.abc import Callable

from backend.fake_plan import fake_planner
from backend.schemas import Plan, Profile

Planner = Callable[[Profile, str], Plan]


def get_planner() -> Planner:
    """Return the planner to use. FAKE for now: the hard-coded plan in fake_plan.py."""
    return fake_planner
