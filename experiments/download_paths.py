"""Feature 1, step 1: download Durham centre's walking paths once and save them.

Run from the project folder:
    uv run --project backend python experiments/download_paths.py

After this, everything works from the saved file, with no internet needed.
"""

from pathlib import Path

import osmnx as ox

# Durham Market Place. 1500 m each way covers the cathedral, TLC and the station.
CENTRE = (54.7765, -1.5757)
DISTANCE_M = 1500

OUT_FILE = Path(__file__).resolve().parent.parent / "backend" / "data" / "durham_paths.graphml"

# OpenStreetMap tags we need later for accessibility (steps, slope, surface, bridges, kerbs).
PATH_TAGS = [
    "highway", "name", "footway", "sidewalk", "surface", "smoothness",
    "incline", "step_count", "ramp", "handrail", "wheelchair", "width",
    "bridge", "tunnel", "layer", "crossing", "access", "oneway",
]
POINT_TAGS = ["highway", "kerb", "barrier", "crossing", "wheelchair"]


def download():
    """Download the walking network around Durham centre and save it as a GraphML file."""
    ox.settings.useful_tags_way = PATH_TAGS
    ox.settings.useful_tags_node = POINT_TAGS
    # simplify=False keeps every point, so slopes are measured over short pieces of path.
    graph = ox.graph_from_point(CENTRE, dist=DISTANCE_M, network_type="walk", simplify=False)
    OUT_FILE.parent.mkdir(parents=True, exist_ok=True)
    ox.save_graphml(graph, OUT_FILE)
    return graph


def summarise(graph):
    """Print how many points and paths there are, and how many paths are steps."""
    steps = sum(1 for _, _, d in graph.edges(data=True) if d.get("highway") == "steps")
    print(f"Points: {graph.number_of_nodes()}  Paths: {graph.number_of_edges()}  Steps: {steps}")


if __name__ == "__main__":
    print("Downloading from OpenStreetMap (needs internet)...")
    summarise(download())
    print(f"Saved to {OUT_FILE}")

    print("Reloading from the saved file (no internet)...")
    summarise(ox.load_graphml(OUT_FILE))
