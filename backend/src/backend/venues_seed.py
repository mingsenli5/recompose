"""Feature 7 step 5: Gemini fills each venue's accessibility checklist from ALL its photos together,
and puts a box round each problem. The team then checks every result (step 8).

Run from backend/ (needs internet and GEMINI_API_KEY in .env; each venue is ONE Gemini call):
    uv run python -m backend.venues_seed tlc            one venue
    uv run python -m backend.venues_seed --all          every venue with photos and no checked checklist

Writes test-data/venues/<id>/checklist.json. A checklist the team has checked (checked_by is set)
is never overwritten. A venue with no photos is skipped: with no checklist it counts as unknown (⚪).

Lessons from the photo risk test (experiments/photo_test_output/results.md), built into the prompt:
- Judging one photo at a time, Gemini called the TLC's stairs a barrier although it has a lift,
  so it now sees every photo of a venue in one call and judges the venue as a whole.
- It was overconfident about Braille, so it must answer "cant_tell" for what a photo can't prove.
- It missed chairs without armrests, so that is its own checklist item.
"""

import json
import sys
from collections.abc import Callable
from pathlib import Path

from pydantic import ValidationError

from backend.schemas import CHECKLIST_ITEMS, Checklist, Problem, Profile, VenuePhoto
from backend.venues import VENUES_FILE, load_places

MODEL = "gemini-3.5-flash"  # passed the photo risk test
VENUES_DIR = VENUES_FILE.parent
PROFILES = Profile.__args__

# What each item means, for Gemini. The items themselves are defined once, in schemas.py.
ITEM_MEANINGS = {
    "step_free_entrance": "a way in with no steps (a ramp or a level threshold counts)",
    "wide_doorway": "doorways wide enough for a wheelchair",
    "easy_door": "doors that open automatically or are easy to open (a photo can't show how heavy a closed door is)",
    "ramp_or_lift": "a ramp or lift wherever the level changes inside (not_shown if the photos show only one level)",
    "level_floor": "floors without steps, slopes or trip hazards",
    "handrails": "handrails beside steps and ramps",
    "accessible_toilet": "a toilet with grab rails and room for a wheelchair (one ordinary toilet doesn't show there's none)",
    "seating": "somewhere to sit down",
    "seats_with_armrests": "at least some seats with armrests (harder to stand up from without them)",
    "lowered_counter": "a lowered section of counter, or payment a wheelchair user can reach",
    "good_lighting": "good lighting (a room with the lights switched off is cant_tell, not badly lit)",
    "good_contrast": "contrast that helps low vision: marked step edges, marked glass doors, doors that stand out from walls",
    "clear_signs": "large, clear, easy-to-read signs",
    "tactile_or_braille_signs": "raised letters or Braille on signs (cant_tell unless clearly visible close up)",
    "tactile_paving": "bumpy tactile paving outdoors: at crossings, outside steps and platform edges (not expected on indoor stairs)",
    "quiet": "a quiet place (photos can't hear: cant_tell unless there is a clear clue, e.g. a busy road at the door; name the clue)",
}
assert set(ITEM_MEANINGS) == set(CHECKLIST_ITEMS), "every checklist item needs a meaning, and no extras"

INSTRUCTIONS = f"""You check how accessible a public place in Durham is for disabled people, from photos.
The photos are numbered. Judge the PLACE AS A WHOLE from ALL its photos together:
for example, stairs in one photo and a lift in another means ramp_or_lift is "yes",
and the stairs are not a problem on their own.
Judge only what you can actually see. Never guess measurements.

For each checklist item answer exactly one of:
  "yes"        clearly fine in the photos
  "no"         clearly a problem in the photos
  "cant_tell"  the photos show it, but can't prove it (e.g. Braille, how heavy a door is, lighting with the lights off)
  "not_shown"  no photo shows that part of the place
"no" is about the WHOLE PLACE: answer it only when the photos show the place lacks the thing.
If they show just one example that falls short (e.g. one ordinary toilet), the place may still have
a good one elsewhere: answer "cant_tell" and say what you saw.
Give a short reason, and the numbers of the photos that show it.

Checklist items:
{chr(10).join(f"- {item}: {meaning}" for item, meaning in ITEM_MEANINGS.items())}

Then list each clear accessibility problem left after looking at all the photos (none is fine).
For each: the photo number, a short label (e.g. "Step at the entrance"), which groups it matters to
({", ".join(PROFILES)}), and a tight box round it: box_2d is [ymin, xmin, ymax, xmax], each 0-1000."""

ANSWER = {"type": "object", "properties": {
    "answer": {"type": "string", "enum": ["yes", "no", "cant_tell", "not_shown"]},
    "reason": {"type": "string"},
    "photos": {"type": "array", "items": {"type": "integer"}},
}, "required": ["answer", "reason", "photos"]}
REPLY_SCHEMA = {"type": "object", "properties": {
    "answers": {"type": "object", "properties": {item: ANSWER for item in CHECKLIST_ITEMS},
                "required": list(CHECKLIST_ITEMS)},
    "problems": {"type": "array", "items": {"type": "object", "properties": {
        "photo": {"type": "integer"},
        "label": {"type": "string"},
        "affects": {"type": "array", "items": {"type": "string", "enum": list(PROFILES)}},
        "box_2d": {"type": "array", "items": {"type": "integer"}},
    }, "required": ["photo", "label", "affects", "box_2d"]}},
}, "required": ["answers", "problems"]}

