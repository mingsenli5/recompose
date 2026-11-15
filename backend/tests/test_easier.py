"""Tests for easier.py: for each stop that makes the day hard, a place of the same kind that makes it easier,
or an honest "no easier one" with why and the closest thing. A small fake network; no internet or Gemini needed."""

import networkx as nx
import pytest

from backend.easier import SWAP_WITHIN_M, easier_options
from backend.plans import build_plan
from backend.schemas import CHECKLIST_ITEMS, Checklist, ChecklistAnswer, Venue
from backend.venues import Places

# FAKE: home S; café A up "Steep Lane" (11%, over the wheelchair 1 in 12, the only way); café B 170 m from A
# on "Flat Lane"; café C next to A but with no photo (not known); café D about 900 m away on the flat; station T.
POINTS = {"S": (54.7680, -1.5800), "A": (54.7700, -1.5800), "B": (54.7715, -1.5790), "C": (54.7705, -1.5810),
          "D": (54.7780, -1.5800), "T": (54.7730, -1.5800), "L": (54.7650, -1.5700)}  # L: a library up a steeper hill


def checked() -> Checklist:
    answers = {item: ChecklistAnswer(answer="yes", reason="fake") for item in CHECKLIST_ITEMS}
    return Checklist(answers=answers, model="fake", checked_by="Team member")


def venue(venue_id, type="cafe", known=True) -> Venue:
    lat, lon = POINTS[venue_id]
    return Venue(id=venue_id, name=f"Café {venue_id}" if type == "cafe" else "Station", type=type, lat=lat, lon=lon,
                 osm="node/1", checklist=checked() if known else None)


def network(b_steep=False, with_d=True) -> nx.MultiDiGraph:
    graph = nx.MultiDiGraph(crs="epsg:4326")
    for name, (lat, lon) in POINTS.items():
        graph.add_node(name, y=lat, x=lon)
    # A (and C behind it) can only be reached up Steep Lane; the station T is on the flat from S.
    edges = [("S", "A", 230, 0.11, "Steep Lane"), ("A", "C", 80, 0.0, "Side Path"), ("S", "T", 600, 0.0, "Station Road"),
             ("S", "B", 400, 0.11 if b_steep else 0.0, "Other Lane" if b_steep else "Flat Lane")]
    if not b_steep:
        edges += [("B", "T", 200, 0.0, "Back Road")]  # a steep B is a dead end, so the only way is the steep one
    if with_d:
        edges += [("S", "D", 1100, 0.0, "Long Road"), ("D", "T", 560, 0.0, "Long Road")]
    edges += [("S", "L", 700, 0.15, "Very Steep Hill")]  # the library L: worse than anything else in the day
    for u, v, length, grade, name in edges:
        piece = {"length": length, "highway": "footway", "surface": "asphalt", "slope_sure": True, "busy_road_m": 500.0,
                 "bench_m": 0.0, "name": name}
        graph.add_edge(u, v, key=0, grade=grade, grade_abs=abs(grade), **piece)
        graph.add_edge(v, u, key=0, grade=-grade, grade_abs=abs(grade), **piece)
    return graph


def places(with_d=True) -> Places:
    venues = [venue("A"), venue("B"), venue("C", known=False), venue("T", type="station"), venue("L", type="library")]
    return Places(venues=venues + ([venue("D")] if with_d else []), facilities=[])


def options(b_steep=False, with_d=True, stops=("A", "T"), profile="wheelchair"):
    graph, where = network(b_steep, with_d), places(with_d)
    by_id = {v.id: v for v in where.venues}
    built = build_plan(graph, where, profile, [by_id[i] for i in stops], POINTS["S"])
    return {o.venue.id: o for o in easier_options(graph, where, profile, built)}, built


def test_a_hard_to_reach_stop_gets_an_easier_place_of_the_same_kind_nearby():
    found, built = options()
    a = found["A"]
    assert a.kind == "swap" and a.swap.venue.id == "B" and not a.swap.further
    assert a.swap.built.score.percent > built.score.percent
    assert a.swap.metres <= SWAP_WITHIN_M
    assert any("Steep Lane" in w for w in a.why_hard)
    assert any("%" in g for g in a.swap.gains)


def test_an_easier_stop_is_offered_even_when_another_stop_is_the_weakest_part_of_the_day():
    # The library L is the hardest part, so the whole day's score (its weakest part) can't rise by swapping A;
    # but swapping A for B still makes A's part of the day easier, and the whole day no worse.
    found, built = options(stops=("A", "L", "T"))
    a = found["A"]
    assert a.kind == "swap" and a.swap.venue.id == "B"
    assert a.swap.built.score.percent >= built.score.percent
    assert any(g.startswith("This part of your day") for g in a.swap.gains)
    if a.swap.built.score.percent == built.score.percent:  # an unchanged whole day isn't shown as a gain
        assert not any(g.startswith("Whole day") for g in a.swap.gains)
        assert "stays at" in a.swap.note and "another part" in a.swap.note


def test_a_place_we_have_no_photo_of_is_never_suggested_as_easier():
    found, _ = options()
    assert found["A"].swap.venue.id != "C"


def test_the_station_is_never_swapped():
    found, _ = options()
    assert found["T"].kind == "kept"


def test_an_easier_place_further_away_is_offered_when_none_nearby_is():
    found, _ = options(b_steep=True)
    a = found["A"]
    assert a.kind == "swap" and a.swap.venue.id == "D" and a.swap.further
    assert "further" in a.message


def test_when_nothing_is_easier_it_says_so_with_why_and_the_closest_thing():
    found, _ = options(b_steep=True, with_d=False)
    a = found["A"]
    assert a.kind == "none" and a.swap is None
    assert a.message.startswith("No easier café")
    assert "Other Lane" in a.why  # the way to the other café is steep too
    assert "no photo" in a.why  # and one of them we can't say about
    assert "Café A" in a.closest and "Steep Lane" in a.closest  # still the easiest; where help is needed


def test_a_stop_that_is_already_easy_is_left_alone():
    found, _ = options(stops=("B", "T"))
    assert found["B"].kind == "fine"


def test_options_for_a_profile_with_no_slope_limit_still_work():
    found, _ = options(profile="blind_low_vision")
    assert set(found) == {"A", "T"}
