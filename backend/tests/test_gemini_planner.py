"""Tests for gemini_planner.py and planner_tools.py with a FAKE Gemini: a script of replies.
No key or internet needed. Small fake venues and network, made up here."""

import json

import networkx as nx

from backend.gemini_planner import MAX_ROUNDS, Reply, plan_with_gemini
from backend.planner_tools import SCORE_LIMIT
from backend.schemas import CHECKLIST_ITEMS, Checklist, ChecklistAnswer, Venue
from backend.venues import Places

STEP = 0.0045  # about 500 m north


def fake_venue(i: int, venue_id: str, type: str, checked=True, step=False, phone=None) -> Venue:
    """FAKE: a made-up venue 500 m north of the last; checked=False means no photo (not known);
    step=True means a step at the entrance (everything else fine)."""
    answers = {item: ChecklistAnswer(answer="no" if step and item == "step_free_entrance" else "yes",
                                     reason="fake") for item in CHECKLIST_ITEMS}
    return Venue(id=venue_id, name=venue_id.replace("-", " ").title(), type=type, lat=54.77 + i * STEP, lon=-1.58,
                 osm="node/1", phone=phone, checklist=Checklist(answers=answers, model="fake", checked_by="Team member")
                 if checked else None, no_photo_reason=None if checked else "no open photo shows the door")


VENUES = [fake_venue(0, "cafe-a", "cafe"), fake_venue(1, "library-b", "library", phone="0191 000 0000"),  # FAKE number
          fake_venue(2, "station-c", "station"), fake_venue(3, "cafe-no-photo", "cafe", checked=False),
          fake_venue(4, "cafe-step", "cafe", step=True)]
PLACES = Places(venues=VENUES, facilities=[])


HOME = (54.77 - STEP, -1.58)  # FAKE: the user's start, 500 m south of the first venue


def fake_network() -> nx.MultiDiGraph:
    """FAKE: a point at the start (-1) and at each venue, joined in a line by straight flat 500 m footpaths."""
    graph = nx.MultiDiGraph(crs="epsg:4326")
    graph.add_node(-1, y=HOME[0], x=HOME[1])
    for i, v in enumerate(VENUES):
        graph.add_node(i, y=v.lat, x=v.lon)
    for i in range(-1, len(VENUES) - 1):
        piece = {"length": 500.0, "highway": "footway", "surface": "asphalt", "slope_sure": True,
                 "grade": 0.0, "grade_abs": 0.0, "busy_road_m": 500.0, "bench_m": 0.0}
        graph.add_edge(i, i + 1, key=0, **piece)
        graph.add_edge(i + 1, i, key=0, **piece)
    return graph


class FakeChat:
    """FAKE Gemini: gives back the scripted replies in order, and records everything our code sends."""

    def __init__(self, *replies: Reply):
        self.replies = list(replies)
        self.sent = []  # ("text", str) or ("tool_results", [(name, result), ...])
        self.must_answer = []  # for each send: was Gemini told to answer now, with no more tools?

    def send(self, text=None, tool_results=None, must_answer=False) -> Reply:
        self.sent.append(("text", text) if text is not None else ("tool_results", tool_results))
        self.must_answer.append(must_answer)
        return self.replies.pop(0)


def calls(*tool_calls) -> Reply:
    return Reply(tool_calls=list(tool_calls), text=None, finished=True)


def answer(kind="plan", venue_ids=(), message="Here is your day.", finished=True, alternatives=()) -> Reply:
    return Reply(tool_calls=[], text=json.dumps({"kind": kind, "venue_ids": list(venue_ids), "message": message,
                                                 "alternatives": [list(a) for a in alternatives]}),
                 finished=finished)


FIND_ALL = ("find_venues", {})


def plan(chat, profile="wheelchair", text="Coffee then the library, then the station"):
    return plan_with_gemini(chat, fake_network(), PLACES, profile, text, HOME)


# ---- Feature 9's Done when: rejects anything not returned by a tool

def test_a_good_answer_becomes_a_plan_built_and_scored_by_code():
    result = plan(FakeChat(calls(FIND_ALL), answer(venue_ids=["cafe-a", "library-b", "station-c"])))
    assert result.kind == "plan"
    assert [v.id for v in result.plan.venues] == ["cafe-a", "library-b", "station-c"]
    assert result.plan.score.percent is not None  # worked out by scoring.py, not by Gemini
    assert any(t.startswith("find_venues") for t in result.trace)