# Asks Gemini: (the photos as (file name, bytes), the instructions) → its reply as a dict.
# The real one is ask_gemini; tests pass a fake, so they need no key or internet.
Ask = Callable[[list[tuple[str, bytes]], str], dict]


def ask_gemini(photos: list[tuple[str, bytes]], instructions: str, timeout_s: float = 300) -> dict:
    """One Gemini call with every photo, labelled "Photo 1", "Photo 2", ... Prints the tokens used.
    timeout_s: give up after this long (the Places page uses a shorter wait than a batch run)."""
    from dotenv import load_dotenv
    from google import genai
    from google.genai import types

    load_dotenv()
    client = genai.Client(http_options=types.HttpOptions(timeout=round(timeout_s * 1000)))
    contents = []
    for number, (name, data) in enumerate(photos, 1):
        mime = "image/png" if name.lower().endswith(".png") else "image/jpeg"
        contents += [f"Photo {number}:", types.Part.from_bytes(data=data, mime_type=mime)]
    response = client.models.generate_content(
        model=MODEL, contents=contents + [instructions],
        config=types.GenerateContentConfig(response_mime_type="application/json", response_json_schema=REPLY_SCHEMA,
                                           max_output_tokens=32_768))  # generous: thinking counts towards it
    finish = response.candidates[0].finish_reason if response.candidates else None
    if finish != types.FinishReason.STOP:
        raise ValueError(f"Gemini's reply did not finish normally ({finish})")
    usage = response.usage_metadata
    print(f"  tokens: {usage.prompt_token_count} in, {usage.candidates_token_count} out, "
          f"{usage.thoughts_token_count or 0} thinking")
    return json.loads(response.text)


def checklist_from_reply(reply: dict, photos: list[VenuePhoto]) -> tuple[Checklist, list[str]]:
    """Check Gemini's reply and turn photo numbers into file names. A missing checklist item stops
    here (ValidationError). A problem on a photo that doesn't exist, or with a box that isn't a box,
    is dropped and reported: never guessed."""
    def file_of(number):
        return photos[number - 1].file if isinstance(number, int) and 1 <= number <= len(photos) else None

    dropped = []
    answers = {}
    for item, answer in reply["answers"].items():
        bad = [n for n in answer.get("photos", []) if file_of(n) is None]
        if bad:
            dropped.append(f"{item}: photo number(s) {bad} don't exist")
        answers[item] = answer | {"photos": [file_of(n) for n in answer.get("photos", []) if file_of(n)], "by": "ai"}

    problems = []
    for problem in reply["problems"]:
        try:  # the Problem model holds the one rule for what a good box is
            problems.append(Problem(photo=file_of(problem.get("photo")), label=problem["label"],
                                    affects=problem["affects"], box=problem.get("box_2d")))
        except ValidationError:
            dropped.append(f"problem {problem.get('label')!r}: photo {problem.get('photo')}, box {problem.get('box_2d')}")
    return Checklist(answers=answers, problems=problems, model=MODEL), dropped


def seed_venue(venue_id: str, ask: Ask = ask_gemini, venues_dir: Path = VENUES_DIR) -> str:
    """Fill one venue's checklist.json from its photos. Returns what happened, in a few words."""
    folder = venues_dir / venue_id
    checklist_file = folder / "checklist.json"
    if checklist_file.exists() and json.loads(checklist_file.read_text()).get("checked_by"):
        return "skipped: already checked by the team"
    photos_file = folder / "photos.json"
    photos = [VenuePhoto(**p) for p in json.loads(photos_file.read_text())] if photos_file.exists() else []
    if not photos:
        return "skipped: no photos (stays unknown)"
    reply = ask([(p.file, (folder / p.file).read_bytes()) for p in photos], INSTRUCTIONS)
    checklist, dropped = checklist_from_reply(reply, photos)
    checklist_file.write_text(json.dumps(checklist.model_dump(), indent=1, ensure_ascii=False) + "\n")
    note = f"{len(checklist.problems)} problems boxed"
    return note + (f"; dropped: {'; '.join(dropped)}" if dropped else "")


if __name__ == "__main__":
    venues = load_places().venues
    wanted = [v.id for v in venues] if sys.argv[1:] == ["--all"] else sys.argv[1:]
    unknown = set(wanted) - {v.id for v in venues}
    if not wanted or unknown:
        sys.exit(f"Give venue ids or --all. Unknown: {', '.join(sorted(unknown)) or '-'}")
    for venue_id in wanted:
        print(f"{venue_id} ...")
        try:
            print(f"  {seed_venue(venue_id)}")
        except Exception as error:  # e.g. Gemini "503 high demand": report it and carry on with the rest
            print(f"  ERROR: {str(error)[:200]} (run this venue again later)")
