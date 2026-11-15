"""Easier options: for each stop that makes the day hard for this profile, a place of the same kind that makes
the whole day easier, or an honest "no easier one", with why and the closest thing we can offer.

    easier_options(network, places, profile, built) -> [StopOption]   (one per stop, in the order of the day)

Worked out by code, never by Gemini: each candidate is routed and scored with the same router and scoring as
every plan (plans.build_plan), and kept only if it makes that stop's own part of the day easier (the leg there
and the place: their lowest score goes up), the leg on from it is no harder, and the whole day scores no lower
and isn't less sure. (The leg on isn't counted as the stop's own: it's hard or easy mostly because of the next stop.)
"Its own part", not only the whole day's score, because the day's score is its weakest part: when another stop
is the weakest, a swap here can't raise it, but can still make this part much easier. A place we have no photo
of can't win just because we know less (the "not less sure" check).

Rules: only places of the same kind; nearby first (SWAP_WITHIN_M of the original), then further away
(FURTHER_WITHIN_M); the station is never swapped (that's where the train is); a stop that's already easy is
left alone. Every number here is a team starting value, not measured: change them here.
"""

from dataclasses import dataclass, field

import networkx as nx
from shapely.geometry import Point

from backend.plans import BuiltPlan, build_plan
from backend.router.profiles import SLOPE_LIMITS, limit_words
from backend.router.route import NoWayRound
from backend.schemas import Profile, ScorePart, Venue
from backend.venues import Places, metres_from

SWAP_WITHIN_M = 500  # "near here": still near what the person asked for (e.g. "near the cathedral")
FURTHER_WITHIN_M = 1500  # if nothing nearby is easier, an easier place up to this far away is offered
NEVER_SWAP = {"station"}
HARD_BANDS = {"some", "poor"}  # amber and red
STREETS_NAMED = 3

KIND_WORDS = {"cafe": ("café", "cafés"), "food": ("place to eat", "places to eat"),
              "attraction": ("attraction", "attractions"), "library": ("library", "libraries"),
              "shop": ("shop", "shops"), "station": ("station", "stations")}


@dataclass(frozen=True)
class SwapOption:
    venue: Venue  # the easier place
    metres: int  # how far it is from the original stop
    further: bool  # True: nothing nearby was easier, so this one is further away
    built: BuiltPlan  # the whole day with it instead
    gains: list[str]  # what's better, in plain words, e.g. "This part of your day: 18% → 64%"
    note: str | None = None  # e.g. why the whole day's score doesn't change


@dataclass(frozen=True)
class StopOption:
    venue: Venue
    kind: str  # "swap", "none" (no easier place), "fine" (already easy), "kept" (never swapped: the station)
    message: str
    why_hard: list[str] = field(default_factory=list)  # what makes this stop hard, from the score's reasons
    why: str | None = None  # with "none": why nothing is easier
    closest: str | None = None  # with "none": the closest thing we can offer
    swap: SwapOption | None = None


def easier_options(network: nx.MultiDiGraph, places: Places, profile: Profile, built: BuiltPlan,
                   blocked: set[str] | None = None) -> list[StopOption]:
    return [stop_option(network, places, profile, built, i, blocked) for i in range(len(built.venues))]


def stop_option(network, places, profile, built: BuiltPlan, i: int, blocked) -> StopOption:
    venue = built.venues[i]
    word, words = KIND_WORDS[venue.type]
    if venue.type in NEVER_SWAP:
        return StopOption(venue, "kept", "Not swapped: this is where you need to get to.")
    hard = [p for p in parts_of_stop(built, i) if p.band in HARD_BANDS]
    if not hard:
        return StopOption(venue, "fine", f"{venue.name} is already easy for you.")
    why_hard = [f"{p.name}: {p.reasons[0]}" for p in hard if p.reasons]

    in_plan = {v.id for v in built.venues}
    same_kind = [v for v in places.venues if v.type == venue.type and v.id not in in_plan]
    distance = dict(zip([v.id for v in same_kind], metres_from(Point(venue.lon, venue.lat), same_kind)))
    nearby = [v for v in same_kind if distance[v.id] <= SWAP_WITHIN_M]
    further = [v for v in same_kind if SWAP_WITHIN_M < distance[v.id] <= FURTHER_WITHIN_M]
    known_nearby = [v for v in nearby if v.checklist is not None]
    unknown_nearby = len(nearby) - len(known_nearby)

    tried: list[BuiltPlan] = []
    best = best_swap(network, places, profile, built, i, known_nearby, blocked, tried)
    is_further = False
    if best is None:
        best = best_swap(network, places, profile, built, i, [v for v in further if v.checklist], blocked, [])
        is_further = best is not None

    if best is not None:
        new_venue, new_built = best
        metres = round(distance[new_venue.id])
        gains = gains_of(built, new_built, profile, i)
        note = (None if new_built.score.percent != built.score.percent else
                f"The whole day stays at {built.score.percent}%: another part of it is harder.")
        message = (f"No easier {word} near here, but {new_venue.name} is easier for you, {metres:,} m further away."
                   if is_further else f"{new_venue.name} is easier for you, {metres:,} m from {venue.name}.")
        return StopOption(venue, "swap", message, why_hard,
                          swap=SwapOption(new_venue, metres, is_further, new_built, gains, note))

    # Nothing is easier: say so, why, and the closest thing we can offer.
    if known_nearby:
        streets = over_limit_streets([leg for plan in tried for leg in legs_of_stop(plan, i)])
        why = (f"None of the {len(known_nearby)} other {words} we know within {SWAP_WITHIN_M} m makes this part of "
               f"your day easier" if len(known_nearby) > 1 else
               f"The other {word} we know within {SWAP_WITHIN_M} m doesn't make this part of your day easier")
        if streets and profile in SLOPE_LIMITS:
            why += f": the ways to them go over {limit_words(profile)} too, on {', '.join(streets)}"
        why += "."
    else:
        why = f"We don't know another {word} within {SWAP_WITHIN_M} m that we've checked."
    if unknown_nearby:
        why += f" We have no photo of {unknown_nearby} other {words if unknown_nearby > 1 else word} near here, " \
               f"so we can't say."
    closest = f"{venue.name} is still the easiest {word} near here for you."
    own_streets = over_limit_streets(legs_of_stop(built, i))
    if own_streets and profile in SLOPE_LIMITS:
        closest += f" You may need help or a powered chair on {', '.join(own_streets)}."
    return StopOption(venue, "none", f"No easier {word} near here.", why_hard, why=why, closest=closest)