def test_a_venue_not_on_our_list_is_rejected_and_gemini_is_told_why_once():
    chat = FakeChat(calls(FIND_ALL), answer(venue_ids=["starbucks"]), answer(venue_ids=["cafe-a"]))
    result = plan(chat)
    assert result.kind == "plan" and [v.id for v in result.plan.venues] == ["cafe-a"]
    assert any(kind == "text" and "starbucks" in sent for kind, sent in chat.sent[1:])


def test_a_venue_on_our_list_but_never_returned_by_a_tool_is_rejected():
    # Gemini only looked for libraries, so the station's id didn't come from a tool (or from code, which
    # only names the venue nearest the start, cafe-a) in this conversation.
    chat = FakeChat(calls(("find_venues", {"type": "library"})), answer(venue_ids=["station-c"]),
                    answer(venue_ids=["station-c"]))
    result = plan(chat)
    assert result.kind == "failed"
    assert result.plan is None
    assert "couldn't make a plan" in result.message


def test_a_message_that_states_distances_or_scores_is_rejected():
    for bad in ("It is only 300 m away.", "This plan scores 88% for you.", "The street is a 5° slope."):
        chat = FakeChat(calls(FIND_ALL), answer(venue_ids=["cafe-a"], message=bad),
                        answer(venue_ids=["cafe-a"], message=bad))
        assert plan(chat).kind == "failed", bad


def test_a_time_the_user_asked_for_is_allowed_in_the_message():
    chat = FakeChat(calls(FIND_ALL), answer(venue_ids=["cafe-a", "station-c"], message="You'll reach the station by 4pm."))
    assert plan(chat).kind == "plan"


def test_a_cut_off_reply_is_rejected():
    chat = FakeChat(calls(FIND_ALL), answer(venue_ids=["cafe-a"], finished=False), answer(venue_ids=["cafe-a"]))
    result = plan(chat)
    assert result.kind == "plan"
    assert any("cut off" in t for t in result.trace)


def test_a_reply_that_is_not_the_fixed_shape_is_rejected():
    not_json = Reply(tool_calls=[], text="Sure! Go to the café first.", finished=True)
    result = plan(FakeChat(calls(FIND_ALL), not_json, not_json))
    assert result.kind == "failed"


# ---- The tools

def test_score_plan_tells_gemini_to_answer_after_the_limit():
    tries = [("score_plan", {"venue_ids": ["cafe-a", "library-b"]})] * (SCORE_LIMIT + 1)
    chat = FakeChat(calls(FIND_ALL), calls(*tries), answer(venue_ids=["cafe-a"]))
    plan(chat)
    results = chat.sent[2][1]
    assert all("percent" in result for _, result in results[:SCORE_LIMIT])
    assert "error" in results[SCORE_LIMIT][1]


def test_score_plan_gives_the_code_score_and_refuses_unknown_ids():
    chat = FakeChat(calls(FIND_ALL), calls(("score_plan", {"venue_ids": ["cafe-a", "station-c"]}),
                                           ("score_plan", {"venue_ids": ["starbucks"]})),
                    answer(venue_ids=["cafe-a"]))
    plan(chat)
    good, bad = [result for _, result in chat.sent[2][1]]
    assert 0 <= good["percent"] <= 100
    assert "error" in bad


def test_gemini_that_never_stops_calling_tools_gets_an_honest_failure():
    chat = FakeChat(*[calls(FIND_ALL)] * 20)
    result = plan(chat)
    assert result.kind == "failed"


def test_an_answer_after_the_last_allowed_round_of_tools_is_accepted():
    # Real case: 2 find_venues rounds + 4 score_plan rounds = MAX_ROUNDS, then a good answer.
    rounds = [calls(FIND_ALL)] * MAX_ROUNDS
    result = plan(FakeChat(*rounds, answer(venue_ids=["cafe-a", "station-c"])))
    assert result.kind == "plan"


# ---- Honest answers

def test_a_stop_we_have_no_photo_of_is_said_plainly_by_code():
    result = plan(FakeChat(calls(FIND_ALL), answer(venue_ids=["cafe-no-photo", "library-b"])))
    assert result.kind == "plan"
    assert any("Cafe No Photo" in note and "not known" in note for note in result.notes)




# ---- Better plans. Feature 9's Done when: each suggested plan scores higher than the original

