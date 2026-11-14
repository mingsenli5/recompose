"""Feature 7: a review page for the team to check a venue's checklist (Gemini's answers and boxes).

Run from backend/ (no internet or key needed):
    uv run python -m backend.venue_review tlc         one venue
    uv run python -m backend.venue_review --all       every venue with a checklist

Writes cache/review/<id>/review.md (not committed): each photo with Gemini's boxes drawn on a copy,
then every checklist answer with its reason. The photos in test-data/ are never changed.
To fix something, edit test-data/venues/<id>/checklist.json: change the answer or box, set its
"by" to "team", and when the whole venue is checked, put your name in "checked_by".
"""

import sys
from pathlib import Path

import cv2

from backend.schemas import Venue
from backend.venues import VENUES_FILE, load_places

REVIEW = Path(__file__).resolve().parents[3] / "cache" / "review"
RED = (0, 0, 255)  # OpenCV colours are blue, green, red
MARK = {"yes": "✅ yes", "no": "❌ no", "cant_tell": "❓ can't tell", "not_shown": "⚪ not shown"}


def to_pixels(box: tuple[int, int, int, int], width: int, height: int) -> tuple[tuple[int, int], tuple[int, int]]:
    """A box [top, left, bottom, right] in 0-1000 → pixel corners ((left, top), (right, bottom))."""
    top, left, bottom, right = box
    return ((round(left / 1000 * width), round(top / 1000 * height)),
            (round(right / 1000 * width), round(bottom / 1000 * height)))


def draw_boxes(photo: Path, boxes: list[tuple[int, tuple[int, int, int, int]]], out: Path) -> None:
    """Save a copy of the photo with a numbered red box for each problem."""
    image = cv2.imread(str(photo))
    height, width = image.shape[:2]
    thick = max(2, width // 300)
    for number, box in boxes:
        (left, top), (right, bottom) = to_pixels(box, width, height)
        cv2.rectangle(image, (left, top), (right, bottom), RED, thick)
        label = str(number)
        scale = width / 800
        (text_w, text_h), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)
        y = max(top, text_h + 10)
        cv2.rectangle(image, (left, y - text_h - 10), (left + text_w + 10, y), RED, -1)
        cv2.putText(image, label, (left + 5, y - 5), cv2.FONT_HERSHEY_SIMPLEX, scale, (255, 255, 255), thick)
    cv2.imwrite(str(out), image)


def write_review(venue: Venue, venues_dir: Path = VENUES_FILE.parent, review_dir: Path = REVIEW) -> Path:
    out = review_dir / venue.id
    out.mkdir(parents=True, exist_ok=True)
    checklist = venue.checklist
    numbered = list(enumerate(checklist.problems, 1))
    lines = [f"# {venue.name}: check Gemini's checklist", "",
             f"Filled by `{checklist.model}`. Checked by: **{checklist.checked_by or 'nobody yet'}**. "
             f"Fix mistakes in `test-data/venues/{venue.id}/checklist.json` (set \"by\": \"team\" on what you change).", "",
             "## Problems", ""]
    lines += [f"{n}. **{p.label}** (photo `{p.photo}`; matters to {', '.join(p.affects)}; by {p.by})" for n, p in numbered]
    lines += ["(none)"] if not numbered else []
    lines += ["", "## Checklist", "", "| Item | Answer | Reason | Photos | By |", "|---|---|---|---|---|"]
    for item, a in checklist.answers.items():
        lines.append(f"| `{item}` | {MARK[a.answer]} | {a.reason} | {', '.join(a.photos) or '-'} | {a.by} |")
    lines += ["", "## Photos", ""]
    for photo in venue.photos:
        boxes = [(n, p.box) for n, p in numbered if p.photo == photo.file]
        draw_boxes(venues_dir / venue.id / photo.file, boxes, out / photo.file)
        lines += [f"### {photo.file}" + (f" (problems {', '.join(str(n) for n, _ in boxes)})" if boxes else ""),
                  f"![{photo.file}]({photo.file})", "", f"{photo.author} · {photo.licence} · {photo.date}", ""]
    (out / "review.md").write_text("\n".join(lines))
    return out / "review.md"


if __name__ == "__main__":
    venues = [v for v in load_places().venues if v.checklist]
    wanted = venues if sys.argv[1:] == ["--all"] else [v for v in venues if v.id in sys.argv[1:]]
    if not wanted:
        sys.exit("Give the id of a venue that has a checklist, or --all")
    for venue in wanted:
        print(f"{venue.id}: {write_review(venue)}")
