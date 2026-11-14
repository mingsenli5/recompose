"""Feature 1, step 3 check: slopes along the step-free route TLC -> station.

Run from the project folder (no internet needed):
    uv run --project backend python experiments/check_slopes.py
"""

import networkx as nx
import osmnx as ox

from elevation import OUT_FILE, is_bridge
from route_no_steps import STATION, TLC, nearest_point, without_steps

# UK guidance (Approved Document M) for ramps: no steeper than 1 in 12 (8.3%).
STEEP = 1 / 12


def street_slopes(graph, route):
    """Group the route into runs along the same street; return (name, length m, rise m, bridge?) for each."""
    runs = []
    for u, v in zip(route, route[1:]):
        edge = min(graph[u][v].values(), key=lambda d: d["length"])
        name = edge.get("name") or f"(unnamed {edge.get('highway')})"
        rise = graph.nodes[v]["elevation"] - graph.nodes[u]["elevation"]
        if runs and runs[-1][0] == name:
            _, length, total_rise, bridge = runs[-1]
            runs[-1] = (name, length + edge["length"], total_rise + rise, bridge or is_bridge(edge))
        else:
            runs.append((name, edge["length"], rise, is_bridge(edge)))
    return runs


if __name__ == "__main__":
    graph = ox.load_graphml(OUT_FILE, node_dtypes={"elevation_raw": float})
    step_free = without_steps(graph)
    start, end = nearest_point(graph, *TLC), nearest_point(graph, *STATION)
    route = nx.shortest_path(step_free, start, end, weight="length")

    print("Step-free route TLC -> station, street by street (+ is uphill):")
    for name, length, rise, bridge in street_slopes(step_free, route):
        grade = rise / length if length else 0
        flag = "  <-- steeper than 1 in 12" if abs(grade) > STEEP and length >= 20 else ""
        print(f"  {name:32s} {length:5.0f} m  {rise:+6.1f} m  {grade:+6.1%}{' (bridge)' if bridge else ''}{flag}")

    heights = [graph.nodes[n]["elevation"] for n in route]
    print(f"\nStart {heights[0]:.0f} m, end {heights[-1]:.0f} m, highest {max(heights):.0f} m, lowest {min(heights):.0f} m")
