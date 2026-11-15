"""Tests for POST /api/plan.

Run from the backend folder:
    uv run python -m pytest
"""

import json
import re

import networkx as nx
import pytest

from backend.fake_plan import STOP_IDS, stop_venues
from backend.gemini_chat import GeminiUnavailable
from backend.gemini_planner import PlannerResult, Reply
from backend.planner import get_chat_maker, get_planner
from backend.saved_answers import get_saved_file, match_key, save_answer
from backend.plans import build_plan
from backend.router.network import NETWORK_FILE, get_network, load_network
from backend.schemas import CHECKLIST_ITEMS, Checklist, ChecklistAnswer, Facility, PlanAnswer, Venue
from backend.venues import Places, get_places, load_places

HOME = (54.77 - 0.0045, -1.58)  # FAKE: the user's start, 500 m south of the first stop
REQUEST = {"profile": "wheelchair", "text": "Coffee near the cathedral, then the library, station by 4",
           "start": list(HOME)}


def fake_venue(i: int, venue_id: str) -> Venue:
    """FAKE: a made-up venue with the stop's id, 500 m apart, with a step at the entrance and
    everything else fine (so it matters to a wheelchair user, not to a blind / low vision user)."""
    answers = {item: ChecklistAnswer(answer="no" if item == "step_free_entrance" else "yes", reason="fake")
               for item in CHECKLIST_ITEMS}
    return Venue(id=venue_id, name=f"Fake {venue_id}", type="cafe", lat=54.77 + i * 0.0045, lon=-1.58,
                 osm="node/1", checklist=Checklist(answers=answers, model="fake", checked_by="Team member"))


@pytest.fixture(autouse=True)
def use_fake_network_and_places(app):
    """FAKE: every test here uses made-up venues with the stops' ids, joined by straight flat
    footpaths, instead of loading real Durham."""
    venues = [fake_venue(i, venue_id) for i, venue_id in enumerate(STOP_IDS)]
    graph = nx.MultiDiGraph(crs="epsg:4326")
    graph.add_node(-1, y=HOME[0], x=HOME[1])
    for i, v in enumerate(venues):
        graph.add_node(i, y=v.lat, x=v.lon)
    for i in range(-1, len(venues) - 1):
        piece = {"length": 500.0, "highway": "footway", "surface": "asphalt", "slope_sure": True,
                 "grade": 0.0, "grade_abs": 0.0, "busy_road_m": 500.0, "bench_m": 0.0}
        graph.add_edge(i, i + 1, key=0, **piece)
        graph.add_edge(i + 1, i, key=0, **piece)
    toilets = [Facility(kind="toilets", osm="node/2", lat=v.lat, lon=v.lon, wheelchair="yes") for v in venues]
    app.dependency_overrides[get_network] = lambda: graph
    app.dependency_overrides[get_places] = lambda: Places(venues=venues, facilities=toilets)


def plan_of(client, **changes) -> dict:
    """POST /api/plan and return the plan in the answer."""
    response = client.post("/api/plan", json={**REQUEST, **changes})
    assert response.status_code == 200, response.text
    return response.json()["plan"]


def test_plan_has_stops_route_and_score(client):
    plan = plan_of(client)
    assert len(plan["stops"]) >= 2
    assert len(plan["route"]) >= 2
    assert 0 <= plan["score"]["percent"] <= 100
    assert 0 <= plan["score"]["sure_percent"] <= 100
    assert plan["score"]["reasons"]


def test_the_score_is_the_real_score_with_a_breakdown_of_legs_venues_and_the_whole_day(client):
    score = plan_of(client)["score"]
    kinds = [part["kind"] for part in score["parts"]]
    assert kinds == ["leg", "venue", "leg", "venue", "leg", "venue", "day"]
    assert score["percent"] == min(p["percent"] for p in score["parts"] if p["percent"] is not None)


def test_the_same_request_scores_differently_for_each_profile(client):
    wheelchair = plan_of(client)["score"]
    blind = plan_of(client, profile="blind_low_vision")["score"]
    assert wheelchair["percent"] < blind["percent"]  # the fake venues have a step at the entrance
    assert any("a step at the entrance" in r for r in wheelchair["reasons"])


def test_profile_and_text_come_back(client):
    plan = plan_of(client, profile="blind_low_vision", text="  library  ")
    assert plan["profile"] == "blind_low_vision"
    assert plan["request_text"] == "library"  # spaces at the ends removed


def test_empty_text_is_refused(client):
    response = client.post("/api/plan", json={**REQUEST, "text": "   "})
    assert response.status_code == 422


