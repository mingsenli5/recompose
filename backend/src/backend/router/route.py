"""Feature 5, step 3: find a route for one profile, grade it, and explain it.

    plan_route(graph, "wheelchair", start=(lat, lon), end=(lat, lon)) -> Route

1. Snap: start and end move to the nearest point this profile can actually use. (The point
   nearest the TLC is a little dead end reachable only by steps; a wheelchair user starts on
   the main step-free network 38 m away instead, and the route says so.)
2. Route: the lowest-cost route under this profile's rules (profiles.py).
   If nothing is within the wheelchair slope limit, take the least-steep route instead and
   say where it goes over (real case: TLC to the station, Station Approach is 11%, over the 1 in 12 limit).
3. Grade each piece ✅/🟡/⚪ (grading.py) and explain the route: what it avoided compared with
   the ordinary shortest way, and what's still on it.
"""

import math
from collections import defaultdict

import networkx as nx
import numpy as np
import osmnx as ox

from backend.router.grading import CONFIRMED, LIKELY, UNKNOWN, grade_piece
from backend.router.map_details import busy_road, piece_details, point_details, steepness, surface_kind
from backend.router.profiles import Extra, cost_weight, limit_words, piece_cost, piece_extras, slope_limit
from backend.schemas import Route, RoutePiece, RouteSummary

SNAP_WARN_M = 25  # say so if the route has to start or end further than this from where asked
NAMES_SHOWN = 3  # streets named per reason, so the summary stays short


class NoWayRound(Exception):
    """Feature 13: with the blocked parts left out, this profile can't get from start to end at all."""


def without(graph: nx.MultiDiGraph, blocked: set[str]) -> nx.MultiDiGraph:
    """A view of the network without the blocked parts (feature 13), both ways. A part is "u|v", the
    edge id each route piece carries (RoutePiece.edge); nothing is copied."""
    pairs = {frozenset(part.split("|")) for part in blocked}
    return nx.subgraph_view(graph, filter_edge=lambda u, v, k: frozenset((str(u), str(v))) not in pairs)


# ---- 1. Snap

def usable_network(graph: nx.MultiDiGraph, profile: str, max_slope: float) -> nx.MultiDiGraph:
    """A view of the network with only the pieces this profile can use (nothing is copied)."""
    return nx.subgraph_view(
        graph, filter_edge=lambda u, v, k: piece_cost(profile, graph[u][v][k], graph.nodes[v], max_slope) is not None)


def snap(graph: nx.MultiDiGraph, profile: str, lat: float, lon: float) -> tuple[object, float]:
    """The nearest point on the main network this profile can use (slope ignored here, so a
    wheelchair user too gets a start point; step 2 deals with slopes), and how far away it is.

    "Main network" = the biggest set of points you can get between in both directions, so a
    dead end that's only reachable by steps doesn't count. (Not ox.distance.nearest_nodes:
    that needs scikit-learn, which isn't installed.)"""
    main = max(nx.strongly_connected_components(usable_network(graph, profile, math.inf)), key=len)
    points = list(main)
    ys = np.array([graph.nodes[p]["y"] for p in points])
    xs = np.array([graph.nodes[p]["x"] for p in points])
    metres = ox.distance.great_circle(lat, lon, ys, xs)
    best = int(np.argmin(metres))
    return points[best], float(metres[best])


# ---- 2. Route

def least_steep_limit(graph: nx.MultiDiGraph, profile: str, start, end) -> float:
    """The lowest slope limit that still lets the profile get from start to end.

    Tries the slopes of the network's pieces as limits, halving the range each time (binary search)."""
    hard_rules_only = usable_network(graph, profile, math.inf)
    slopes = sorted({d["grade_abs"] for _, _, d in hard_rules_only.edges(data=True) if d["grade_abs"] > slope_limit(profile)})
    low, high = 0, len(slopes) - 1
    while low < high:
        middle = (low + high) // 2
        if nx.has_path(usable_network(graph, profile, slopes[middle]), start, end):
            high = middle
        else:
            low = middle + 1
    return slopes[low]


