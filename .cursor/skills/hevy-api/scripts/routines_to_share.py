#!/usr/bin/env python3
"""Convert profiles/<profile>/routines.json → per-routine Hevy share files."""

from __future__ import annotations

import argparse
import json
import re
import sys
from datetime import datetime
from pathlib import Path


def project_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "hevy-openapi.json").exists():
            return parent
    return here.parents[4]


ROOT = project_root()

TYPE_TAG = {
    "warmup": "[Warmup]",
    "failure": "[Failure]",
    "dropset": "[Dropset]",
}


def format_weight(kg: float | int) -> str:
    if isinstance(kg, float) and kg.is_integer():
        kg = int(kg)
    return str(kg)


def format_rep_token(s: dict) -> str | None:
    """Prefer exact reps; else rep_range as N or N-M (matches share / compact format)."""
    reps = s.get("reps")
    if reps is not None:
        return str(reps)

    rr = s.get("rep_range") or None
    if not isinstance(rr, dict):
        return None
    start, end = rr.get("start"), rr.get("end")
    if start is None and end is None:
        return None

    def _num(v: float | int) -> str:
        if isinstance(v, float) and v.is_integer():
            return str(int(v))
        return str(v)

    if start is not None and end is not None:
        if start == end:
            return _num(start)
        return f"{_num(start)}-{_num(end)}"
    if start is not None:
        return _num(start)
    return _num(end)


def format_set_line(index: int, s: dict) -> str:
    n = index + 1
    parts: list[str] = []
    weight = s.get("weight_kg")
    rep_token = format_rep_token(s)
    duration = s.get("duration_seconds")
    distance = s.get("distance_meters")
    custom = s.get("custom_metric")
    rpe = s.get("rpe")
    stype = (s.get("type") or "normal").lower()

    if weight is not None and distance is not None and rep_token is None:
        # Farmers Walk etc.: weight + meters (optionally + duration)
        bit = f"{format_weight(weight)} kg x {distance} m"
        if duration is not None:
            bit += f" / {int(duration)}s"
        parts.append(bit)
    elif weight is not None and rep_token is not None:
        parts.append(f"{format_weight(weight)} kg x {rep_token}")
    elif rep_token is not None and weight is None:
        parts.append(f"{rep_token} reps")
    elif weight is not None and rep_token is None:
        parts.append(f"{format_weight(weight)} kg")
    elif duration is not None and weight is None and rep_token is None:
        if distance is not None:
            parts.append(f"{distance} m / {int(duration)}s")
        else:
            parts.append(f"{int(duration)}s")
    elif distance is not None:
        parts.append(f"{distance} m")
    elif custom is not None:
        parts.append(f"metric {custom}")
    else:
        parts.append("—")

    if rpe is not None:
        rpe_s = str(int(rpe)) if isinstance(rpe, float) and rpe.is_integer() else str(rpe)
        parts.append(f"@ {rpe_s} rpe")

    tag = TYPE_TAG.get(stype)
    if tag:
        parts.append(tag)

    return f"Set {n}: {' '.join(parts)}"


def format_notes(notes: str | None) -> list[str]:
    if not notes or not str(notes).strip():
        return []
    text = str(notes).strip()
    return ['"' + text.replace('"', "'") + '"']


def format_exercise_meta(ex: dict) -> list[str]:
    """rest / superset lines (round-trip with routine-format.md)."""
    lines: list[str] = []
    rest = ex.get("rest_seconds")
    if rest is not None:
        lines.append(f"rest {int(rest)}s")
    ss = ex.get("superset_id")
    if ss is not None:
        lines.append(f"superset {int(ss)}")
    return lines


def format_updated(iso: str | None) -> str | None:
    if not iso:
        return None
    try:
        dt = datetime.fromisoformat(iso.replace("Z", "+00:00"))
        return dt.strftime("%A, %b %-d, %Y at %-I:%M%p").replace("AM", "am").replace("PM", "pm")
    except Exception:
        return iso


