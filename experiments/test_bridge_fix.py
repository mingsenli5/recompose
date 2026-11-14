"""Small test for fix_bridges, using a fake 6-point street with a bridge in the middle.

Run from the project folder (no internet needed):
    uv run --project backend python experiments/test_bridge_fix.py
"""

import networkx as nx

from elevation import fix_bridges


def fake_street():
    """Six points in a straight east-west line, equally spaced. B-C-D-E is a bridge over a river.

    Heights: banks at 50 m (B) and 53 m (E); the ground under the bridge middle is the river, 20 m.
    """
    graph = nx.MultiDiGraph()
    heights = {"A": 50, "B": 50, "C": 20, "D": 20, "E": 53, "F": 53}
    for i, (name, height) in enumerate(heights.items()):
        graph.add_node(name, y=54.77, x=-1.58 + i * 0.0003, elevation=height)
    for u, v in zip("ABCDE", "BCDEF"):
        tags = {"bridge": "yes"} if u in "BCD" else {}
        graph.add_edge(u, v, **tags)
        graph.add_edge(v, u, **tags)
    return graph


def test_middle_of_bridge_becomes_straight_line():
    graph = fake_street()
    assert fix_bridges(graph) == 1
    # C is 1/3 of the way from B (50 m) to E (53 m); D is 2/3 of the way.
    assert abs(graph.nodes["C"]["elevation"] - 51) < 0.01
    assert abs(graph.nodes["D"]["elevation"] - 52) < 0.01


def test_bridge_ends_and_ordinary_paths_unchanged():
    graph = fake_street()
    fix_bridges(graph)
    for name, height in {"A": 50, "B": 50, "E": 53, "F": 53}.items():
        assert graph.nodes[name]["elevation"] == height
    assert graph.nodes["C"]["elevation_raw"] == 20  # original height kept


if __name__ == "__main__":
    test_middle_of_bridge_becomes_straight_line()
    test_bridge_ends_and_ordinary_paths_unchanged()
    print("PASS: bridge fix tests")
