"""Tests for timing.py (feature 22): arrival times, stays, rests, deadlines and opening hours.
Small fake routes and venues, made up here; no files or internet needed."""

from datetime import datetime

from backend.schemas import Route, RoutePiece, RouteSummary, Venue
from backend.timing import REST_MINUTES, STAY_MINUTES, WALK_M_PER_MIN, time_day

MONDAY_10 = datetime(2026, 11, 16, 10, 0)  # a Monday
MAP_FIELDS = dict(slope_sure=True, surface_kind="paved", busy_road=None, details=[], notes=[], grade="confirmed",
                  extra_m=0, cannot_use=[])


def piece(length_m=600, slope_percent=0.0, steps=False) -> RoutePiece:
    """FAKE: one made-up piece of path."""
    return RoutePiece(line=[(54.77, -1.58), (54.771, -1.58)], length_m=length_m, name="Fake Street",
                      slope_percent=slope_percent, steepness="steps" if steps else "level", **MAP_FIELDS)


def leg(*pieces: RoutePiece) -> Route:
    """FAKE: a made-up route from its pieces (only what timing reads is filled in)."""
    summary = RouteSummary(length_m=round(sum(p.length_m for p in pieces)), shortest_length_m=0, flights_of_steps=0,
                           shortest_flights_of_steps=0, steepest_percent=0, within_slope_limit=True, graded_m={},
                           reasons=[], warnings=[])
    return Route(profile="wheelchair", start=(54.77, -1.58), end=(54.771, -1.58), summary=summary,
                 pieces=list(pieces), points=[], shortest_line=[])


def venue(venue_id="cafe", type="cafe", hours=None) -> Venue:
    """FAKE: a made-up venue. hours: e.g. {"mon": ("09:00", "17:00")}; None = not known."""
    return Venue(id=venue_id, name=f"Fake {venue_id}", type=type, lat=54.77, lon=-1.58, osm="node/1",
                 opening_hours=hours)


def clock(when: datetime) -> str:
    return when.strftime("%H:%M")


# ---- Feature 22's Done when

def test_a_slower_profile_arrives_later_on_the_same_route():
    legs, venues = [leg(piece(600))], [venue()]
    wheelchair = time_day(legs, venues, "wheelchair", MONDAY_10)
    walking = time_day(legs, venues, "walking_limited_energy", MONDAY_10)
    assert walking.stops[0].arrive > wheelchair.stops[0].arrive


def test_a_deadline_that_cant_be_met_is_flagged_with_a_suggested_fix():
    # 1,200 m at 60 m a minute = 20 min, then 45 min at the café, then 1,200 m more: the station at 11:25.
    legs = [leg(piece(1200)), leg(piece(1200))]
    venues = [venue("cafe"), venue("station", type="station")]
    day = time_day(legs, venues, "wheelchair", MONDAY_10, arrive_by={"station": "11:00"})
    [problem] = [p for p in day.problems if p.kind == "deadline"]  # (the café's hours aren't known either)
    assert problem.kind == "deadline" and problem.venue_id == "station"
    assert "11:25" in problem.message and "11:00" in problem.message
    assert "09:35" in problem.fix  # start 25 minutes earlier
    assert "Fake cafe" in problem.fix  # or spend less time at the café


def test_a_venue_that_is_closed_on_arrival_is_flagged():
    opens_at_11 = venue(hours={"mon": ("11:00", "17:00")})
    day = time_day([leg(piece(600))], [opens_at_11], "wheelchair", MONDAY_10)  # arrives 10:10
    [problem] = day.problems
    assert problem.kind == "closed" and "11:00" in problem.message


# ---- Walking times

def test_the_walk_takes_length_over_the_profile_speed():
    day = time_day([leg(piece(600))], [venue()], "wheelchair", MONDAY_10)
    assert day.stops[0].walk_minutes == round(600 / WALK_M_PER_MIN["wheelchair"])
    assert clock(day.stops[0].arrive) == "10:10"


