#!/usr/bin/env python3
"""Normalize reps vs rep_range within an exercise for Hevy routine API.

If any set in an exercise uses a real range (start != end), Hevy often only
shows those sets. Fixed `reps: N` siblings get dropped in the app UI.
Rule: when any sibling has start != end, convert `reps: N` →
`rep_range: {start: N, end: N}` (and clear `reps`).
"""

from __future__ import annotations

from copy import deepcopy
from typing import Any


def _is_true_range(s: dict) -> bool:
    rr = s.get("rep_range")
    if not isinstance(rr, dict):
        return False
    start, end = rr.get("start"), rr.get("end")
    return start is not None and end is not None and start != end


def normalize_exercise_sets(sets: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return a new set list with mixed reps coerced to N-N ranges when needed."""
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


def _self_check() -> None:
    mixed = [
        {"type": "warmup", "weight_kg": 15, "reps": 15},
        {"type": "normal", "weight_kg": 60, "reps": 12},
        {"type": "normal", "weight_kg": 65, "rep_range": {"start": 8, "end": 12}},
    ]
    got = normalize_exercise_sets(mixed)
    assert got[0]["reps"] is None and got[0]["rep_range"] == {"start": 15, "end": 15}
    assert got[1]["rep_range"] == {"start": 12, "end": 12}
    assert got[2]["rep_range"] == {"start": 8, "end": 12}

    fixed_only = [{"type": "normal", "weight_kg": 60, "reps": 12}]
    assert normalize_exercise_sets(fixed_only)[0]["reps"] == 12
    assert "rep_range" not in normalize_exercise_sets(fixed_only)[0] or normalize_exercise_sets(fixed_only)[0].get("rep_range") is None


if __name__ == "__main__":
    _self_check()
    print("self-check ok")
