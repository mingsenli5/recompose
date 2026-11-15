"""Feature 22: the day's times, worked out in code (never by Gemini).

    time_day(legs, venues, profile, start) -> DayTimes

Start time + walk (each piece's length ÷ the profile's walking speed, slower uphill and on steps)
+ rests (walking aid / limited energy) + a stay at each venue (what the user asked for, or a default for
the venue type). Then checks the day: a deadline that can't be met ("station by 4", with a suggested fix),
and a venue that's closed when you'd be there. All times are estimates, and the page says so.

Everything is passed in, so tests use small fake routes and venues. These are starting values the team
chose (not measured or official): change them here.
"""

import math
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from backend.schemas import Profile, Route, TimeProblem, Venue

# Walking speed on the flat, in metres a minute (60 = 1 m a second).
WALK_M_PER_MIN = {"wheelchair": 60, "walking_limited_energy": 40, "blind_low_vision": 55, "sensory": 70}
UPHILL_SLOWER_PER_PERCENT = 0.05  # each 1% of uphill slope takes 5% longer (8% uphill = 1.4 times as long)
STEPS_SLOWER = 2  # a flight of steps takes twice as long as the same length on the flat

# Rests: a short stop after every so many metres walked, for these profiles.
REST_EVERY_M = {"walking_limited_energy": 400}
REST_MINUTES = 5

# How long people stay at each kind of venue, unless they say. The station is where the day ends.
STAY_MINUTES = {"cafe": 45, "food": 60, "attraction": 60, "library": 45, "shop": 20, "station": 0}

ZONE = ZoneInfo("Europe/London")
DAY_KEYS = ["mon", "tue", "wed", "thu", "fri", "sat", "sun"]
DAY_WORDS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]


@dataclass(frozen=True)
class StopTime:
    arrive: datetime
    leave: datetime
    walk_minutes: int  # the walk from the last place (rests not included)
    rest_minutes: int  # rests on that walk
    stay_minutes: int


@dataclass(frozen=True)
class DayTimes:
    start: datetime
    stops: list[StopTime]  # one for each venue, in order
    problems: list[TimeProblem]  # deadlines that can't be met, venues closed when you'd be there, hours not known
    end: StopTime | None = None  # the plain end point after the venues, if there is one (no stay there)
    arrive_by: dict[str, str] = field(default_factory=dict)  # the deadlines checked (venue id -> "HH:MM"), so a re-route can check them again

    @property
    def walks(self) -> list[StopTime]:
        """Every walk of the day: to each stop, then on to the plain end point if there is one (a trip straight to
        an end point, "Go", has only that one). Sum these for the time on the move, never just `stops`."""
        return self.stops + ([self.end] if self.end else [])


def clock(when: datetime) -> str:
    """'14:05'"""
    return when.strftime("%H:%M")


def duration(minutes: int) -> str:
    """'25 min', '1 h', '1 h 56 min'"""
    hours, rest = divmod(minutes, 60)
    if hours == 0:
        return f"{rest} min"
    return f"{hours} h" + (f" {rest} min" if rest else "")


def to_the_minute(when: datetime) -> datetime:
    """Rounded to the nearest minute, so the times shown add up (10:00 + a 39 min walk = 10:39)."""
    return (when + timedelta(seconds=30)).replace(second=0, microsecond=0)


def walk_minutes(leg: Route, profile: Profile) -> float:
    """How long a leg takes to walk (or wheel) for this profile, without rests."""
    minutes = 0.0
    for piece in leg.pieces:
        flat = piece.length_m / WALK_M_PER_MIN[profile]
        if piece.steepness == "steps":
            minutes += flat * STEPS_SLOWER
        else:
            minutes += flat * (1 + UPHILL_SLOWER_PER_PERCENT * max(0.0, piece.slope_percent))
    return minutes


def rest_minutes(leg: Route, profile: Profile) -> int:
    """Rests on a leg: one after every REST_EVERY_M metres walked (none needed on arrival)."""
    every = REST_EVERY_M.get(profile)
    if every is None or leg.summary.length_m <= 0:
        return 0
    return math.ceil(leg.summary.length_m / every - 1) * REST_MINUTES


