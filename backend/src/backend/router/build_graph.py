"""Feature 4: build Durham centre's path network once and save it.

Run from the backend folder:
    uv run python -m backend.router.build_graph

Each step saves its result, so running it again reuses what's already saved and needs
no internet. To download fresh data, delete the file in backend/data/ and run it again.
"""

from collections import Counter
from pathlib import Path

import networkx as nx
import osmnx as ox

from backend.router.heights import add_heights, bridge_report, fix_bridges

# ---- Settings: written once here, so every later step (and the router) uses the same values.

# Durham Market Place. 1500 m each way covers the cathedral, the TLC and the station.
CENTRE = (54.7765, -1.5757)
DISTANCE_M = 1500

DATA = Path(__file__).resolve().parents[3] / "data"  # backend/data/
RAW_PATHS_FILE = DATA / "raw_paths.graphml"
RAW_HEIGHTS_FILE = DATA / "raw_heights.json"

# OpenStreetMap tags kept on each piece of path (steps, slope, surface, bridges, crossings).
PATH_TAGS = [
    "highway", "name", "footway", "sidewalk", "surface", "smoothness",
    "incline", "step_count", "ramp", "handrail", "wheelchair", "width",
    "bridge", "tunnel", "layer", "crossing", "access", "oneway",
]

# OpenStreetMap tags kept on each point: kerbs and barriers, plus what a blind or low-vision
# person needs at a crossing (bumpy paving, a beeping signal, a vibrating cone under the button).
POINT_TAGS = [
    "highway", "kerb", "barrier", "crossing", "wheelchair",
    "tactile_paving", "traffic_signals:sound", "traffic_signals:vibration", "button_operated",
]
CROSSING_DETAIL_TAGS = POINT_TAGS[5:]


# ---- Step 1: paths and crossings from OpenStreetMap (needs internet the first time).

def download_paths() -> nx.MultiDiGraph:
    """Download every walkable path around Durham centre, with the tags above."""
    ox.settings.useful_tags_way = PATH_TAGS
    ox.settings.useful_tags_node = POINT_TAGS
    # simplify=False keeps every point; step 3 joins short pieces itself, keeping crossings.
    return ox.graph_from_point(CENTRE, dist=DISTANCE_M, network_type="walk", simplify=False)


def load_or_download_paths() -> nx.MultiDiGraph:
    """Use the saved download if there is one; otherwise download and save it."""
    if RAW_PATHS_FILE.exists():
        print(f"Using saved paths: {RAW_PATHS_FILE.name}")
        return ox.load_graphml(RAW_PATHS_FILE)
    print("Downloading paths from OpenStreetMap (needs internet, about a minute)...")
    graph = download_paths()
    DATA.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(graph, RAW_PATHS_FILE)
    print(f"Saved to {RAW_PATHS_FILE.name}")
    return graph


def crossing_report(graph: nx.MultiDiGraph) -> None:
    """Print how many points, paths and steps there are, and what's known about crossings."""
    steps = sum(1 for _, _, d in graph.edges(data=True) if d.get("highway") == "steps")
    print(f"Points: {graph.number_of_nodes()}  Paths: {graph.number_of_edges()}  Steps: {steps}")
    crossings = [d for _, d in graph.nodes(data=True) if d.get("highway") in ("crossing", "traffic_signals")]
    print(f"Crossing points: {len(crossings)}")
    for tag in CROSSING_DETAIL_TAGS:
        print(f"  {tag}: {dict(Counter(d[tag] for d in crossings if tag in d))}")


if __name__ == "__main__":
    graph = load_or_download_paths()
    crossing_report(graph)

    # Step 2: heights (heights.py), then the bridge fix.
    add_heights(graph, RAW_HEIGHTS_FILE)
    print(f"Fixed {fix_bridges(graph)} bridges")
    bridge_report(graph)
