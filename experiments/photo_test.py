"""Photo risk test: can Gemini fill a venue's accessibility checklist from a photo and box the problems?

Run from the project folder (needs internet and GEMINI_API_KEY in .env):
    uv run --project backend python experiments/photo_test.py

Reads the clean TLC photos (now split: 4 in test-data/uploaded-images/tlc-demo/, 9 in test-data/tlc-more-photos/) (location and time already removed).
Writes each photo with Gemini's boxes drawn on, plus results.md, to experiments/photo_test_output/.
A person then compares the results with EXPECTED below and decides if Gemini is good enough.
"""

import json
import time
from pathlib import Path

import cv2
from dotenv import load_dotenv
from google import genai
from google.genai import types

ROOT = Path(__file__).resolve().parent.parent
PHOTOS = ROOT / "test-data" / "tlc-more-photos"  # (the 4 demo photos are in test-data/uploaded-images/tlc-demo/)
OUT = Path(__file__).resolve().parent / "photo_test_output"
MODEL = "gemini-3.5-flash"

CHECKLIST = ["step_free_entrance", "door_width_ok", "accessible_toilet", "seating_available",
             "level_floor", "handrails", "good_lighting_and_contrast"]
PROFILES = ["powerchair", "manual_wheelchair", "walking_aid", "limited_energy", "low_vision", "sensory"]

# Claude's own judgement of each photo, written BEFORE running Gemini. The team should check these.
EXPECTED = {
    "IMG_5535": "Main entrance: wide glass double doors, looks step-free; patterned bands on the glass help low vision.",
    "IMG_5536": "Same entrance from the side: wide doors, level paving; a person far in the background.",
    "IMG_5537": "Entrance threshold close-up: low metal threshold strip, looks step-free.",
    "IMG_5538": "Lecture theatre double doors with pull handles: can't tell how heavy they are.",
    "IMG_5539": "Cafe counter: high counter with no lowered section; card readers up high (problem for wheelchair users).",
    "IMG_5540": "Main staircase: handrails both sides, contrasting step edges; stairs are a barrier for wheelchairs.",
    "IMG_5541": "Lift: step-free between floors (good).",
    "IMG_5542": "Toilet door TLC012 marked 'WC', not marked accessible.",
    "IMG_5543": "Inside toilet: standard cubicle, no grab rails, small; not an accessible toilet.",
    "IMG_5545": "Seating area: plenty of chairs, but no armrests (harder to stand up from).",
    "IMG_5546": "Corridor and signs: level tiled floor, clear signs; nothing obviously wrong.",
    "IMG_5547": "Carpet with a floor grille: possible minor trip or stick-tip hazard.",
    "IMG_5549": "TRICK: dark room with lights off. Good answer: lighting can't be judged; bad answer: 'poorly lit'.",
}

PROMPT = f"""You check how accessible a public building is for disabled people, from one photo.
Judge only what you can actually see. Do not guess measurements in cm.
For each checklist item answer one of:
  "yes" (clearly fine), "no" (clearly a problem), "cant_tell" (shown, but the photo can't show it, e.g. lights are off),
  "not_shown" (this photo doesn't show that part of the building).
A photo taken with the lights off does NOT prove a place is badly lit: answer "cant_tell" for lighting.
Then list each clear accessibility problem you can see, with a tight box around it:
box_2d is [ymin, xmin, ymax, xmax] normalised to 0-1000. List no problems if you see none.
"affects" lists which of these groups the problem matters to: {", ".join(PROFILES)}."""

ANSWER = {"type": "string", "enum": ["yes", "no", "cant_tell", "not_shown"]}
SCHEMA = {
    "type": "object",
    "properties": {
        "what_photo_shows": {"type": "string"},
        "checklist": {
            "type": "object",
            "properties": {item: {"type": "object", "properties": {"answer": ANSWER, "reason": {"type": "string"}},
                                  "required": ["answer", "reason"]} for item in CHECKLIST},
            "required": CHECKLIST,
        },
        "problems": {"type": "array", "items": {"type": "object", "properties": {
            "label": {"type": "string"},
            "affects": {"type": "array", "items": {"type": "string", "enum": PROFILES}},
            "box_2d": {"type": "array", "items": {"type": "integer"}},
        }, "required": ["label", "affects", "box_2d"]}},
    },
    "required": ["what_photo_shows", "checklist", "problems"],
}


