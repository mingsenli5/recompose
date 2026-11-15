"""Feature 21: the area we cover. This is the only place it's decided: the start check and the
outline drawn on the start map both use it.

The area is the network's own outline (the shape round all its points), plus AREA_MARGIN_M, so a
start just off a path still counts. Anywhere else gets "outside the area we cover".
"""

import geopandas as gpd  # comes with OSMnx
import networkx as nx
from shapely.geometry import MultiPoint, Point
from shapely.geometry.base import BaseGeometry

AREA_MARGIN_M = 100  # a start this far outside the outermost paths still counts
OUTSIDE_MESSAGE = ("That's outside the area we cover (Durham city centre), so we can't plan from there. "
                   "Please choose a start inside the outlined area on the map.")


def area_shape(graph: nx.MultiDiGraph) -> BaseGeometry:
    """The area as a shape in lon/lat: the outline round the network's points, plus the margin
    (measured in metres on the local map grid)."""
    points = gpd.GeoSeries([MultiPoint([(d["x"], d["y"]) for _, d in graph.nodes(data=True)])], crs="epsg:4326")
    grid = points.estimate_utm_crs()
    return points.to_crs(grid).convex_hull.buffer(AREA_MARGIN_M).to_crs("epsg:4326").iloc[0]


def covers(graph: nx.MultiDiGraph, lat: float, lon: float) -> bool:
    """True if (lat, lon) is inside the area we cover."""
    return area_shape(graph).contains(Point(lon, lat))


def outline(graph: nx.MultiDiGraph) -> list[tuple[float, float]]:
    """The area's edge as a closed ring of (lat, lon) points, for the map."""
    return [(round(lat, 6), round(lon, 6)) for lon, lat in area_shape(graph).exterior.coords]
