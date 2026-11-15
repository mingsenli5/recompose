"""Hands the plan route its planner, as a FastAPI dependency.

Routes ask for the planner with Depends(get_planner), so tests can swap it for a fake
with app.dependency_overrides. Feature 9 changes get_planner to return the Gemini planner.
"""

from collections.abc import Callable
from functools import partial
from typing import Annotated

import networkx as nx
from fastapi import Depends

from backend.fake_plan import fake_planner
from backend.router.network import get_network
from backend.schemas import Plan, Profile
from backend.venues import Places, get_places

Planner = Callable[[Profile, str, tuple[float, float]], Plan]  # (profile, request text, start (lat, lon))


def get_planner(network: Annotated[nx.MultiDiGraph, Depends(get_network)],
                places: Annotated[Places, Depends(get_places)]) -> Planner:
    """Return the planner to use. FAKE for now: the hard-coded stops in fake_plan.py, with real
    routes and a real score (which tests can swap, like the planner itself)."""
    return partial(fake_planner, network, places)
