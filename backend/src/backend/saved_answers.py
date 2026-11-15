"""Feature 11, demo mode: real Gemini answers for the demo requests, saved in a file, so the demo works with the
network off (no Gemini), or when Gemini is busy on stage.

    test-data/demo/saved_answers.json   (in git; written by `python -m backend.demo_record`)

Only Gemini's CHOICES are saved (which venues, in what order, what it said, and what the user said about time),
never routes, scores or times: replay builds the plan again now, with the same router and scoring as always
(plans.build_plan), which need no internet. A replayed answer always says it was saved, and when.
Requests match whatever the case, spaces and punctuation; an answer saved for the same profile comes first.
"""

import json
import re
from datetime import date
from pathlib import Path

import networkx as nx

from backend.gemini_planner import PlannerResult, not_better
from backend.plans import build_plan
from backend.router.route import NoWayRound
from backend.schemas import DontKnow, Profile
from backend.venues import VENUES_FILE, Places

SAVED_FILE = VENUES_FILE.parents[1] / "demo" / "saved_answers.json"


def get_saved_file() -> Path:
    """Where the saved answers are (tests swap in a file of their own)."""
    return SAVED_FILE


def match_key(text: str) -> str:
    """'Starting at 10: coffee, then…' and 'starting at 10 coffee then…' are the same request, and so are "I'd"
    and "id" (apostrophes are dropped; other punctuation counts as a space)."""
    no_apostrophes = re.sub(r"['’]", "", text.lower())
    return " ".join(re.sub(r"[^a-z0-9 ]+", " ", no_apostrophes).split())


def read_saved(path: Path) -> list[dict]:
    return json.loads(path.read_text()) if path.exists() else []


def find_saved(path: Path, text: str, profile: Profile) -> dict | None:
    """The saved answer for this request: one saved for the same profile first, else any profile's."""
    same = [a for a in read_saved(path) if match_key(a["text"]) == match_key(text)]
    return next((a for a in same if a["profile"] == profile), same[0] if same else None)


def saved_requests(path: Path) -> list[str]:
    return list(dict.fromkeys(a["text"] for a in read_saved(path)))


def save_answer(path: Path, result: PlannerResult, profile: Profile, text: str) -> None:
    """Save Gemini's choices from a real answer (replacing one saved for the same request and profile)."""
    entry = {
        "text": text, "profile": profile, "saved_on": date.today().isoformat(), "kind": result.kind,
        "message": result.message, "venue_ids": [v.id for v in result.plan.venues] if result.plan else [],
        "alternatives": [[v.id for v in p.venues] for p in result.alternatives],
        "dont_know": result.dont_know.model_dump() if result.dont_know else None,
        "offered": [v.id for v in result.offered], "notes": result.notes, "trace": result.trace,
        "start_time": result.start_time, "stays": result.stays, "arrive_by": result.arrive_by,
    }
    kept = [a for a in read_saved(path) if not (match_key(a["text"]) == match_key(text) and a["profile"] == profile)]
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(kept + [entry], indent=1, ensure_ascii=False) + "\n")


def replay(saved: dict, network: nx.MultiDiGraph, places: Places, profile: Profile,
           start: tuple[float, float]) -> PlannerResult | None:
    """The saved answer as a result, with the plan built again now for this profile and start (None if a saved
    venue is gone, e.g. deleted on the Places page, or there's no way there)."""
    by_id = {v.id: v for v in places.venues}
    if any(i not in by_id for i in saved["venue_ids"]):
        return None
    plan = None
    if saved["kind"] == "plan":
        try:
            plan = build_plan(network, places, profile, [by_id[i] for i in saved["venue_ids"]], start)
        except NoWayRound:
            return None
    alternatives = []
    for ids in saved["alternatives"]:
        if plan and ids and all(i in by_id for i in ids):
            try:
                alternative = build_plan(network, places, profile, [by_id[i] for i in ids], start)
            except NoWayRound:
                continue
            if not_better(alternative, plan) is None:  # still only if code scores it higher, as when it was saved
                alternatives.append(alternative)
    return PlannerResult(
        kind=saved["kind"], message=saved["message"], plan=plan,
        dont_know=DontKnow(**saved["dont_know"]) if saved["dont_know"] else None,
        offered=[by_id[i] for i in saved["offered"] if i in by_id], alternatives=alternatives,
        notes=list(saved["notes"]), trace=list(saved["trace"]), start_time=saved["start_time"],
        stays=dict(saved["stays"]), arrive_by=dict(saved["arrive_by"]))
