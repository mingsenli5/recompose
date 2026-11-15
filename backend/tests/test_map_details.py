"""Tests for router/map_details.py: what the map says about each piece and point of a route.
Made-up pieces and points, using the same tags and lines as the router's rules."""

import pytest

from backend.router.map_details import busy_road, piece_details, point_details, steepness, surface_kind

FLAT = {"highway": "footway", "grade": 0.0, "grade_abs": 0.0, "surface": "asphalt", "busy_road_m": 500.0,
        "bench_m": 10.0}


@pytest.mark.parametrize("grade_abs, words", [
    (0.0, "level"), (0.02, "level"), (0.03, "gentle"), (0.0499, "gentle"),
    (0.05, "steep"), (1 / 12, "steep"), (0.09, "very_steep"), (0.2, "very_steep"),
])
def test_steepness_in_words(grade_abs, words):
    assert steepness({**FLAT, "grade_abs": grade_abs}) == words


def test_steps_are_steps_whatever_their_slope():
    assert steepness({**FLAT, "highway": "steps", "grade_abs": 0.4}) == "steps"


@pytest.mark.parametrize("surface, kind", [
    ("asphalt", "paved"), ("sett", "cobbles"), ("cobblestone", "cobbles"), ("grass", "soft"), (None, "not_mapped"),
])
def test_surface_kind(surface, kind):
    assert surface_kind({**FLAT, "surface": surface}) == kind


@pytest.mark.parametrize("metres, words", [(10, "very_close"), (60, "close"), (150, None)])
def test_busy_road_uses_the_sensory_rules_distances(metres, words):
    assert busy_road({**FLAT, "busy_road_m": metres}) == words


def test_piece_details_in_plain_words():
    steps = {**FLAT, "highway": "steps", "step_count": "12", "handrail": "yes", "surface": None,
             "busy_road_m": 10.0, "bench_m": 120.0}
    assert piece_details(steps) == ["12 steps, with a handrail", "Surface not mapped",
                                    "Busy road under 25 m away", "Nearest bench 120 m away"]
    assert piece_details({**FLAT, "surface": "sett"}) == ["Cobbles", "Nearest bench 10 m away"]


def test_a_crossing_that_beeps_with_tactile_paving_is_fine():
    point = {"highway": "crossing", "crossing": "traffic_signals", "traffic_signals:sound": "yes",
             "tactile_paving": "yes", "kerb": "lowered"}
    found = point_details(point, 54.77, -1.58)
    assert (found.kind, found.level) == ("crossing", "ok")
    assert found.label == "Crossing that beeps or vibrates · tactile paving · lowered kerb"


def test_a_crossing_with_nothing_mapped_is_not_known():
    found = point_details({"highway": "crossing"}, 54.77, -1.58)
    assert (found.kind, found.level, found.label) == ("crossing", "unknown", "Crossing: nothing mapped about it")


def test_a_raised_kerb_needs_care():
    found = point_details({"kerb": "raised"}, 54.77, -1.58)
    assert (found.kind, found.level, found.label) == ("kerb", "care", "Raised kerb")


def test_an_ordinary_point_is_not_shown():
    assert point_details({}, 54.77, -1.58) is None