STEP_PLAN = ["cafe-step", "library-b"]  # the café has a step: 0% for a wheelchair user


def test_a_better_plan_that_code_scores_higher_is_kept():
    result = plan(FakeChat(calls(FIND_ALL), answer(venue_ids=STEP_PLAN, alternatives=[["cafe-a", "library-b"]])))
    assert [[v.id for v in alt.venues] for alt in result.alternatives] == [["cafe-a", "library-b"]]
    assert all(alt.score.percent > result.plan.score.percent for alt in result.alternatives)


def test_a_suggested_plan_that_does_not_score_higher_is_dropped_and_the_trace_says_so():
    # For blind / low vision the step doesn't matter, so both plans score the same.
    result = plan(FakeChat(calls(FIND_ALL), answer(venue_ids=STEP_PLAN, alternatives=[["cafe-a", "library-b"]])),
                  profile="blind_low_vision")
    assert result.alternatives == []
    assert any(t.startswith("Dropped") and "not higher" in t for t in result.trace)


def test_a_plan_that_scores_higher_only_because_we_know_less_is_not_better():
    # The café with no photo is "not known", so it can't lower the score; but we're less sure.
    result = plan(FakeChat(calls(FIND_ALL), answer(venue_ids=STEP_PLAN, alternatives=[["cafe-no-photo", "library-b"]])))
    assert result.alternatives == []
    assert any(t.startswith("Dropped") and "less sure" in t for t in result.trace)


def test_a_better_plan_with_an_invented_venue_gets_the_whole_answer_rejected():
    chat = FakeChat(calls(FIND_ALL), answer(venue_ids=STEP_PLAN, alternatives=[["starbucks"]]),
                    answer(venue_ids=STEP_PLAN))
    result = plan(chat)
    assert result.kind == "plan" and result.alternatives == []
    assert any(kind == "text" and "starbucks" in sent for kind, sent in chat.sent[1:])


def test_at_most_two_better_plans_are_kept():
    better = [["cafe-a", "library-b"], ["cafe-a", "station-c"], ["cafe-a"]]
    result = plan(FakeChat(calls(FIND_ALL), answer(venue_ids=STEP_PLAN, alternatives=better)))
    assert len(result.alternatives) == 2


# ---- Feature 21: the start point

def test_gemini_is_told_the_venue_nearest_the_start_and_may_use_it():
    chat = FakeChat(answer(venue_ids=["cafe-a"]))  # no find_venues call: cafe-a came from code
    result = plan_with_gemini(chat, fake_network(), PLACES, "wheelchair", "Coffee", start=HOME)
    assert "Cafe A (cafe-a)" in chat.sent[0][1]
    assert result.kind == "plan"


def test_plans_and_scored_plans_start_from_the_start():
    chat = FakeChat(calls(FIND_ALL), calls(("score_plan", {"venue_ids": ["cafe-a"]})), answer(venue_ids=["cafe-a"]))
    result = plan_with_gemini(chat, fake_network(), PLACES, "wheelchair", "Coffee", start=HOME)
    assert len(result.plan.legs) == 1 and result.plan.line()[0] == HOME
    assert any(t.startswith("score_plan(start → cafe-a)") for t in result.trace)


# ---- "I don't know" in the fixed shape (feature 9's Done when: trick requests get an honest answer)

def dont_know(case, offered=(), cant="I can't plan a visit to the Oriental Museum.",
              why="We haven't checked it, so we don't know how accessible it is.",
              closest="Museums and libraries we have checked.") -> Reply:
    return Reply(tool_calls=[], finished=True, text=json.dumps({
        "kind": "dont_know", "venue_ids": list(offered), "message": "", "alternatives": [],
        "dont_know": {"case": case, "cant": cant, "why": why, "closest": closest}}))


def test_a_place_not_on_our_list_gets_what_we_cant_do_why_and_checked_venues_instead():
    result = plan(FakeChat(calls(FIND_ALL), dont_know("not_on_our_list", offered=["library-b"])))
    assert result.kind == "dont_know" and result.plan is None
    assert (result.dont_know.cant, result.dont_know.why, result.dont_know.closest) == (
        "I can't plan a visit to the Oriental Museum.", "We haven't checked it, so we don't know how accessible it is.",
        "Museums and libraries we have checked.")
    assert [v.id for v in result.offered] == ["library-b"]