def test_unknown_profile_is_refused(client):
    response = client.post("/api/plan", json={**REQUEST, "profile": "jetpack"})
    assert response.status_code == 422


def test_route_uses_the_planner_it_is_given(app, client):
    """The planner can be swapped for a fake: how feature 9 will test Gemini without a key."""

    def test_planner(profile, text, start, demo=False):
        return PlanAnswer(kind="question", message="from the test planner", message_by="code")

    app.dependency_overrides[get_planner] = lambda: test_planner
    answer = client.post("/api/plan", json=REQUEST).json()
    assert answer["message"] == "from the test planner"


@pytest.mark.skipif(not NETWORK_FILE.exists(), reason="run backend.router.build_graph first")
def test_real_route_line_changes_with_the_profile():
    network, places = load_network(), load_places()
    tlc = (54.7672211, -1.5762136)
    wheelchair = build_plan(network, places, "wheelchair", stop_venues(places), tlc).line()
    blind = build_plan(network, places, "blind_low_vision", stop_venues(places), tlc).line()
    assert len(wheelchair) > 10 and len(blind) > 10  # follows the streets, not a few hand-typed points
    assert wheelchair != blind


# ---- Feature 21's Done when

def test_the_plan_starts_from_the_chosen_point(client):
    plan = plan_of(client)
    assert tuple(plan["start"]) == HOME
    assert tuple(plan["route"][0]) == HOME
    assert plan["score"]["parts"][0]["name"] == "Leg 1"


def test_a_start_outside_the_area_gets_outside_the_area_we_cover(client):
    response = client.post("/api/plan", json={**REQUEST, "start": [51.5072, -0.1276]})  # London
    assert response.status_code == 400
    assert "outside the area we cover" in response.json()["detail"]


def test_a_request_with_no_start_is_refused(client):
    response = client.post("/api/plan", json={"profile": "wheelchair", "text": "library"})
    assert response.status_code == 422


# ---- Feature 9: Gemini plans, or the sample plan says honestly why it's shown

class FakeChat:
    """FAKE Gemini: gives back the scripted replies in order (or raises, like a busy Gemini)."""

    def __init__(self, *replies):
        self.replies = list(replies)

    def send(self, text=None, tool_results=None, must_answer=False):
        reply = self.replies.pop(0)
        if isinstance(reply, Exception):
            raise reply
        return reply


def use_fake_gemini(app, *replies):
    app.dependency_overrides[get_chat_maker] = lambda: (lambda: FakeChat(*replies))


def gemini_answer(**answer) -> Reply:
    return Reply(tool_calls=[], text=json.dumps({"venue_ids": [], "message": "", **answer}), finished=True)


FIND_ALL = Reply(tool_calls=[("find_venues", {})], text=None, finished=True)


def test_with_no_gemini_key_the_sample_plan_is_shown_and_says_so(client):
    answer = client.post("/api/plan", json=REQUEST).json()
    assert answer["kind"] == "plan" and answer["message_by"] == "code"
    assert "sample plan" in answer["message"]


def test_gemini_chooses_the_stops_and_code_builds_and_scores_the_plan(app, client):
    use_fake_gemini(app, FIND_ALL, gemini_answer(kind="plan", venue_ids=["durham-station"], message="Straight to the station."))
    answer = client.post("/api/plan", json=REQUEST).json()
    assert answer["kind"] == "plan" and answer["message_by"] == "gemini"
    assert answer["message"] == "Straight to the station."
    assert [s["name"] for s in answer["plan"]["stops"]] == ["Fake durham-station"]
    assert re.fullmatch(r"\d\d:\d\d", answer["plan"]["stops"][0]["arrive"])  # worked out in code (feature 22)
    assert any(t.startswith("find_venues") for t in answer["trace"])


def test_an_i_dont_know_answer_comes_back_in_the_fixed_shape(app, client):
    use_fake_gemini(app, FIND_ALL, gemini_answer(
        kind="dont_know", venue_ids=["clayport-library"],
        dont_know={"case": "not_on_our_list", "cant": "I can't plan a visit to the Oriental Museum.",
                   "why": "We haven't checked it.", "closest": "A library we have checked."}))
    answer = client.post("/api/plan", json=REQUEST).json()
    assert answer["kind"] == "dont_know" and answer["plan"] is None
    assert answer["dont_know"]["cant"] == "I can't plan a visit to the Oriental Museum."
    assert answer["offered"] == ["Fake clayport-library"]