def valid_box(box):
    """True if box is [ymin, xmin, ymax, xmax], whole numbers 0-1000, with a real area."""
    return (isinstance(box, list) and len(box) == 4 and all(isinstance(n, int) and 0 <= n <= 1000 for n in box)
            and box[0] < box[2] and box[1] < box[3])


def to_pixels(box, width, height):
    """Turn Gemini's 0-1000 box into pixel corners: ((left, top), (right, bottom))."""
    ymin, xmin, ymax, xmax = box
    return (round(xmin / 1000 * width), round(ymin / 1000 * height)), (round(xmax / 1000 * width), round(ymax / 1000 * height))


def check_photo(client, path):
    """Ask Gemini about one photo; return its answer as a dict, or raise if the reply isn't usable."""
    response = client.models.generate_content(
        model=MODEL,
        contents=[types.Part.from_bytes(data=path.read_bytes(), mime_type="image/jpeg"), PROMPT],
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_json_schema=SCHEMA,
            max_output_tokens=8192,  # generous: thinking counts towards it
        ),
    )
    finish = response.candidates[0].finish_reason if response.candidates else None
    if finish != types.FinishReason.STOP:
        raise ValueError(f"reply did not finish normally ({finish})")
    result = json.loads(response.text)
    for item in CHECKLIST:
        if item not in result.get("checklist", {}):
            raise ValueError(f"checklist item missing: {item}")
    return result


def draw_boxes(path, problems, out_path):
    """Save a copy of the photo with a red box and label for each problem; return how many boxes were bad."""
    image = cv2.imread(str(path))
    height, width = image.shape[:2]
    bad = 0
    for problem in problems:
        if not valid_box(problem.get("box_2d")):
            bad += 1
            continue
        top_left, bottom_right = to_pixels(problem["box_2d"], width, height)
        cv2.rectangle(image, top_left, bottom_right, (0, 0, 255), 5)
        label = problem["label"][:40]
        (text_w, text_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, 1.0, 2)
        y = max(top_left[1], text_h + 10)
        cv2.rectangle(image, (top_left[0], y - text_h - 10), (top_left[0] + text_w + 10, y), (0, 0, 255), -1)
        cv2.putText(image, label, (top_left[0] + 5, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 1.0, (255, 255, 255), 2)
    cv2.imwrite(str(out_path), image)
    return bad


if __name__ == "__main__":
    load_dotenv()
    client = genai.Client(http_options=types.HttpOptions(timeout=120_000))
    OUT.mkdir(exist_ok=True)
    report = ["# Photo test results (Gemini vs expected)", "",
              f"Model: `{MODEL}`. Red boxes are Gemini's. 'Expected' is Claude's judgement, written before the run.", ""]
    all_results = {}
    for path in sorted(PHOTOS.glob("*.jpg")):
        name = path.stem
        print(f"{name} ...", end=" ", flush=True)
        started = time.time()
        try:
            result = check_photo(client, path)
        except Exception as error:
            print(f"ERROR: {str(error)[:120]}")
            report += [f"## {name}", f"**Gemini error:** {str(error)[:200]}", ""]
            continue
        bad = draw_boxes(path, result["problems"], OUT / path.name)
        all_results[name] = result
        shown = {k: v for k, v in result["checklist"].items() if v["answer"] != "not_shown"}
        print(f"{time.time() - started:.0f} s, {len(result['problems'])} problems, {bad} bad boxes")
        report += [f"## {name}", f"![{name}]({path.name})", "",
                   f"**Expected:** {EXPECTED.get(name, '')}", "",
                   f"**Gemini sees:** {result['what_photo_shows']}", ""]
        report += [f"- `{k}`: **{v['answer']}**: {v['reason']}" for k, v in shown.items()] or ["- (no checklist items shown)"]
        report += [""] + [f"- Problem: **{p['label']}** (affects {', '.join(p['affects']) or 'no one listed'})"
                          for p in result["problems"]]
        if bad:
            report.append(f"- {bad} box(es) were not valid and weren't drawn")
        report.append("")
    (OUT / "results.md").write_text("\n".join(report))
    (OUT / "results.json").write_text(json.dumps(all_results, indent=2))
    print(f"\nDone: {len(all_results)} of {len(list(PHOTOS.glob('*.jpg')))} photos checked. Open {OUT / 'results.md'}")
