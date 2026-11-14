"""Feature 1, step 3: add hill heights to every point, fix bridges, work out slopes.

Run from the project folder (needs internet once, about 3 minutes):
    uv run --project backend python experiments/elevation.py

Heights come from Open Topo Data's free SRTM 30 m service (no key). It measures the
ground roughly every 30 m, so slopes on very short pieces of path are rough guesses.
"""

from pathlib import Path

import networkx as nx
import osmnx as ox

DATA = Path(__file__).resolve().parent.parent / "backend" / "data"
PATHS_FILE = DATA / "durham_paths.graphml"
OUT_FILE = DATA / "durham_paths_elevation.graphml"

ELEVATION_URL = "https://api.opentopodata.org/v1/srtm30m?locations={locations}"
# Open Topo Data's public limits: 100 points per request, 1 request per second.
BATCH_SIZE = 100
PAUSE_S = 1.1


def is_bridge(edge):
    """True if this piece of path is tagged as a bridge (any value except 'no')."""
    return edge.get("bridge") not in (None, "no")


def fix_bridges(graph):
    """Replace ground heights on bridges with a straight line between the bridge's two ends.

    Height data measures the ground, so points in the middle of a bridge get the height of
    the river below. This makes a flat bridge look like a deep dip. For each bridge, the
    ends are the points where it joins ordinary paths; every point in between gets a height
    blended from the ends, weighted by how close it is to each. Returns how many bridges
    were fixed. Keeps the original height on each point as 'elevation_raw'.
    """
    for _, data in graph.nodes(data=True):
        data.setdefault("elevation_raw", data["elevation"])

    bridge_net = nx.Graph()
    bridge_net.add_edges_from((u, v) for u, v, d in graph.edges(data=True) if is_bridge(d))

    def touches_ordinary_path(node):
        edges = list(graph.out_edges(node, data=True)) + list(graph.in_edges(node, data=True))
        return any(not is_bridge(d) for _, _, d in edges)

    fixed = 0
    for bridge in nx.connected_components(bridge_net):
        ends = [n for n in bridge if bridge_net.degree(n) == 1 and touches_ordinary_path(n)]
        middle = [n for n in bridge if n not in ends]
        if len(ends) < 2 or not middle:
            continue
        for node in middle:
            y, x = graph.nodes[node]["y"], graph.nodes[node]["x"]
            weights = []
            for end in ends:
                distance = ox.distance.great_circle(y, x, graph.nodes[end]["y"], graph.nodes[end]["x"])
                weights.append((1 / max(distance, 0.1), graph.nodes[end]["elevation_raw"]))
            graph.nodes[node]["elevation"] = sum(w * h for w, h in weights) / sum(w for w, _ in weights)
        fixed += 1
    return fixed


def bridge_report(graph):
    """Print each bridge: how deep the false dip was, and its slope after the fix."""
    bridge_edges = [(u, v, d) for u, v, d in graph.edges(data=True) if is_bridge(d)]
    by_name = {}
    for u, v, d in bridge_edges:
        by_name.setdefault(d.get("name") or "(unnamed)", []).append((u, v, d))
    print("\nBridges (false dip = how far the middle sat below the ends before the fix):")
    for name, edges in sorted(by_name.items()):
        nodes = {n for u, v, _ in edges for n in (u, v)}
        dip = max(graph.nodes[n]["elevation"] - graph.nodes[n]["elevation_raw"] for n in nodes)
        steepest = max(d["grade_abs"] for _, _, d in edges)
        print(f"  {name:32s} false dip {dip:5.1f} m, steepest piece after fix {steepest:5.1%}")


if __name__ == "__main__":
    graph = ox.load_graphml(PATHS_FILE)
    print(f"Getting heights for {graph.number_of_nodes()} points (about 3 minutes)...")
    ox.settings.elevation_url_template = ELEVATION_URL
    ox.elevation.add_node_elevations_google(graph, batch_size=BATCH_SIZE, pause=PAUSE_S)

    print(f"Fixed {fix_bridges(graph)} bridges")
    ox.elevation.add_edge_grades(graph, add_absolute=True)
    bridge_report(graph)

    ox.save_graphml(graph, OUT_FILE)
    print(f"\nSaved to {OUT_FILE}")
