"""Feature 18: the Places page's changes to the venues, kept apart from the defaults.

    test-data/uploaded-images/  (only tlc-demo/ is in git)
        added.json        venues added on the page
        removed.json      ids of default venues deleted on the page
        <id>/             each added venue's uploaded photos, photos.json, checklist.json (or no_photo.txt);
                          also a copy of a starting place whose photos were changed (its original is untouched)
        tlc-demo/         the TLC's 4 demo photos and ready-made checklist (never changed or deleted here)

The defaults (test-data/venues/) are never changed, so "Reset to defaults" just empties this folder,
except tlc-demo/.
Photos are saved with add_own (feature 7), which keeps only the picture: location, time and camera
details are left behind. Gemini fills the checklist and boxes the problems with seed_venue (feature 7),
from all the venue's photos together; nobody has checked that yet, and the page says so.
"""

import hashlib
import json
import os
import re
import secrets
import shutil
from collections.abc import Callable
from functools import partial
from datetime import date
from pathlib import Path

from dotenv import load_dotenv

from backend.schemas import NewVenue, Venue
from backend.venue_photos import add_own
from backend.venues import ADDED_FILE, CHANGES_DIR, REMOVED_FILE, VENUES_FILE, get_changes_dir, get_places, read_list
from backend.venues_seed import ask_gemini, seed_venue

__all__ = ["get_changes_dir", "get_photo_checker"]

DEMO_NAME = "tlc-demo"
DEMO_TLC = CHANGES_DIR / DEMO_NAME  # the TLC's demo photos and ready-made checklist (the backup)
NO_PHOTO_YET = "We have no photo of it yet."
GEMINI_WAIT_S = 45  # on the Places page, give up on Gemini after this long (4 photos took about 20 s)
DEMO_MARK = "tlc_demo_photos.txt"  # in a venue's folder: its photos are all TLC demo photos (see check_photos)
BACKUP_NOTE = ("Gemini didn't answer in time, so this shows its result for these photos from earlier "
               "(checked by an AI review, not a person).")
BACKUP_FILES = ("photos.json", "checklist.json")

PhotoChecker = Callable[[list[tuple[str, bytes]], str], dict]  # (photos, instructions) -> Gemini's reply


def get_photo_checker() -> PhotoChecker | None:
    """Gemini, if there's a GEMINI_API_KEY (in .env); otherwise None (photos are kept, not checked)."""
    load_dotenv()
    return partial(ask_gemini, timeout_s=GEMINI_WAIT_S) if os.environ.get("GEMINI_API_KEY") else None


