"""Feature 4, step 5 (bench_m added in feature 5): save the finished path network, and load it for the router (feature 5).

What each piece of path carries (besides OpenStreetMap's own tags, like highway and surface):
    length            metres
    grade, grade_abs  slope, measured over at least 30 m where possible (slopes.py)
    slope_measured_m  how long the stretch the slope was measured over is
    slope_sure        True if we trust the slope (✅), False if not (🟡)
    busy_road_m       metres to the nearest busy road (busy_roads.py)
    bench_m           metres to the nearest bench or picnic table (benches.py)
And each point: elevation (after the bridge fix), elevation_raw (before it), and any
crossing tags (tactile_paving, traffic_signals:sound, traffic_signals:vibration, ...).
"""

from functools import cache
from pathlib import Path

import networkx as nx
import osmnx as ox

NETWORK_FILE = Path(__file__).resolve().parents[3] / "data" / "durham_network.graphml"


def true_false(text: str) -> bool:
    """Read 'True' / 'False' back from the saved file. (Plain bool() would read 'False' as True.)"""
    if text not in ("True", "False"):
        raise ValueError(f"Expected True or False, got {text!r}")
    return text == "True"


NODE_TYPES = {"elevation_raw": float}
EDGE_TYPES = {"slope_measured_m": float, "slope_sure": true_false, "busy_road_m": float, "bench_m": float}


def save_network(graph: nx.MultiDiGraph, path: Path = NETWORK_FILE) -> None:
    """Save the finished network as a GraphML file."""
    ox.save_graphml(graph, path)


def load_network(path: Path = NETWORK_FILE) -> nx.MultiDiGraph:
    """Load the finished network, with numbers as numbers and True/False as True/False."""
    return ox.load_graphml(path, node_dtypes=NODE_TYPES, edge_dtypes=EDGE_TYPES)


@cache
def get_network() -> nx.MultiDiGraph:
    """The Durham network for POST /api/route, loaded on the first request and then kept.

    Routes ask for it with Depends(get_network), so tests can swap in a small fake network
    with app.dependency_overrides (see tests/conftest.py)."""
    return load_network()
