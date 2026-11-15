"""Tests for expect.py: the verdict ("Manageable on your own" / "with help") and "What to expect".
Small fake pieces, points and venues, made up here; no files or internet needed."""

from datetime import datetime

from backend.expect import verdict, what_to_expect
from backend.schemas import CHECKLIST_ITEMS, Checklist, ChecklistAnswer, MapPiece, MapPoint, Venue
from backend.timing import DayTimes, StopTime

T = datetime(2026, 11, 16, 10, 0)


def piece(length_m=100.0, slope=0.0, name="Fake Street", cannot_use=(), steepness=None, surface="paved",
          busy=None, sure=True) -> MapPiece:
    """FAKE: one made-up piece of a plan's route."""
    if steepness is None:
        steepness = ("level" if abs(slope) <= 2 else "gentle" if abs(slope) < 5
                     else "steep" if abs(slope) <= 100 / 12 else "very_steep")
    return MapPiece(leg=1, line=[(54.77, -1.58), (54.771, -1.58)], length_m=length_m, name=name, grade="confirmed",
                    notes=[],
                    cannot_use=list(cannot_use), slope_percent=slope, steepness=steepness, slope_sure=sure,
                    surface_kind=surface, busy_road=busy, details=[])


def point(level) -> MapPoint:
    return MapPoint(kind="crossing", lat=54.77, lon=-1.58, label="Fake crossing", level=level)


def venue(step_free_entrance="yes", checked=True) -> Venue:
    """FAKE: a made-up café, with every checklist item "yes" except step_free_entrance."""
    checklist = Checklist(answers={item: ChecklistAnswer(answer="yes", reason="fake") for item in CHECKLIST_ITEMS},
                          model="fake", checked_by="Team member") if checked else None
    if checklist:
        checklist.answers["step_free_entrance"] = ChecklistAnswer(answer=step_free_entrance, reason="fake")
    return Venue(id="cafe", name="Fake Café", type="cafe", lat=54.77, lon=-1.58, osm="node/1", checklist=checklist,
                 no_photo_reason=None if checked else "no open photo shows the door")


def times(walk=100, rest=0) -> DayTimes:
    return DayTimes(start=T, stops=[StopTime(arrive=T, leave=T, walk_minutes=walk, rest_minutes=rest, stay_minutes=0)],
                    problems=[])


def fact(facts, label):
    return next(f.value for f in facts if f.label == label)


# ---- The verdict

def test_a_route_with_nothing_over_your_limits_is_manageable_on_your_own():
    v = verdict("wheelchair", [piece(slope=4)], [venue()])
    assert v.level == "alone" and v.headline == "Manageable on your own"


def test_a_slope_over_1_in_12_means_manageable_with_help_and_says_where():
    steep = piece(slope=11.1, name="Station Approach", cannot_use=["slope over 1 in 12 (11.1%)"])
    v = verdict("wheelchair", [piece(), steep], [venue()])
    assert v.level == "with_help" and v.headline == "Manageable with help"
    assert any("Station Approach" in w and "11.1%" in w and "help" in w for w in v.why)


def test_the_verdict_names_the_steepest_streets_first_and_counts_the_rest():
    pieces = [piece(slope=s, name=f"Street {s}", cannot_use=["slope over 1 in 12"]) for s in (9, 12, 10, 11, 8.5)]
    [where] = verdict("wheelchair", pieces, [venue()]).why
    assert "Street 12 (12%), Street 11 (11%), Street 10 (10%) and 2 more" in where


def test_a_step_at_a_venue_entrance_needs_help_for_a_wheelchair_user_but_not_a_blind_user():
    assert verdict("wheelchair", [piece()], [venue(step_free_entrance="no")]).level == "with_help"
    assert verdict("blind_low_vision", [piece()], [venue(step_free_entrance="no")]).level == "alone"


def test_a_venue_we_have_not_checked_is_said_plainly_without_changing_the_verdict():
    v = verdict("wheelchair", [piece()], [venue(checked=False)])
    assert v.level == "alone"
    assert any("Fake Café" in w and "not checked" in w.lower() for w in v.why)


# ---- What to expect

def test_distance_and_time_include_rests():
    facts = what_to_expect("walking_limited_energy", [piece(2400), piece(2100)], [], times(walk=100, rest=15))
    assert fact(facts, "Distance and time") == "4.5 km · about 1 h 40 min on the move, plus 15 min of rests"


def test_the_steepest_part_is_named_with_its_slope():
    facts = what_to_expect("wheelchair", [piece(slope=3), piece(slope=-9.5, name="Saddler Street")], [], None)
    assert fact(facts, "Steepest part") == "Saddler Street, 9.5%"


def test_steep_metres_for_a_wheelchair_count_over_1_in_20_and_over_1_in_12():
    pieces = [piece(300, slope=6), piece(100, slope=10, cannot_use=["slope over 1 in 12 (10%)"]), piece(500)]
    facts = what_to_expect("wheelchair", pieces, [], None)
    assert fact(facts, "Steep parts") == "400 m steeper than 1 in 20 (5%), 100 m of it over 1 in 12 (8.3%)"


def test_steps_crossings_and_cobbles_are_counted():
    pieces = [piece(steepness="steps", name="A"), piece(steepness="steps", name="A"), piece(),
              piece(steepness="steps", name="B"), piece(180, surface="cobbles")]
    facts = what_to_expect("blind_low_vision", pieces, [point("ok"), point("care"), point("care"), point("unknown")],
                           None)
    assert fact(facts, "Steps") == "2 flights"
    assert fact(facts, "Crossings and kerbs") == "2 to take care at, 1 with nothing mapped"
    assert fact(facts, "Surface") == "180 m of cobbles"


def test_good_news_is_said_too():
    facts = what_to_expect("wheelchair", [piece()], [point("ok")], None)
    assert fact(facts, "Steep parts") == "None steeper than 1 in 20 (5%)"
    assert fact(facts, "Crossings and kerbs") == "None to take care at"


def test_each_profile_gets_the_facts_that_matter_to_it():
    pieces = [piece(400, busy="very_close"), piece(300, busy="close")]
    sensory = what_to_expect("sensory", pieces, [], None)
    assert fact(sensory, "Busy roads") == "400 m within 25 m of a busy road, 300 m more within 100 m"
    assert "Busy roads" not in [f.label for f in what_to_expect("wheelchair", pieces, [], None)]
    assert "Steps" not in [f.label for f in what_to_expect("wheelchair", pieces, [], None)]


def test_distance_and_time_count_the_walk_to_a_plain_end_point():
    """A trip straight to a point on the map ("Go") has no stops, only the walk to the end: it isn't 0 min."""
    end = StopTime(arrive=T, leave=T, walk_minutes=37, rest_minutes=5, stay_minutes=0)
    straight = DayTimes(start=T, stops=[], problems=[], end=end)
    facts = what_to_expect("walking_limited_energy", [piece(1500)], [], straight)
    assert fact(facts, "Distance and time") == "1.5 km · about 37 min on the move, plus 5 min of rests"
    # ...and a day with stops and then an end point counts both.
    day = DayTimes(start=T, stops=times(walk=100, rest=15).stops, problems=[], end=end)
    facts = what_to_expect("walking_limited_energy", [piece(2400), piece(2100)], [], day)
    assert fact(facts, "Distance and time") == "4.5 km · about 2 h 17 min on the move, plus 20 min of rests"