def test_uphill_and_steps_are_slower_than_flat():
    flat = time_day([leg(piece(600))], [venue()], "blind_low_vision", MONDAY_10)
    uphill = time_day([leg(piece(600, slope_percent=8))], [venue()], "blind_low_vision", MONDAY_10)
    downhill = time_day([leg(piece(600, slope_percent=-8))], [venue()], "blind_low_vision", MONDAY_10)
    steps = time_day([leg(piece(600, steps=True))], [venue()], "blind_low_vision", MONDAY_10)
    assert uphill.stops[0].arrive > flat.stops[0].arrive == downhill.stops[0].arrive
    assert steps.stops[0].arrive > flat.stops[0].arrive


def test_walking_aid_users_get_rests_on_a_long_walk():
    day = time_day([leg(piece(1200))], [venue()], "walking_limited_energy", MONDAY_10)
    assert day.stops[0].rest_minutes > 0
    assert day.stops[0].rest_minutes % REST_MINUTES == 0
    assert time_day([leg(piece(1200))], [venue()], "wheelchair", MONDAY_10).stops[0].rest_minutes == 0


# ---- Stays

def test_each_stop_has_a_default_stay_for_its_type_and_the_next_walk_starts_after_it():
    day = time_day([leg(piece(600)), leg(piece(600))], [venue("cafe"), venue("shop", type="shop")], "wheelchair",
                   MONDAY_10)
    cafe, shop = day.stops
    assert cafe.stay_minutes == STAY_MINUTES["cafe"]
    assert clock(cafe.leave) == "10:55"  # arrives 10:10, stays 45 min
    assert clock(shop.arrive) == "11:05"


def test_a_stay_the_user_asked_for_replaces_the_default():
    day = time_day([leg(piece(600))], [venue("cafe")], "wheelchair", MONDAY_10, stays={"cafe": 90})
    assert day.stops[0].stay_minutes == 90
    assert clock(day.stops[0].leave) == "11:40"


# ---- Deadlines

def test_a_deadline_that_is_met_is_not_flagged():
    day = time_day([leg(piece(600))], [venue("station", type="station")], "wheelchair", MONDAY_10,
                   arrive_by={"station": "16:00"})
    assert day.problems == []


def test_a_deadline_with_no_stay_to_shorten_only_suggests_starting_earlier():
    day = time_day([leg(piece(1200))], [venue("station", type="station")], "wheelchair", MONDAY_10,
                   arrive_by={"station": "10:05"})
    [problem] = day.problems
    assert "09:45" in problem.fix and "less time" not in problem.fix


# ---- Opening hours

def test_a_venue_closed_all_day_is_flagged():
    closed_mondays = venue(hours={"tue": ("09:00", "17:00")})
    [problem] = time_day([leg(piece(600))], [closed_mondays], "wheelchair", MONDAY_10).problems
    assert problem.kind == "closed" and "Monday" in problem.message


def test_a_venue_that_closes_during_the_stay_is_flagged():
    closes_at_10_30 = venue(hours={"mon": ("09:00", "10:30")})
    [problem] = time_day([leg(piece(600))], [closes_at_10_30], "wheelchair", MONDAY_10).problems
    assert problem.kind == "closed" and "10:30" in problem.message


def test_a_venue_that_is_open_the_whole_stay_is_not_flagged():
    open_all_day = venue(hours={"mon": ("09:00", "17:00")})
    assert time_day([leg(piece(600))], [open_all_day], "wheelchair", MONDAY_10).problems == []


def test_opening_hours_we_dont_know_are_said_plainly_but_not_for_the_station():
    day = time_day([leg(piece(600)), leg(piece(600))], [venue("cafe"), venue("station", type="station")],
                   "wheelchair", MONDAY_10)
    [problem] = day.problems
    assert problem.kind == "hours_unknown" and problem.venue_id == "cafe"


def test_times_add_up_to_the_minute_and_long_waits_read_in_hours():
    # 1,170 m at 60 m a minute = 19.5 min: shown as a 20 min walk, arriving 10:20 (not 10:19).
    day = time_day([leg(piece(1170))], [venue("station", type="station")], "wheelchair", MONDAY_10,
                   arrive_by={"station": "09:00"})
    assert clock(day.stops[0].arrive) == "10:20" and day.stops[0].walk_minutes == 20
    assert "1 h 20 min after 09:00" in day.problems[0].message
