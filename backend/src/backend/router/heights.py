"""Feature 4, step 2: a ground height for every point, and the bridge fix.

Heights come from Open Topo Data's free SRTM 30 m service (no key). It measures the ground
roughly every 30 m, in whole metres. Every height fetched is saved in raw_heights.json, so
a rebuild asks the service only about points it hasn't seen, and usually needs no internet.
"""

import json
import time
import urllib.parse
import urllib.request
from pathlib import Path

import networkx as nx
import osmnx as ox

HEIGHTS_URL = "https://api.opentopodata.org/v1/srtm30m?locations={locations}"
# Open Topo Data's public limits: 100 points per request, 1 request per second.
BATCH_SIZE = 100
PAUSE_S = 1.1
RETRY_WAITS_S = [5, 15, 45]  # if a request fails, wait this long before each new try


def fetch_heights(points: list[tuple[float, float]]) -> list[float]:
    """Ask Open Topo Data for the height in metres of up to 100 (lat, lon) points, in order."""
    locations = "|".join(f"{lat:.7f},{lon:.7f}" for lat, lon in points)
    url = HEIGHTS_URL.format(locations=urllib.parse.quote(locations, safe=",|."))
    request = urllib.request.Request(url, headers={"User-Agent": "recompose-hackathon"})
    with urllib.request.urlopen(request, timeout=30) as response:
        reply = json.load(response)
    # Check the reply before using it: right status, one height per point, no gaps.
    if reply.get("status") != "OK" or len(reply.get("results", [])) != len(points):
        raise ValueError(f"Unexpected reply from Open Topo Data: {str(reply)[:200]}")
    heights = [r.get("elevation") for r in reply["results"]]
    if any(h is None for h in heights):
        raise ValueError("Open Topo Data has no height for some points")
    return heights


def fetch_with_retries(points: list[tuple[float, float]]) -> list[float]:
    """fetch_heights, but try again (waiting longer each time) if the service fails."""
    for wait in RETRY_WAITS_S:
        try:
            return fetch_heights(points)
        except (OSError, ValueError) as error:
            print(f"  Open Topo Data failed ({error}); trying again in {wait} s...")
            time.sleep(wait)
    return fetch_heights(points)  # last try: if this fails too, the error stops the build


def add_heights(graph: nx.MultiDiGraph, cache_file: Path) -> None:
    """Give every point an 'elevation' in metres, from the saved file or Open Topo Data."""
    saved = json.loads(cache_file.read_text()) if cache_file.exists() else {}
    missing = [n for n in graph.nodes if str(n) not in saved]
    if missing:
        print(f"Getting heights for {len(missing)} points (about {len(missing) // 100 * 1.2 / 60:.0f} minutes)...")
    for start in range(0, len(missing), BATCH_SIZE):
        batch = missing[start:start + BATCH_SIZE]
        heights = fetch_with_retries([(graph.nodes[n]["y"], graph.nodes[n]["x"]) for n in batch])
        saved.update({str(n): h for n, h in zip(batch, heights)})
        cache_file.write_text(json.dumps(saved))  # saved after every batch, so a crash loses little
        time.sleep(PAUSE_S)
    for node, data in graph.nodes(data=True):
        data["elevation"] = float(saved[str(node)])


def is_bridge(edge: dict) -> bool:
    """True if this piece of path is tagged as a bridge (any value except 'no')."""
    return edge.get("bridge") not in (None, "no")


def fix_bridges(graph: nx.MultiDiGraph) -> int:
    """Replace ground heights on bridges with a straight line between the bridge's two ends.

    Height data measures the ground, so points in the middle of a bridge get the height of
    the river below. This makes a flat bridge look like a deep dip. For each bridge, the
    ends are the points where it joins ordinary paths; every point in between gets a height
    blended from the ends, weighted by how close it is to each. Returns how many bridges
    were fixed. Keeps the original height on each point as 'elevation_raw'.
    (Moved from experiments/elevation.py, unchanged.)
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


def bridge_report(graph: nx.MultiDiGraph) -> None:
    """Print each named bridge: how deep the false dip was before the fix, and how far its ends differ."""
    by_name: dict[str, set] = {}
    for u, v, d in graph.edges(data=True):
        if is_bridge(d):
            by_name.setdefault(d.get("name") or "(unnamed)", set()).update((u, v))
    print("Bridges (false dip = how far the middle sat below the straight line before the fix):")
    for name, nodes in sorted(by_name.items()):
        if name == "(unnamed)":
            continue
        dip = max(graph.nodes[n]["elevation"] - graph.nodes[n]["elevation_raw"] for n in nodes)
        print(f"  {name:32s} false dip {dip:5.1f} m")
    print(f"  ...plus {len(by_name.get('(unnamed)', ()))} points on unnamed bridges")
