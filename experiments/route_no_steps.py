"""Feature 1, step 2: route TLC -> Durham station with every step removed.

Run from the project folder (works offline, from the saved file):
    uv run --project backend python experiments/route_no_steps.py
"""

from pathlib import Path

import networkx as nx
import numpy as np
import osmnx as ox

GRAPH_FILE = Path(__file__).resolve().parent.parent / "backend" / "data" / "durham_paths.graphml"

# Looked up once with ox.geocode (OpenStreetMap's Nominatim), then written in here.
TLC = (54.7672211, -1.5762136)
STATION = (54.7799643, -1.5819682)


def is_steps(edge):
    """True if this piece of path is tagged as steps in OpenStreetMap."""
    return edge.get("highway") == "steps"


def without_steps(graph):
    """Return a copy of the graph with every steps path taken out."""
    step_free = graph.copy()
    step_free.remove_edges_from([(u, v, k) for u, v, k, d in graph.edges(keys=True, data=True) if is_steps(d)])
    return step_free


def nearest_point(graph, lat, lon):
    """Return the graph point closest to (lat, lon)."""
    ids = list(graph.nodes)
    lats = np.array([graph.nodes[n]["y"] for n in ids])
    lons = np.array([graph.nodes[n]["x"] for n in ids])
    return ids[int(np.argmin(ox.distance.great_circle(lat, lon, lats, lons)))]


def describe(graph, route, label):
    """Print the route's length, how many step pieces it uses, and the streets it follows."""
    edges = [min(graph[u][v].values(), key=lambda d: d["length"]) for u, v in zip(route, route[1:])]
    length = sum(e["length"] for e in edges)
    steps = sum(1 for e in edges if is_steps(e))
    names = []
    for e in edges:
        name = e.get("name") or f"(unnamed {e.get('highway')})"
        if not names or names[-1] != name:
            names.append(name)
    print(f"\n{label}: {length:.0f} m, {steps} step pieces")
    print("  via: " + " -> ".join(names))
    return steps


if __name__ == "__main__":
    full = ox.load_graphml(GRAPH_FILE)
    start, end = nearest_point(full, *TLC), nearest_point(full, *STATION)

    ordinary = nx.shortest_path(full, start, end, weight="length")
    describe(full, ordinary, "Ordinary shortest route (steps allowed)")

    step_free = without_steps(full)
    try:
        route = nx.shortest_path(step_free, start, end, weight="length")
    except nx.NetworkXNoPath:
        raise SystemExit("\nFAIL: no step-free route exists between TLC and the station.")

    steps_used = describe(step_free, route, "Step-free route")
    print("\nPASS: step-free route uses no steps" if steps_used == 0 else "\nFAIL: step-free route still uses steps")
