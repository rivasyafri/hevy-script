"""One runnable check for parse + share + rep-range logic."""

from __future__ import annotations

from pathlib import Path

from hevy_cli.exercises import normalize_exercise_sets
from hevy_cli.parse import parse_set_body, parse_share_text, routine_id_from_share_filename
from hevy_cli.share import format_exercise_meta, format_set_line, routine_to_share


def run_self_check() -> None:
    assert format_set_line(0, {"type": "normal", "weight_kg": 30, "distance_meters": 16}) == (
        "Set 1: 30 kg x 16 m"
    )
    assert format_set_line(
        0, {"type": "normal", "distance_meters": 200, "duration_seconds": 120}
    ) == "Set 1: 200 m / 120s"
    assert format_set_line(0, {"type": "normal", "weight_kg": 60, "reps": 12}) == "Set 1: 60 kg x 12"
    assert format_exercise_meta({"rest_seconds": 90, "superset_id": 0}) == [
        "rest 90s",
        "superset 0",
    ]

    sample = routine_to_share(
        {
            "title": "T",
            "exercises": [
                {
                    "title": "Farmers Walk",
                    "rest_seconds": 60,
                    "superset_id": 1,
                    "notes": "finisher",
                    "sets": [{"type": "normal", "weight_kg": 30, "distance_meters": 16}],
                }
            ],
        }
    )
    assert "rest 60s" in sample and "superset 1" in sample and "30 kg x 16 m" in sample

    s = parse_set_body("60 kg x 8-12 @ 8 rpe")
    assert s["weight_kg"] == 60 and s["rep_range"] == {"start": 8, "end": 12}
    assert parse_set_body("40s")["duration_seconds"] == 40
    assert parse_set_body("10 reps")["reps"] == 10
    assert parse_set_body("1700 m / 600s [Warmup]")["type"] == "warmup"

    text = """Push Day
notes of the day
Tuesday, Jul 14, 2026 at 8:33am

Bench Press (Barbell)
rest 90s
Set 1: 55 kg x 12
Set 2: 60 kg x 8-12

Torso Rotation
superset 0
Set 1: 60 kg x 15
"""
    parsed = parse_share_text(text)
    assert parsed.title == "Push Day"
    assert parsed.notes == "notes of the day"
    assert len(parsed.exercises) == 2
    assert parsed.exercises[0].rest_seconds == 90
    assert parsed.exercises[0].sets[1]["rep_range"] == {"start": 8, "end": 12}
    assert parsed.exercises[1].superset_id == 0

    mixed = [
        {"type": "warmup", "weight_kg": 15, "reps": 15},
        {"type": "normal", "weight_kg": 65, "rep_range": {"start": 8, "end": 12}},
    ]
    got = normalize_exercise_sets(mixed)
    assert got[0]["reps"] is None and got[0]["rep_range"] == {"start": 15, "end": 15}

    rid = routine_id_from_share_filename(
        Path("64097727-6cab-4227-b021-9f8b36956acd-Leg-Day-B-QF.txt")
    )
    assert rid == "64097727-6cab-4227-b021-9f8b36956acd"