def best_piece(graph, profile, u, v, max_slope) -> dict:
    """Of the pieces of path between u and v, the one the route used (the cheapest usable one)."""
    usable = [p for p in graph[u][v].values() if piece_cost(profile, p, graph.nodes[v], max_slope) is not None]
    return min(usable, key=lambda p: piece_cost(profile, p, graph.nodes[v], max_slope))


def shortest_piece(graph, u, v) -> dict:
    """Of the pieces of path between u and v, the one the ordinary shortest way used."""
    return min(graph[u][v].values(), key=lambda p: p["length"])


# ---- 3. Explain

def street(piece: dict) -> str:
    name = piece.get("name")
    if isinstance(name, list):  # pieces joined in feature 4 can carry several names
        name = name[0]
    return name or f"unnamed {piece.get('highway', 'path')}"


def short_reason(reason: str) -> str:
    """'steep (6%)' and 'steep (7%)' group together as 'steep'."""
    return reason.split(" (")[0]


def group(found: list[tuple[Extra, dict]]) -> list[str]:
    """[(extra, piece), ...] -> ["steps on Owengate, Dun Cow Lane (23 steps)", ...],
    things that block the way (NEVER) first."""
    names, metres, places, steps = defaultdict(list), defaultdict(float), defaultdict(int), defaultdict(int)
    for extra, piece in sorted(found, key=lambda f: not math.isinf(f[0].metres)):
        key = short_reason(extra.reason)
        if street(piece) not in names[key]:
            names[key].append(street(piece))
        metres[key] += piece["length"]
        places[key] += extra.at_point
        if piece.get("highway") == "steps" and str(piece.get("step_count", "")).isdigit():
            steps[key] += int(piece["step_count"])
    lines = []
    for key, where in names.items():
        more = f" and {len(where) - NAMES_SHOWN} more" if len(where) > NAMES_SHOWN else ""
        if places[key]:
            detail = f"{places[key]} place{'s' * (places[key] > 1)}"
        elif key.startswith("steps") and steps[key]:
            detail = f"{steps[key]} steps"
        else:
            detail = f"{metres[key]:.0f} m"
        lines.append(f"{key} on {', '.join(where[:NAMES_SHOWN])}{more} ({detail})")
    return lines


def line_of(graph, u, v, piece) -> list[tuple[float, float]]:
    """The piece's shape as (lat, lon) points; a straight line if it has no shape stored."""
    if piece.get("geometry") is not None:
        return [(round(y, 7), round(x, 7)) for x, y in piece["geometry"].coords]
    return [(graph.nodes[p]["y"], graph.nodes[p]["x"]) for p in (u, v)]