def test_when_gemini_is_busy_the_sample_plan_is_shown_and_says_why(app, client):
    use_fake_gemini(app, GeminiUnavailable("503 high demand"))
    answer = client.post("/api/plan", json=REQUEST).json()
    assert answer["kind"] == "plan" and answer["message_by"] == "code"
    assert "Gemini isn't answering" in answer["message"] and "sample plan" in answer["message"]


# ---- Feature 22: times, worked out in code from what the user said

def test_the_time_the_user_said_reaches_the_plan_and_a_missed_deadline_is_flagged(app, client):
    use_fake_gemini(app, FIND_ALL, gemini_answer(
        kind="plan", venue_ids=["durham-station"], message="Straight to the station.",
        start_time="15:55", arrive_by=[{"venue_id": "durham-station", "by": "16:00"}]))
    plan = client.post("/api/plan", json=REQUEST).json()["plan"]
    assert plan["timing"]["start"] == "15:55" and plan["timing"]["start_asked"]
    [problem] = [p for p in plan["timing"]["problems"] if p["kind"] == "deadline"]
    assert "16:00" in problem["message"] and problem["fix"].startswith("Start by")


def test_the_sample_plan_has_times_too(client):
    plan = client.post("/api/plan", json=REQUEST).json()["plan"]
    assert all(re.fullmatch(r"\d\d:\d\d", s["arrive"]) for s in plan["stops"])
    assert not plan["timing"]["start_asked"]


# ---- Straight there from the first map (no Gemini): to a place's pin ("Go here"), or to an end point ("Go")

def direct(client, **body):
    return client.post("/api/plan/direct", json={"profile": "wheelchair", "start": list(HOME), **body})


def test_go_here_plans_straight_to_a_place_worked_out_by_code(client):
    answer = direct(client, venue_id=STOP_IDS[1]).json()
    assert answer["kind"] == "plan" and answer["message_by"] == "code"
    plan = answer["plan"]
    assert [s["venue_id"] for s in plan["stops"]] == [STOP_IDS[1]] and plan["end_point"] is None
    assert [p["kind"] for p in plan["score"]["parts"]][:2] == ["leg", "venue"]
    assert re.fullmatch(r"\d\d:\d\d", plan["stops"][0]["arrive"])
    assert plan["timing"]["walk_m_per_min"] == 60  # the wheelchair speed in timing.py, for the demo walk clock


def test_go_plans_straight_to_an_end_point_with_its_arrival_time(client):
    end = [54.77 + 0.0045, -1.58]  # where the second fake place is, but as a plain point on the map
    plan = direct(client, end=end).json()["plan"]
    assert plan["stops"] == [] and plan["end_point"] == end
    assert [p["kind"] for p in plan["score"]["parts"]] == ["leg", "day"]
    assert re.fullmatch(r"\d\d:\d\d", plan["timing"]["end_arrive"]) and plan["timing"]["end_walk_minutes"] > 0
    assert plan["route"][-1] == pytest.approx(end, abs=1e-4)


def test_an_end_point_outside_the_area_is_refused(client):
    response = direct(client, end=[51.5, -0.12])
    assert response.status_code == 400 and "outside" in response.json()["detail"]


def test_go_needs_exactly_one_place_or_end_point(client):
    assert direct(client).status_code == 422
    assert direct(client, venue_id=STOP_IDS[1], end=[54.7745, -1.58]).status_code == 422


def test_a_trip_to_an_end_point_can_be_rerouted_and_get_easier_options(client):
    end = [54.77 + 0.0045, -1.58]
    body = {"profile": "wheelchair", "text": "", "start": list(HOME), "venue_ids": [], "end": end, "blocked": [],
            "start_time": "10:00", "start_asked": True, "stays": {}, "arrive_by": {}}
    assert client.post("/api/plan/reroute", json=body).json()["plan"]["end_point"] == end
    assert client.post("/api/plan/easier", json=body).json()["stops"] == []


# ---- Feature 11: demo mode. Real Gemini answers saved for the demo requests, replayed with no internet

class NoGemini:
    """FAKE: a Gemini that's unreachable (network off)."""

    def send(self, *args, **kwargs):
        raise GeminiUnavailable("no internet")


def saved_answer(**changes) -> dict:
    """FAKE: an answer saved earlier from Gemini for the demo request (as demo_record.py writes them)."""
    return {"text": REQUEST["text"], "profile": "wheelchair", "saved_on": "2026-11-15", "kind": "plan",
            "message": "Saved: a coffee, then the library, then the station.", "venue_ids": list(STOP_IDS),
            "alternatives": [], "dont_know": None, "offered": [], "notes": [], "trace": ["find_venues(any type): 3 venues"],
            "start_time": "10:00", "stays": {}, "arrive_by": {STOP_IDS[-1]: "16:00"}, **changes}