def fingerprint(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def demo_fingerprints() -> set[str]:
    """The TLC demo photos, by their contents (not their names, which a phone may change)."""
    files = [p["file"] for p in json.loads((DEMO_TLC / "photos.json").read_text())]
    return {fingerprint((DEMO_TLC / f).read_bytes()) for f in files}


def changed(changes_dir: Path) -> None:
    """After any change: the venues are read again on the next request."""
    get_places.cache_clear()


def write_list(changes_dir: Path, name: str, items: list) -> None:
    changes_dir.mkdir(parents=True, exist_ok=True)
    (changes_dir / name).write_text(json.dumps(items, indent=1, ensure_ascii=False) + "\n")


def is_added(changes_dir: Path, venue_id: str) -> bool:
    return any(v["id"] == venue_id for v in read_list(changes_dir, ADDED_FILE))


def add_venue(changes_dir: Path, new: NewVenue, taken: set[str]) -> str:
    """Save a new venue (no photos yet, so "not known") and return its id, made from its name."""
    base = re.sub(r"[^a-z0-9]+", "-", new.name.lower()).strip("-") or "place"
    venue_id, n = base, 2
    while venue_id in taken | {DEMO_NAME}:  # the demo folder can never be a venue's folder
        venue_id, n = f"{base}-{n}", n + 1
    venue = Venue(id=venue_id, name=new.name, type=new.type, lat=new.lat, lon=new.lon, osm="added on the Places page")
    write_list(changes_dir, ADDED_FILE, read_list(changes_dir, ADDED_FILE)
               + [venue.model_dump(exclude={"photos", "checklist", "no_photo_reason"})])
    folder = changes_dir / venue_id
    folder.mkdir(parents=True)
    (folder / "no_photo.txt").write_text(NO_PHOTO_YET + "\n")
    changed(changes_dir)
    return venue_id


def remove_venue(changes_dir: Path, venue_id: str) -> None:
    """An added venue goes with its folder; a default venue is listed as removed (until a reset)."""
    if is_added(changes_dir, venue_id):
        write_list(changes_dir, ADDED_FILE, [v for v in read_list(changes_dir, ADDED_FILE) if v["id"] != venue_id])
        shutil.rmtree(changes_dir / venue_id, ignore_errors=True)
    else:
        write_list(changes_dir, REMOVED_FILE, read_list(changes_dir, REMOVED_FILE) + [venue_id])
    changed(changes_dir)


def make_editable(changes_dir: Path, venue_id: str) -> None:
    """Before a place's photos change: an added place already has its own folder; a starting place is
    copied (photos, credits, checklist) on its first change, and only the copy is ever changed, so
    "Reset to defaults" brings back the original by deleting the copy."""
    folder = changes_dir / venue_id
    if folder.is_dir():
        return
    original = VENUES_FILE.parent / venue_id
    if original.is_dir():
        shutil.copytree(original, folder)
    else:
        folder.mkdir(parents=True)


def add_photos(changes_dir: Path, venue_id: str, photos: list[tuple[str, bytes]]) -> None:
    """Save photos (location, time and camera details left behind). Any old checklist goes, so the next
    check looks at all the photos together. Raises ValueError for a file that isn't a photo."""
    make_editable(changes_dir, venue_id)
    folder = changes_dir / venue_id
    if photos and all(fingerprint(data) in demo_fingerprints() for _, data in photos):
        (folder / DEMO_MARK).write_text("These photos are all TLC demo photos: if Gemini fails, its earlier result "
                                        "for them is shown instead, and the page says so.\n")
    else:
        (folder / DEMO_MARK).unlink(missing_ok=True)
    for name, data in photos:
        upload = folder / f"{secrets.token_hex(3)}-{Path(name).stem or 'photo'}.upload"
        upload.write_bytes(data)
        try:
            add_own(venue_id, upload, date.today().isoformat(), venues_dir=changes_dir)
        finally:
            upload.unlink(missing_ok=True)
    (folder / "no_photo.txt").unlink(missing_ok=True)
    (folder / "checklist.json").unlink(missing_ok=True)
    changed(changes_dir)


def delete_photo(changes_dir: Path, venue_id: str, file: str) -> int:
    """Delete one photo and its checklist (so the next check looks at the rest together); with no photos
    left, the place is "not known" again. Returns how many photos are left. Raises KeyError if it isn't there."""
    make_editable(changes_dir, venue_id)
    folder = changes_dir / venue_id
    photos = json.loads((folder / "photos.json").read_text()) if (folder / "photos.json").exists() else []
    if file not in [p["file"] for p in photos]:
        raise KeyError(file)
    left = [p for p in photos if p["file"] != file]
    (folder / "photos.json").write_text(json.dumps(left, indent=1, ensure_ascii=False) + "\n")
    (folder / file).unlink(missing_ok=True)
    (folder / "checklist.json").unlink(missing_ok=True)
    if not left:
        (folder / "photos.json").unlink()
        (folder / DEMO_MARK).unlink(missing_ok=True)
        (folder / "no_photo.txt").write_text(NO_PHOTO_YET + "\n")
    changed(changes_dir)
    return len(left)


def check_photos(changes_dir: Path, venue_id: str, checker: PhotoChecker | None) -> tuple[str, str]:
    """Ask Gemini to fill the checklist from all the photos: ("done", "failed" or "backup", what happened).
    If Gemini fails (no key, an error, or no answer within GEMINI_WAIT_S) and the photos are all TLC demo
    photos, the TLC's earlier result for them loads by itself ("backup"), and the message says so plainly."""
    folder = changes_dir / venue_id
    if checker is None:
        problem = "There's no Gemini key here, so the photos are saved but not checked."
    else:
        (folder / "checklist.json").unlink(missing_ok=True)
        try:
            note = seed_venue(venue_id, checker, venues_dir=changes_dir)
            return "done", f"Gemini filled the checklist: {note}."
        except Exception as error:  # e.g. "503 high demand", a timeout or a cut-off reply: the photos are kept
            problem = f"Gemini couldn't check the photos ({str(error)[:120]}). The photos are saved: try again."
        finally:
            changed(changes_dir)
    if (folder / DEMO_MARK).exists():
        use_backup(changes_dir, venue_id)
        return "backup", BACKUP_NOTE
    return "failed", problem


def use_backup(changes_dir: Path, venue_id: str) -> None:
    """The TLC's ready-made result (its demo photos and finished checklist), in place of this venue's photos."""
    folder = changes_dir / venue_id
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    photos = json.loads((DEMO_TLC / "photos.json").read_text())
    for name in [p["file"] for p in photos] + list(BACKUP_FILES):
        shutil.copy2(DEMO_TLC / name, folder / name)
    changed(changes_dir)


def reset(changes_dir: Path) -> None:
    """Back to the defaults: every added venue, photo and deletion is gone (the TLC's demo folder stays)."""
    for item in changes_dir.iterdir() if changes_dir.exists() else []:
        if item.name == DEMO_NAME:
            continue
        if item.is_dir():
            shutil.rmtree(item)
        else:
            item.unlink()
    changed(changes_dir)
