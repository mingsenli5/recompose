"""Feature 4, step 4: how far each piece of path is from a busy road (for the Sensory profile).

There's no open noise data for Durham, so "quiet" stands in as "far from busy roads"
(shown 🟡 in the app; see BRIEF.md, "Faked for the demo"). Distance is measured from the
whole line of each piece, not just its ends, so a long path that passes right beside a
main road in its middle counts as close to it.
"""

import networkx as nx
import osmnx as ox

# OpenStreetMap road types counted as busy: the main roads through Durham (e.g. the A690).
BUSY_ROAD_TYPES = ["trunk", "trunk_link", "primary", "primary_link", "secondary", "secondary_link"]


def add_busy_road_distance(graph: nx.MultiDiGraph) -> None:
    """Give every piece of path 'busy_road_m': metres from its line to the nearest busy road."""
    # Work in metres: project to the local map grid (OSMnx picks the right UTM zone).
    edges = ox.convert.graph_to_gdfs(ox.project_graph(graph), nodes=False)
    busy = edges[edges["highway"].isin(BUSY_ROAD_TYPES)][["geometry"]]
    if busy.empty:
        raise ValueError("No busy roads found in the network")
    nearest = edges[["geometry"]].sjoin_nearest(busy, distance_col="busy_road_m")
    distance = nearest.groupby(level=[0, 1, 2])["busy_road_m"].min()  # ties give several rows
    for (u, v, k), metres in distance.items():
        graph[u][v][k]["busy_road_m"] = round(float(metres), 1)