def time_day(legs: list[Route], venues: list[Venue], profile: Profile, start: datetime,
             stays: dict[str, int] | None = None, arrive_by: dict[str, str] | None = None) -> DayTimes:
    """The day's times from start, leg by leg. stays: minutes at a venue (by id) the user asked for;
    arrive_by: "HH:MM" the user must reach a venue (by id) by, e.g. {"durham-station": "16:00"}."""
    stays, arrive_by = stays or {}, arrive_by or {}
    stops, now = [], start
    for leg, venue in zip(legs, venues):
        walk, rest = walk_minutes(leg, profile), rest_minutes(leg, profile)
        arrive = to_the_minute(now + timedelta(minutes=walk + rest))
        stay = stays.get(venue.id, STAY_MINUTES[venue.type])
        now = arrive + timedelta(minutes=stay)
        stops.append(StopTime(arrive=arrive, leave=now, walk_minutes=round(walk), rest_minutes=rest,
                              stay_minutes=stay))
    end = None
    if len(legs) > len(venues):  # the last leg goes on to a plain end point
        walk, rest = walk_minutes(legs[-1], profile), rest_minutes(legs[-1], profile)
        arrive = to_the_minute(now + timedelta(minutes=walk + rest))
        end = StopTime(arrive=arrive, leave=arrive, walk_minutes=round(walk), rest_minutes=rest, stay_minutes=0)
    problems = []
    for i, (venue, stop) in enumerate(zip(venues, stops)):
        if venue.id in arrive_by:
            problems += deadline_problem(venue, stop, arrive_by[venue.id], start, venues[:i], stops[:i])
        problems += hours_problem(venue, stop)
    return DayTimes(start=start, stops=stops, problems=problems, end=end, arrive_by=arrive_by)


def deadline_problem(venue: Venue, stop: StopTime, by: str, start: datetime, earlier: list[Venue],
                     earlier_stops: list[StopTime]) -> list[TimeProblem]:
    """A deadline that can't be met, with a fix: start earlier, or (if a stay before it is long enough)
    spend less time there."""
    hours, minutes = map(int, by.split(":"))
    deadline = stop.arrive.replace(hour=hours % 24, minute=minutes, second=0, microsecond=0)
    if stop.arrive <= deadline:
        return []
    late = math.ceil((stop.arrive - deadline).total_seconds() / 60)
    fix = f"Start by {clock(start - timedelta(minutes=late))}"
    longest = max(zip(earlier, earlier_stops), key=lambda vs: vs[1].stay_minutes, default=None)
    if longest and longest[1].stay_minutes >= late:
        fix += f", or spend {duration(late)} less at {longest[0].name}"
    return [TimeProblem(kind="deadline", venue_id=venue.id,
                        message=f"You'd reach {venue.name} at {clock(stop.arrive)}, {duration(late)} after {by}.",
                        fix=fix + ".")]


def hours_problem(venue: Venue, stop: StopTime) -> list[TimeProblem]:
    """A venue closed when you'd be there, or whose hours we don't know. The station isn't checked:
    it's open whenever trains run, and the day ends there."""
    if venue.type == "station":
        return []
    if venue.opening_hours is None:
        return [TimeProblem(kind="hours_unknown", venue_id=venue.id,
                            message=f"We don't know {venue.name}'s opening hours: worth checking before you go.")]
    weekday = stop.arrive.weekday()
    day = DAY_WORDS[weekday]
    hours = venue.opening_hours.get(DAY_KEYS[weekday])
    if hours is None:
        return [TimeProblem(kind="closed", venue_id=venue.id, message=f"{venue.name} is closed on {day}s.",
                            fix="Choose another place of the same kind, or another day.")]
    opens, closes = hours
    if clock(stop.arrive) < opens:
        return [TimeProblem(kind="closed", venue_id=venue.id,
                            message=f"{venue.name} opens at {opens} on {day}; you'd arrive at {clock(stop.arrive)}.",
                            fix="Start later, or visit it later in the day.")]
    if clock(stop.arrive) >= closes:
        return [TimeProblem(kind="closed", venue_id=venue.id,
                            message=f"{venue.name} closes at {closes} on {day}; you'd arrive at {clock(stop.arrive)}.",
                            fix="Start earlier, or visit it earlier in the day.")]
    if clock(stop.leave) > closes:
        return [TimeProblem(kind="closed", venue_id=venue.id,
                            message=f"{venue.name} closes at {closes} on {day}; you'd be there until {clock(stop.leave)}.",
                            fix="Spend less time there, or go earlier.")]
    return []


def start_time(asked: str | None, now: datetime | None = None) -> datetime:
    """When the day starts: today at the time the user asked for ("10:00"), or now (UK time), rounded up
    to the next 5 minutes."""
    now = (now or datetime.now(ZONE)).replace(tzinfo=None, second=0, microsecond=0)
    if asked is not None:
        hours, minutes = map(int, asked.split(":"))
        return now.replace(hour=hours % 24, minute=minutes)
    return now + timedelta(minutes=-now.minute % 5)