@pytest.fixture
def saved(app, tmp_path):
    """A saved-answers file with one answer; returns a function to replace what's in it."""
    path = tmp_path / "saved_answers.json"
    app.dependency_overrides[get_saved_file] = lambda: path

    def write(*answers):
        path.write_text(json.dumps(list(answers)))
    write(saved_answer())
    return write


def test_demo_mode_replays_the_saved_answer_without_asking_gemini(app, client, saved):
    app.dependency_overrides[get_chat_maker] = lambda: (lambda: NoGemini())
    answer = client.post("/api/plan", json={**REQUEST, "demo": True}).json()
    assert answer["kind"] == "plan" and answer["message_by"] == "gemini_saved"
    assert answer["message"] == "Saved: a coffee, then the library, then the station."
    assert [s["venue_id"] for s in answer["plan"]["stops"]] == list(STOP_IDS)
    assert answer["plan"]["timing"]["start"] == "10:00"  # what the user said about time is replayed too
    assert any("saved" in n.lower() and "2026-11-15" in n for n in answer["notes"])  # and said plainly


def test_the_saved_plan_is_routed_and_scored_now_by_code(client, saved):
    plan = client.post("/api/plan", json={**REQUEST, "demo": True}).json()["plan"]
    assert plan["score"]["parts"] and plan["route"] and plan["verdict"]


def test_when_gemini_cant_be_reached_a_matching_saved_answer_is_used_instead_of_the_sample(app, client, saved):
    app.dependency_overrides[get_chat_maker] = lambda: (lambda: NoGemini())
    answer = client.post("/api/plan", json=REQUEST).json()
    assert answer["message_by"] == "gemini_saved"
    assert any("isn't answering" in n for n in answer["notes"])


def test_saved_answers_match_whatever_the_case_spaces_and_punctuation(client, saved):
    text = "  starting AT 10 : an hour for coffee near the cathedral then the library station by 4!! "
    saved(saved_answer(text="Starting at 10: an hour for coffee near the cathedral, then the library, station by 4"))
    answer = client.post("/api/plan", json={**REQUEST, "text": text, "demo": True}).json()
    assert answer["message_by"] == "gemini_saved"


def test_a_saved_answer_for_the_same_profile_comes_first(client, saved):
    saved(saved_answer(profile="blind_low_vision", message="for blind"), saved_answer(message="for wheelchair"))
    answer = client.post("/api/plan", json={**REQUEST, "profile": "blind_low_vision", "demo": True}).json()
    assert answer["message"] == "for blind"


def test_in_demo_mode_a_request_with_no_saved_answer_says_which_ones_work(client, saved):
    answer = client.post("/api/plan", json={**REQUEST, "text": "something else entirely", "demo": True}).json()
    assert answer["kind"] == "failed" and answer["message_by"] == "code"
    assert REQUEST["text"] in answer["message"]


def test_a_saved_i_dont_know_answer_replays_too(client, saved):
    dont_know = {"case": "not_on_our_list", "cant": "I can't plan a visit there.", "why": "We haven't checked it.",
                 "closest": "Here are places we have checked."}
    saved(saved_answer(text="the Oriental Museum", kind="dont_know", venue_ids=[], dont_know=dont_know,
                       offered=[STOP_IDS[0]], message="Not one we know."))
    answer = client.post("/api/plan", json={**REQUEST, "text": "The Oriental Museum", "demo": True}).json()
    assert answer["kind"] == "dont_know" and answer["dont_know"]["cant"] == "I can't plan a visit there."
    assert answer["offered"] == [f"Fake {STOP_IDS[0]}"]


def test_recording_saves_an_answer_and_replaces_one_for_the_same_request(tmp_path):
    path = tmp_path / "saved.json"
    result = PlannerResult(kind="question", message="Which café?", trace=["asked"])
    save_answer(path, result, "wheelchair", "Coffee please")
    save_answer(path, PlannerResult(kind="question", message="Which one?"), "wheelchair", "coffee  please!")
    [entry] = json.loads(path.read_text())
    assert entry["message"] == "Which one?" and entry["profile"] == "wheelchair"


def test_saved_answers_match_with_or_without_apostrophes():
    assert match_key("I'd like to visit the Oriental Museum") == match_key("id like to visit the oriental museum")
    assert match_key("I’d like…") == match_key("Id like")  # a curly apostrophe, as phones type it