def best_swap(network, places, profile, built: BuiltPlan, i: int, candidates: list[Venue], blocked,
              tried: list[BuiltPlan]) -> tuple[Venue, BuiltPlan] | None:
    """The candidate that makes stop i's part of the day easiest, if any is easier (see easier())."""
    best = None
    for candidate in candidates:
        venues = built.venues[:i] + [candidate] + built.venues[i + 1:]
        try:
            new = build_plan(network, places, profile, venues, built.start, blocked)
        except NoWayRound:
            continue
        tried.append(new)
        if easier(new, built, i) and (best is None or rank(new, i) > rank(best[1], i)):
            best = (candidate, new)
    return best


def part_score(plan: BuiltPlan, i: int) -> int | None:
    """Stop i's own part of the day: the lowest score of the leg there and the place."""
    known = [p.percent for p in parts_of_stop(plan, i) if p.percent is not None]
    return min(known) if known else None


def leg_on_score(plan: BuiltPlan, i: int) -> int | None:
    """The score of the leg on from stop i (None if it's the last stop)."""
    parts = plan.score.parts
    return parts[2 * i + 2].percent if 2 * i + 2 < len(parts) and parts[2 * i + 2].kind == "leg" else None


def easier(new: BuiltPlan, old: BuiltPlan, i: int) -> bool:
    """True if swapping stop i makes its part of the day easier, the leg on no harder, and the whole day no worse
    and not less sure."""
    new_part, old_part = part_score(new, i), part_score(old, i)
    new_on, old_on = leg_on_score(new, i), leg_on_score(old, i)
    new_day, old_day = new.score, old.score
    return (new_part is not None and old_part is not None and new_part > old_part
            and (new_on is None or old_on is None or new_on >= old_on)
            and new_day.percent is not None and old_day.percent is not None and new_day.percent >= old_day.percent
            and new_day.sure_percent >= old_day.sure_percent)


def rank(plan: BuiltPlan, i: int) -> tuple[int, int, int]:
    return part_score(plan, i) or 0, plan.score.percent or 0, plan.score.sure_percent


def parts_of_stop(built: BuiltPlan, i: int) -> list[ScorePart]:
    """The score's parts that are stop i's own: the leg to it, and the place itself.
    The parts run leg 1, place 1, leg 2, place 2, ..., then the whole day."""
    parts = built.score.parts
    return [parts[2 * i], parts[2 * i + 1]]


def legs_of_stop(built: BuiltPlan, i: int):
    return built.legs[i:i + 2]  # the leg to stop i, and the leg on from it


def over_limit_streets(legs) -> list[str]:
    names: list[str] = []
    for piece in (p for leg in legs for p in leg.pieces if p.cannot_use):
        if piece.name not in names:
            names.append(piece.name)
    return names[:STREETS_NAMED]


def over_limit_m(built: BuiltPlan) -> float:
    return sum(p.length_m for leg in built.legs for p in leg.pieces if p.cannot_use)


def gains_of(old: BuiltPlan, new: BuiltPlan, profile: Profile, i: int) -> list[str]:
    gains = [f"This part of your day: {part_score(old, i)}% → {part_score(new, i)}%"]
    if new.score.percent != old.score.percent:
        gains.append(f"Whole day: {old.score.percent}% → {new.score.percent}%")
    before, after = over_limit_m(old), over_limit_m(new)
    if profile in SLOPE_LIMITS and before > after:
        gains.append("No slopes over your limit" if after == 0 else
                     f"{before - after:,.0f} m less over {limit_words(profile)}")
    return gains
