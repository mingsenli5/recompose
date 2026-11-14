"""Feature 5, step 1: benches and toilets from OpenStreetMap, and how far each path is from a bench.

The Walking aid / limited energy profile needs somewhere to sit every so often, so every
piece of path gets 'bench_m': metres from its whole line to the nearest bench (or picnic
table), measured the same way as busy_road_m in busy_roads.py.

The benches and toilets are downloaded once (through OSMnx, which asks Overpass) and saved
as backend/data/raw_facilities.json, so later runs need no internet. Feature 6 reuses the
same file for "toilets near this route".
"""

import json
from pathlib import Path

import geopandas as gpd  # comes with OSMnx
import networkx as nx
import osmnx as ox

def kind_of(row) -> str:
    """'bench', 'picnic_table' or 'toilets', from a row of OSMnx's answer."""
    if row.get("amenity") in ("bench", "toilets"):
        return row["amenity"]
    return "picnic_table"


def download_facilities(centre: tuple[float, float], distance_m: int) -> list[dict]:
    """Download benches, picnic tables and toilets around the centre, as plain dicts."""
    tags = {"amenity": ["bench", "toilets"], "leisure": "picnic_table"}
    found = ox.features_from_point(centre, tags=tags, dist=distance_m)
    facilities = []
    for (osm_type, osm_id), row in found.iterrows():
        row = row.dropna()  # columns this place doesn't have come back as NaN
        point = row["geometry"].centroid  # a bench drawn as a short line still gets one point
        facilities.append({
            "kind": kind_of(row),
            "osm": f"{osm_type}/{osm_id}",
            "lat": round(point.y, 7),
            "lon": round(point.x, 7),
            "name": row.get("name"),
            "wheelchair": row.get("wheelchair"),  # toilets: 'yes', 'no', 'limited' or None (unknown)
        })
    return facilities


def load_or_download_facilities(path: Path, centre: tuple[float, float], distance_m: int) -> list[dict]:
    """Use the saved file if there is one; otherwise download and save it."""
    if path.exists():
        print(f"Using saved benches and toilets: {path.name}")
        return json.loads(path.read_text())
    print("Downloading benches and toilets from OpenStreetMap (needs internet)...")
    facilities = download_facilities(centre, distance_m)
    path.write_text(json.dumps(facilities, indent=1))
    print(f"Saved to {path.name}")
    return facilities


def add_bench_distance(graph: nx.MultiDiGraph, facilities: list[dict]) -> None:
    """Give every piece of path 'bench_m': metres from its line to the nearest bench or picnic table."""
    seats = [f for f in facilities if f["kind"] in ("bench", "picnic_table")]
    if not seats:
        raise ValueError("No benches found")
    # Work in metres: project the paths to the local map grid, and the benches to the same grid.
    edges = ox.convert.graph_to_gdfs(ox.project_graph(graph), nodes=False)
    points = gpd.points_from_xy([s["lon"] for s in seats], [s["lat"] for s in seats])
    benches = gpd.GeoDataFrame(geometry=points, crs="epsg:4326").to_crs(edges.crs)
    nearest = edges[["geometry"]].sjoin_nearest(benches, distance_col="bench_m")
    distance = nearest.groupby(level=[0, 1, 2])["bench_m"].min()  # ties give several rows
    for (u, v, k), metres in distance.items():
        graph[u][v][k]["bench_m"] = round(float(metres), 1)
