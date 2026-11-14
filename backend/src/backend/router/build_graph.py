"""Feature 4: build Durham centre's path network once and save it.

Run from the backend folder:
    uv run python -m backend.router.build_graph

Each step saves its result, so running it again reuses what's already saved and needs
no internet. To download fresh data, delete the file in backend/data/ and run it again.
"""

import time
from collections import Counter
from pathlib import Path

import networkx as nx
import osmnx as ox

from backend.router.benches import add_bench_distance, load_or_download_facilities
from backend.router.busy_roads import BUSY_ROAD_TYPES, add_busy_road_distance
from backend.router.heights import add_heights, bridge_report, fix_bridges
from backend.router.network import NETWORK_FILE, load_network, save_network
from backend.router.slopes import add_slopes

# ---- Settings: written once here, so every later step (and the router) uses the same values.

# Durham Market Place. 1500 m each way covers the cathedral, the TLC and the station.
CENTRE = (54.7765, -1.5757)
DISTANCE_M = 1500

DATA = Path(__file__).resolve().parents[3] / "data"  # backend/data/
RAW_PATHS_FILE = DATA / "raw_paths.graphml"
RAW_HEIGHTS_FILE = DATA / "raw_heights.json"
RAW_FACILITIES_FILE = DATA / "raw_facilities.json"  # benches and toilets (feature 5; feature 6 reuses it)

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


# ---- Step 3: join short pieces into longer stretches, then slopes (slopes.py).

def join_short_pieces(graph: nx.MultiDiGraph) -> nx.MultiDiGraph:
    """Join pieces of path between junctions into one longer piece, without losing anything that
    matters: a point stays if it has any crossing, kerb or barrier tag, and pieces are never
    joined across a change in any path tag (e.g. steps, a bridge, a new street, a new surface)."""
    return ox.simplify_graph(graph, node_attrs_include=POINT_TAGS, edge_attrs_differ=PATH_TAGS)


def slope_report(graph: nx.MultiDiGraph, label: str) -> None:
    """Print how many pieces look very steep (over 30%) or steeper than a ramp should be (1 in 12)."""
    grades = [d.get("grade_abs", 0) for _, _, d in graph.edges(data=True)]
    over_30 = sum(g > 0.30 for g in grades)
    over_ramp = sum(g > 1 / 12 for g in grades)
    print(f"{label}: {len(grades)} pieces, {over_30} over 30%, {over_ramp} steeper than 1 in 12 (8.3%)")


def steepest_streets(graph: nx.MultiDiGraph, count: int = 8) -> None:
    """Print the steepest named streets whose slope we're sure of, as a sense check."""
    best: dict[str, tuple[float, float]] = {}
    for _, _, d in graph.edges(data=True):
        if d["slope_sure"] and d.get("name") and isinstance(d["name"], str):
            if d["grade_abs"] > best.get(d["name"], (0, 0))[0]:
                best[d["name"]] = (d["grade_abs"], d["slope_measured_m"])
    print("Steepest named streets (sure slopes only):")
    for name, (grade, length) in sorted(best.items(), key=lambda kv: -kv[1][0])[:count]:
        print(f"  {name:28s} {grade:5.1%} over {length:.0f} m")


def busy_report(graph: nx.MultiDiGraph) -> None:
    """Print how much of the network is near busy roads, and the distance for a few known places."""
    footpaths = [d for _, _, d in graph.edges(data=True) if d.get("highway") not in BUSY_ROAD_TYPES]
    bands = Counter("under 25 m" if d["busy_road_m"] < 25 else "25-100 m" if d["busy_road_m"] < 100 else "over 100 m"
                    for d in footpaths)
    print(f"Paths (not counting the busy roads themselves) by distance from a busy road: {dict(bands)}")
    for name in ["Milburngate", "North Road", "Silver Street", "Prebends Bridge", "Palace Green"]:
        found = [d["busy_road_m"] for _, _, d in graph.edges(data=True) if d.get("name") == name]
        if found:
            print(f"  {name:16s} nearest {min(found):5.0f} m, furthest {max(found):5.0f} m")


def bench_report(graph: nx.MultiDiGraph, facilities: list[dict]) -> None:
    """Print how many benches and toilets there are, and how much of the network is near a bench."""
    kinds = Counter(f["kind"] for f in facilities)
    toilets = Counter(f["wheelchair"] or "unknown" for f in facilities if f["kind"] == "toilets")
    print(f"Benches: {kinds['bench']}  Picnic tables: {kinds['picnic_table']}  "
          f"Toilets: {kinds['toilets']} (wheelchair: {dict(toilets)})")
    bands = Counter("under 50 m" if d["bench_m"] < 50 else "50-150 m" if d["bench_m"] < 150 else "over 150 m"
                    for _, _, d in graph.edges(data=True))
    print(f"Paths by distance from a bench: {dict(bands)}")


if __name__ == "__main__":
    graph = load_or_download_paths()
    crossing_report(graph)

    # Step 2: heights (heights.py), then the bridge fix.
    add_heights(graph, RAW_HEIGHTS_FILE)
    print(f"Fixed {fix_bridges(graph)} bridges")
    bridge_report(graph)

    # Step 3: slopes. First piece by piece, as in feature 1, to compare.
    ox.elevation.add_edge_grades(graph, add_absolute=True)
    slope_report(graph, "Before (each short piece on its own)")
    graph = join_short_pieces(graph)
    add_slopes(graph)
    slope_report(graph, "After (stretches of at least 30 m)")
    sure = sum(d["slope_sure"] for _, _, d in graph.edges(data=True))
    print(f"Slope sure on {sure} of {graph.number_of_edges()} pieces ({sure / graph.number_of_edges():.0%})")
    steepest_streets(graph)
    crossing_report(graph)  # same crossing counts as before joining = no crossing points lost

    # Step 4: distance to busy roads (busy_roads.py), for the Sensory profile.
    add_busy_road_distance(graph)
    busy_report(graph)

    # Step 5: distance to the nearest bench (benches.py), for the Walking aid / limited energy profile.
    facilities = load_or_download_facilities(RAW_FACILITIES_FILE, CENTRE, DISTANCE_M)
    add_bench_distance(graph, facilities)
    bench_report(graph, facilities)

    # Step 6: save, then load it back the way the router will (network.py).
    save_network(graph)
    start = time.perf_counter()
    loaded = load_network()
    print(f"Saved {NETWORK_FILE.name}: {loaded.number_of_nodes()} points, {loaded.number_of_edges()} pieces, "
          f"loads in {time.perf_counter() - start:.1f} s")