def sanitize_title(title: str) -> str:
    """Filesystem-safe title slug for `<id>-<title>.txt`."""
    t = (title or "untitled").strip()
    t = re.sub(r"\s+", "-", t)
    # Keep letters, numbers, dash, underscore; drop other punctuation/emoji noise
    t = re.sub(r"[^\w\-]+", "", t, flags=re.UNICODE)
    t = re.sub(r"-{2,}", "-", t).strip("-_")
    return t or "untitled"


def routine_filename(routine: dict) -> str:
    rid = routine.get("id") or "unknown"
    slug = sanitize_title(routine.get("title") or "untitled")
    return f"{rid}-{slug}.txt"


def routine_to_share(routine: dict) -> str:
    lines: list[str] = []
    lines.append(routine.get("title") or "(untitled)")
    notes = routine.get("notes")
    if notes and str(notes).strip():
        lines.append(str(notes).strip())
    date_line = format_updated(routine.get("updated_at"))
    if date_line:
        lines.append(date_line)
    lines.append("")

    for ex in routine.get("exercises") or []:
        lines.append(ex.get("title") or "(exercise)")
        lines.extend(format_exercise_meta(ex))
        lines.extend(format_notes(ex.get("notes")))
        for i, s in enumerate(ex.get("sets") or []):
            lines.append(format_set_line(i, s))
        lines.append("")

    while lines and lines[-1] == "":
        lines.pop()
    return "\n".join(lines) + "\n"


def write_share_files(data: dict, out_dir: Path) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Remove prior share files so deleted routines don't linger
    for old in out_dir.glob("*.txt"):
        old.unlink()

    written: list[Path] = []
    for routine in data.get("routines") or []:
        path = out_dir / routine_filename(routine)
        path.write_text(routine_to_share(routine), encoding="utf-8")
        written.append(path)
    return written


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", help="Profile name under profiles/<profile>/")
    parser.add_argument(
        "--input",
        type=Path,
        help="Path to routines.json (default: profiles/<profile>/routines.json)",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        help="Directory for per-routine files (default: profiles/<profile>/routines-share/)",
    )
    args = parser.parse_args()

    if args.input:
        src = args.input
        default_out = src.parent / "routines-share"
    elif args.profile:
        src = ROOT / "profiles" / args.profile / "routines.json"
        default_out = ROOT / "profiles" / args.profile / "routines-share"
    else:
        print("Provide --profile or --input", file=sys.stderr)
        return 1

    if not src.exists():
        print(f"Missing {src}", file=sys.stderr)
        return 1

    out_dir = args.output_dir or default_out
    data = json.loads(src.read_text(encoding="utf-8"))
    written = write_share_files(data, out_dir)

    # Remove legacy monolithic file if present
    legacy = src.with_name("routines-share.txt")
    if legacy.exists():
        legacy.unlink()
        print(f"Removed legacy {legacy}")

    print(f"Wrote {len(written)} files under {out_dir}")
    for path in written:
        print(f"- {path.name}")
    return 0




def _self_check() -> None:
    assert format_set_line(0, {"type": "normal", "weight_kg": 30, "distance_meters": 16}) == "Set 1: 30 kg x 16 m"
    assert format_set_line(0, {"type": "normal", "distance_meters": 200, "duration_seconds": 120}) == "Set 1: 200 m / 120s"
    assert format_set_line(0, {"type": "normal", "weight_kg": 60, "reps": 12}) == "Set 1: 60 kg x 12"
    assert format_exercise_meta({"rest_seconds": 90, "superset_id": 0}) == ["rest 90s", "superset 0"]
    assert format_exercise_meta({}) == []
    sample = routine_to_share({
        "title": "T",
        "exercises": [{
            "title": "Farmers Walk",
            "rest_seconds": 60,
            "superset_id": 1,
            "notes": "finisher",
            "sets": [{"type": "normal", "weight_kg": 30, "distance_meters": 16}],
        }],
    })
    assert "rest 60s" in sample and "superset 1" in sample and "30 kg x 16 m" in sample


if __name__ == "__main__":
    import sys as _sys
    if "--self-check" in _sys.argv:
        _self_check()
        print("self-check ok")
        raise SystemExit(0)
    raise SystemExit(main())