def plan_route(graph: nx.MultiDiGraph, profile: str, start: tuple[float, float], end: tuple[float, float],
               blocked: set[str] | None = None) -> Route:
    """The route for this profile from start to end (lat, lon), graded and explained.
    blocked: parts the user has blocked (feature 13, e.g. roadworks), as edge ids "u|v": the route goes round
    them, or raises NoWayRound if it can't. Start and end snap on the whole network, so a block can't
    quietly move them."""
    warnings = []
    a, a_m = snap(graph, profile, *start)
    b, b_m = snap(graph, profile, *end)
    if blocked:
        graph = without(graph, blocked)
        if not nx.has_path(usable_network(graph, profile, math.inf), a, b):
            raise NoWayRound()
    for label, metres in (("start", a_m), ("end", b_m)):
        if metres > SNAP_WARN_M:
            warnings.append(f"The route {label}s {metres:.0f} m from where you asked: "
                            "that's the nearest point you can use")

    # Route: within the slope limit if possible, otherwise the least steep.
    max_slope = slope_limit(profile)
    within_limit = nx.has_path(usable_network(graph, profile, max_slope), a, b)
    if not within_limit:
        max_slope = least_steep_limit(graph, profile, a, b)
    path = nx.shortest_path(graph, a, b, weight=cost_weight(graph, profile, max_slope))
    shortest = nx.shortest_path(graph, a, b, weight="length")

    pieces, used, extras_on_route, over_limit, points = [], [], [], [], []
    graded = {CONFIRMED: 0.0, LIKELY: 0.0, UNKNOWN: 0.0}
    unknown_notes = []
    for u, v in zip(path, path[1:]):
        piece, point = best_piece(graph, profile, u, v, max_slope), graph.nodes[v]
        used.append(piece)
        grade, notes = grade_piece(profile, piece, point)
        extras = piece_extras(profile, piece, point)  # with the profile's real limit
        pieces.append(RoutePiece(line=line_of(graph, u, v, piece), edge=f"{u}|{v}", length_m=round(piece["length"], 1),
                                 name=street(piece), grade=grade, notes=notes,
                                 slope_percent=round(piece["grade"] * 100, 1), steepness=steepness(piece),
                                 slope_sure=bool(piece["slope_sure"]), surface_kind=surface_kind(piece),
                                 busy_road=busy_road(piece), details=piece_details(piece),
                                 extra_m=round(sum(e.metres for e in extras if not math.isinf(e.metres)), 1),
                                 cannot_use=[e.reason for e in extras if math.isinf(e.metres)]))
        graded[grade] += piece["length"]
        found = point_details(point, point["y"], point["x"])
        if found is not None:
            points.append(found)
        unknown_notes += [(Extra(0, note), piece) for note in notes if grade == UNKNOWN]
        for extra in extras:
            (over_limit if math.isinf(extra.metres) else extras_on_route).append((extra, piece))

    # Reasons: what was on the ordinary shortest way but not on this route, and why it matters here.
    on_route = set(zip(path, path[1:]))
    avoided = []
    for u, v in zip(shortest, shortest[1:]):
        if (u, v) not in on_route:
            piece = shortest_piece(graph, u, v)
            avoided += [(e, piece) for e in piece_extras(profile, piece, graph.nodes[v])]
    length = sum(p.length_m for p in pieces)
    shortest_length = sum(shortest_piece(graph, u, v)["length"] for u, v in zip(shortest, shortest[1:]))
    if path == shortest:
        reasons = ["Same as the ordinary shortest way"]
    else:
        reasons = [f"Avoided {r}" for r in group(avoided)]
        reasons.append(f"{length - shortest_length:.0f} m longer than the ordinary shortest way ({shortest_length:.0f} m)")

    if not within_limit:
        warnings.append(f"No route stays within the {limit_words(profile)} slope limit; "
                        f"this is the least steep, and it goes over on: {'; '.join(group(over_limit))}")
    warnings += [f"Still on the route: {r}" for r in group(extras_on_route)]
    warnings += [f"Not known: {r}" for r in group(unknown_notes)]

    steps = [p for p in used if p.get("highway") == "steps"]
    shortest_pieces = [(u, v, shortest_piece(graph, u, v)) for u, v in zip(shortest, shortest[1:])]
    shortest_line = [(graph.nodes[a]["y"], graph.nodes[a]["x"])]
    for u, v, piece in shortest_pieces:
        shortest_line += line_of(graph, u, v, piece)[1:]
    steepest = max((p["grade_abs"] for p in used if p.get("highway") != "steps"), default=0.0)
    summary = RouteSummary(
        length_m=round(length), shortest_length_m=round(shortest_length), flights_of_steps=len(steps),
        shortest_flights_of_steps=sum(1 for _, _, p in shortest_pieces if p.get("highway") == "steps"),
        steepest_percent=round(steepest * 100, 1), within_slope_limit=within_limit,
        graded_m={g: round(m) for g, m in graded.items()}, reasons=reasons, warnings=warnings,
    )
    node = graph.nodes
    return Route(profile=profile, start=(node[a]["y"], node[a]["x"]), end=(node[b]["y"], node[b]["x"]),
                 summary=summary, pieces=pieces, points=points, shortest_line=shortest_line)
