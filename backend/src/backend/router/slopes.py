"""Feature 4, step 3: a slope for every piece of path, measured over at least 30 m.

Heights come in whole metres, measured about every 30 m, so the slope of a short piece on
its own is mostly noise (a 4 m piece crossing a 1 m jump in the data looks like 25%).
So each piece's slope is measured over a longer stretch: the piece plus the pieces that
carry on along the same path either side of it, until the stretch is at least 30 m long.

Each piece gets:
    grade             rise / distance along the stretch, + is uphill from u to v
    grade_abs         the same without the sign
    slope_measured_m  how long the stretch it was measured over is
    slope_sure        False if the stretch is under 30 m, or the piece is a bridge
                      (bridge ends get heights blurred with the riverbanks), so the router
                      can show it as 🟡 instead of trusting it
"""

import networkx as nx

from backend.router.heights import is_bridge

MIN_SLOPE_LENGTH_M = 30  # the spacing of the SRTM height data


def same_path(a: dict, b: dict) -> bool:
    """True if piece b carries on the same path as piece a (same name and same kind of path)."""
    return a.get("name") == b.get("name") and a.get("highway") == b.get("highway")


def next_piece(graph: nx.MultiDiGraph, here, came_from, piece: dict, forward: bool):
    """The one piece that carries on the same path past 'here', as (next point, length); None if
    there's a junction, a dead end or a change of path."""
    if forward:
        options = [(w, d) for _, w, d in graph.out_edges(here, data=True) if w != came_from]
    else:
        options = [(w, d) for w, _, d in graph.in_edges(here, data=True) if w != came_from]
    options = [(w, d) for w, d in options if same_path(piece, d)]
    points = {w for w, _ in options}
    if len(points) != 1:
        return None
    w = points.pop()
    return w, min(d["length"] for x, d in options if x == w)


def add_slopes(graph: nx.MultiDiGraph, min_length: float = MIN_SLOPE_LENGTH_M) -> None:
    """Give every piece of path a slope measured over at least min_length metres where possible."""
    for u, v, piece in graph.edges(data=True):
        start, end, total = u, v, piece["length"]
        behind, ahead = v, u  # the point we came from at each end, so we don't turn back
        used = {u, v}
        while total < min_length:
            grew = False
            step = next_piece(graph, end, ahead, piece, forward=True)
            if step and step[0] not in used:
                ahead, end = end, step[0]
                total += step[1]
                used.add(end)
                grew = True
            if total < min_length:
                step = next_piece(graph, start, behind, piece, forward=False)
                if step and step[0] not in used:
                    behind, start = start, step[0]
                    total += step[1]
                    used.add(start)
                    grew = True
            if not grew:
                break
        rise = graph.nodes[end]["elevation"] - graph.nodes[start]["elevation"]
        grade = rise / total if total > 0 else 0.0
        piece["grade"] = round(grade, 4)
        piece["grade_abs"] = round(abs(grade), 4)
        piece["slope_measured_m"] = round(total, 1)
        piece["slope_sure"] = total >= min_length and not is_bridge(piece)
