"""Feature 8: every number the accessibility score uses lives here (like router/profiles.py for the router).

The hardness of the route itself (steps, slopes, cobbles, crossings) is NOT here: the score reuses
router/profiles.py, so each rule is written in one place only.

These are starting values the team chose (not measured or official): change them here.
"""

from backend.schemas import Profile

PROFILES: tuple[str, ...] = Profile.__args__

# ---- Venues: points taken off when a checklist item is answered "no", per profile.
# A profile not listed for an item doesn't care about it (0 points), e.g. a step doesn't
# lower the score for Blind / low vision. Only "no" takes points off: "cant_tell" and
# "not_shown" lower "how sure we are" instead, never the score.
NO_ANSWER_POINTS: dict[str, dict[str, int]] = {
    "step_free_entrance": {"wheelchair": 100, "walking_limited_energy": 40},
    "wide_doorway": {"wheelchair": 60, "walking_limited_energy": 10},
    "easy_door": {"wheelchair": 30, "walking_limited_energy": 20, "blind_low_vision": 10},
    "ramp_or_lift": {"wheelchair": 50, "walking_limited_energy": 30},
    "level_floor": {"wheelchair": 30, "walking_limited_energy": 30, "blind_low_vision": 15},
    "handrails": {"walking_limited_energy": 30, "blind_low_vision": 10},
    "accessible_toilet": {"wheelchair": 30, "walking_limited_energy": 20},
    "seating": {"walking_limited_energy": 30},
    "seats_with_armrests": {"walking_limited_energy": 15},
    "lowered_counter": {"wheelchair": 20},
    "good_lighting": {"blind_low_vision": 30, "sensory": 10},
    "good_contrast": {"blind_low_vision": 30},
    "clear_signs": {"blind_low_vision": 20, "sensory": 15},
    "tactile_or_braille_signs": {"blind_low_vision": 20},
    "tactile_paving": {"blind_low_vision": 20},
    "quiet": {"walking_limited_energy": 10, "sensory": 60},
}

# What a "no" means, in plain words, for the reasons.
NO_ANSWER_WORDS = {
    "step_free_entrance": "a step at the entrance",
    "wide_doorway": "a narrow doorway",
    "easy_door": "a heavy or awkward door",
    "ramp_or_lift": "no ramp or lift",
    "level_floor": "an uneven floor",
    "handrails": "no handrails",
    "accessible_toilet": "no accessible toilet",
    "seating": "no seating",
    "seats_with_armrests": "no seats with armrests",
    "lowered_counter": "no lowered counter",
    "good_lighting": "poor lighting",
    "good_contrast": "poor contrast",
    "clear_signs": "unclear signs",
    "tactile_or_braille_signs": "no tactile or Braille signs",
    "tactile_paving": "no tactile paving",
    "quiet": "noisy",
}

# ---- Legs of the route: score = 100 x length / (length + extra metres), where the extra metres for
# anything hard (steps, slopes, cobbles, crossings, busy roads) come from router/profiles.py.
# A leg with something this profile can't use (on the least-steep fallback, a slope over the limit) gets a
# sliding ceiling: CANNOT_USE_CEILING, minus 1 point for every OVER_METRES_PER_POINT metres over the limit,
# never below CANNOT_USE_FLOOR. Metres count more the further over the limit they are (12.5% against a
# limit of 8.3% counts 1.5 times), and half if we're not sure of the slope. Measured on all 462 wheelchair
# legs between our venues (436 go over somewhere; 6 to 808 counted metres, middle 136), this spreads them
# from about 48% down to 5% instead of all at 20%. The ceiling keeps them all "likely problems".
CANNOT_USE_CEILING = 49
CANNOT_USE_FLOOR = 5
OVER_METRES_PER_POINT = 8
UNSURE_OVER_WEIGHT = 0.5
LIKELY_SURE = 0.5  # how sure: ✅ metres count fully, 🟡 metres half, ⚪ metres not at all (grading.py)

# ---- Whole-day checks: things that build up over the day. Each check over its limit takes off
# 1 point for each 1% over, at most DAY_MAX_POINTS each. A profile not listed has no whole-day checks.
DAY_LIMITS: dict[str, dict[str, int]] = {
    "wheelchair": {"distance_m": 5000, "climb_m": 100, "toilet_gap_m": 1500},
    "walking_limited_energy": {"distance_m": 3000, "climb_m": 60, "bench_gap_m": 400, "toilet_gap_m": 1500},
}
DAY_MAX_POINTS = 40
TOILET_WITHIN_M = 200  # a toilet this close to the route counts as on the way
# (benches use WALKING_BENCH_WITHIN_M from router/profiles.py, the same distance the router uses)

# ---- Bands: the score in words. Fixed cut-offs, never ranking (ranking always makes some plans "poor").
# The front end shows the band; it never has cut-offs of its own.
BANDS = [(75, "good"), (50, "some"), (0, "poor")]  # (from this percent up, band), best first

# ---- How sure we are: how much each kind of check is trusted.
SURE_FACTOR = {
    "team": 1.0,  # checked by a person in the team
    "ai_review": 0.75,  # checked by a second AI (Claude Code), not a person
    "unchecked": 0.5,  # Gemini's answers, not checked by anyone
}
