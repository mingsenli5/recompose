"""Small tests for the planner test's checks, using made-up Gemini replies (no key or internet needed).

Run from the project folder:
    uv run --project backend python experiments/test_planner_check.py
"""

from planner_test import parse_plan, plan_route, unknown_venues


def test_listed_venues_pass():
    plan = parse_plan('{"stops": [{"venue": "Vennels", "arrive": "10:00"}, {"venue": "Durham Cathedral"}], "note": ""}')
    assert unknown_venues(plan) == []


def test_invented_venue_is_caught():
    plan = parse_plan('{"stops": [{"venue": "Vennels"}, {"venue": "Starbucks"}], "note": ""}')
    assert unknown_venues(plan) == ["Starbucks"]


def test_near_miss_name_is_caught():
    plan = parse_plan('{"stops": [{"venue": "Durham Cathedral (north door)"}], "note": ""}')
    assert unknown_venues(plan) == ["Durham Cathedral (north door)"]


def test_reply_in_code_fences_is_read():
    assert parse_plan('```json\n{"stops": [], "note": "nothing fits"}\n```') == {"stops": [], "note": "nothing fits"}


def test_reply_that_is_not_json_is_rejected():
    assert parse_plan("Sure! First go to the cathedral.") is None
    assert parse_plan('{"note": "no stops key"}') is None


def test_fake_route_refuses_unknown_venues():
    assert "error" in plan_route(["Vennels", "Starbucks"])
    legs = plan_route(["Vennels", "Flat White Kitchen", "Durham Cathedral"])["legs"]
    assert len(legs) == 2 and all(leg["metres"] > 0 for leg in legs)


if __name__ == "__main__":
    for name, test in list(globals().items()):
        if name.startswith("test_"):
            test()
    print("PASS: planner check tests")
