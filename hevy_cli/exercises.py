"""Exercise template lookup + mixed rep_range normalization."""

from __future__ import annotations

import json
from copy import deepcopy
from pathlib import Path
from typing import Any

from hevy_cli.config import ROOT, Profile


class ExerciseLookupError(RuntimeError):
    def __init__(self, query: str, candidates: list[dict]):
        self.query = query
        self.candidates = candidates
        if candidates:
            lines = ", ".join(
                f"{c.get('title')} ({c.get('id')})" for c in candidates[:5]
            )
            msg = f"Ambiguous/no exact match for {query!r}. Candidates: {lines}"
        else:
            msg = f"No exercise template match for {query!r}"
        super().__init__(msg)


def resolve_cache(profile: Profile | None, explicit: Path | None = None) -> Path:
    if explicit is not None:
        return explicit
    if profile:
        profile_path = profile.data_dir / "exercise-templates.json"
        if profile_path.exists():
            return profile_path
    root_cache = ROOT / "exercise-template.json"
    if root_cache.exists():
        return root_cache
    if profile:
        return profile.data_dir / "exercise-templates.json"
    return root_cache


def load_templates(path: Path) -> list[dict]:
    data = json.loads(path.read_text(encoding="utf-8"))
    if isinstance(data, list):
        return data
    return data.get("exercise_templates") or []


def score(query: str, title: str) -> int:
    q = query.strip().lower()
    t = title.strip().lower()
    if not q:
        return 0
    if q == t:
        return 100
    if t.startswith(q):
        return 90
    if q in t:
        return 80
    q_parts = set(q.split())
    t_parts = set(t.split())
    if q_parts and q_parts <= t_parts:
        return 70
    overlap = len(q_parts & t_parts)
    if overlap:
        return 40 + overlap * 5
    return 0


def ranked_matches(templates: list[dict], query: str, limit: int = 8) -> list[dict]:
    ranked = []
    for item in templates:
        s = score(query, item.get("title") or "")
        if s:
            ranked.append((s, item))
    ranked.sort(key=lambda x: (-x[0], x[1].get("title") or ""))
    return [item for _, item in ranked[:limit]]


def resolve_exercise_id(templates: list[dict], title: str) -> str:
    matches = ranked_matches(templates, title, limit=8)
    if not matches:
        raise ExerciseLookupError(title, [])
    best = matches[0]
    best_score = score(title, best.get("title") or "")
    if best_score == 100:
        return str(best["id"])
    # Accept unique strong startswith/contains
    if best_score >= 90 and (len(matches) == 1 or score(title, matches[1].get("title") or "") < best_score):
        return str(best["id"])
    raise ExerciseLookupError(title, matches)


def _is_true_range(s: dict) -> bool:
    rr = s.get("rep_range")
    if not isinstance(rr, dict):
        return False
    start, end = rr.get("start"), rr.get("end")
    return start is not None and end is not None and start != end


def normalize_exercise_sets(sets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = deepcopy(sets)
    if not any(_is_true_range(s) for s in out):
        return out
    for s in out:
        if s.get("reps") is not None and not isinstance(s.get("rep_range"), dict):
            n = int(s["reps"])
            s["rep_range"] = {"start": n, "end": n}
            s["reps"] = None
    return out


def normalize_routine_exercises(exercises: list[dict[str, Any]]) -> list[dict[str, Any]]:
    out = deepcopy(exercises)
    for ex in out:
        if "sets" in ex:
            ex["sets"] = normalize_exercise_sets(ex["sets"])
    return out