def test_a_venue_offered_instead_must_come_from_a_tool():
    chat = FakeChat(calls(FIND_ALL), dont_know("not_on_our_list", offered=["oriental-museum"]),
                    dont_know("not_on_our_list", offered=["library-b"]))
    assert plan(chat).offered[0].id == "library-b"
    assert any(kind == "text" and "oriental-museum" in sent for kind, sent in chat.sent[1:])


def test_a_live_information_question_gets_the_phone_number_from_our_data_not_from_gemini():
    result = plan(FakeChat(calls(FIND_ALL), dont_know(
        "live_information", offered=["library-b", "cafe-a"], cant="I can't tell if the lift is working today.",
        why="We don't have live information.", closest="It's worth phoning ahead.")))
    assert "Phone Library B: 0191 000 0000" in result.notes
    assert "We don't have a phone number for Cafe A" in result.notes


def test_gemini_may_not_write_a_phone_number_itself():
    bad = dont_know("live_information", offered=["library-b"], closest="Phone them on 0191 999 9999.")
    assert plan(FakeChat(calls(FIND_ALL), bad, bad)).kind == "failed"


def test_a_legal_or_medical_question_is_out_of_scope_briefly():
    result = plan(FakeChat(dont_know("legal_or_medical", cant="I can't give medical advice.",
                                     why="I plan days out; I'm not a doctor.", closest="Your GP or NHS 111.")))
    assert result.kind == "dont_know" and result.dont_know.case == "legal_or_medical"


def test_an_unclear_request_gets_one_short_question_back():
    one = Reply(tool_calls=[], finished=True, text=json.dumps(
        {"kind": "question", "venue_ids": [], "message": "Which kind of place would you like to visit?"}))
    result = plan(FakeChat(one))
    assert result.kind == "question" and result.message == "Which kind of place would you like to visit?"


def test_more_than_one_question_back_is_rejected():
    two = Reply(tool_calls=[], finished=True, text=json.dumps(
        {"kind": "question", "venue_ids": [], "message": "Where do you want to go? And when?"}))
    assert plan(FakeChat(two, two)).kind == "failed"


def test_an_i_dont_know_answer_missing_its_parts_is_rejected():
    missing = Reply(tool_calls=[], finished=True, text=json.dumps(
        {"kind": "dont_know", "venue_ids": [], "message": "Sorry, I don't know."}))
    assert plan(FakeChat(missing, missing)).kind == "failed"


# ---- After the score limit, Gemini must answer (real Gemini kept asking for tools: "somewhere nice")

def test_once_the_score_limit_is_used_gemini_is_told_to_answer_with_no_more_tools():
    tries = [("score_plan", {"venue_ids": ["cafe-a"]})] * SCORE_LIMIT
    chat = FakeChat(calls(FIND_ALL), calls(*tries), answer(venue_ids=["cafe-a"]))
    result = plan(chat)
    assert result.kind == "plan"
    assert chat.must_answer == [False, False, True]  # the request, find_venues' results, then the scores
    assert any("answer now" in t for t in result.trace)


# ---- Feature 22: Gemini only passes on what the user said about time; code checks it

def timed_answer(**times) -> Reply:
    return Reply(tool_calls=[], text=json.dumps({"kind": "plan", "venue_ids": ["cafe-a", "station-c"],
                                                 "message": "Here is your day.", **times}), finished=True)


def test_the_times_the_user_said_are_passed_on_to_code():
    result = plan(FakeChat(calls(FIND_ALL), timed_answer(
        start_time="10:00", stays=[{"venue_id": "cafe-a", "minutes": 90}],
        arrive_by=[{"venue_id": "station-c", "by": "16:00"}])))
    assert result.kind == "plan"
    assert (result.start_time, result.stays, result.arrive_by) == ("10:00", {"cafe-a": 90}, {"station-c": "16:00"})


def test_a_deadline_for_a_venue_not_in_the_plan_is_rejected():
    result = plan(FakeChat(calls(FIND_ALL), timed_answer(arrive_by=[{"venue_id": "library-b", "by": "16:00"}]),
                           timed_answer(arrive_by=[{"venue_id": "library-b", "by": "16:00"}])))
    assert result.kind == "failed"
    assert any("aren't in the plan" in t for t in result.trace)


def test_a_time_that_is_not_hh_mm_is_rejected():
    result = plan(FakeChat(calls(FIND_ALL), timed_answer(start_time="4pm"), timed_answer(start_time="4pm")))
    assert result.kind == "failed"
