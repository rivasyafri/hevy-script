"""Parse Hevy share export or compact routine text into a routine body."""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

DATE_RE = re.compile(
    r"^[A-Za-z]+,\s+[A-Za-z]+\s+\d{1,2},\s+\d{4}\s+at\s+",
    re.IGNORECASE,
)
REST_RE = re.compile(r"^rest\s+(\d+)\s*s?$", re.IGNORECASE)
SUPERSET_RE = re.compile(r"^superset\s+(\d+)$", re.IGNORECASE)
SET_RE = re.compile(r"^Set\s+\d+\s*:\s*(.+)$", re.IGNORECASE)
TYPE_TAG_RE = re.compile(r"\[(Warmup|Failure|Dropset)\]", re.IGNORECASE)
RPE_RE = re.compile(r"@\s*[\d.]+\s*rpe", re.IGNORECASE)

# Share set body patterns (after stripping type tag + rpe)
PAT_WEIGHT_DIST = re.compile(
    r"^([\d.]+)\s*kg\s*x\s*([\d.]+)\s*m(?:\s*/\s*(\d+)\s*s)?$",
    re.IGNORECASE,
)
PAT_WEIGHT_REPS = re.compile(
    r"^([\d.]+)\s*kg\s*x\s*(\d+)(?:\s*-\s*(\d+))?$",
    re.IGNORECASE,
)
PAT_REPS_ONLY = re.compile(r"^(\d+)(?:\s*-\s*(\d+))?\s*reps$", re.IGNORECASE)
PAT_DIST_DUR = re.compile(r"^([\d.]+)\s*m\s*/\s*(\d+)\s*s$", re.IGNORECASE)
PAT_DURATION = re.compile(r"^(\d+)\s*s$", re.IGNORECASE)
PAT_DISTANCE = re.compile(r"^([\d.]+)\s*m$", re.IGNORECASE)
PAT_WEIGHT_ONLY = re.compile(r"^([\d.]+)\s*kg$", re.IGNORECASE)

# Compact set lines
COMPACT_WEIGHT_REPS = re.compile(
    r"^(?:(warmup|failure|dropset)\s+)?"
    r"(?:([\d.]+)\s*kg?\s*x\s*)?(\d+)(?:\s*-\s*(\d+))?$",
    re.IGNORECASE,
)
COMPACT_DUR = re.compile(r"^(?:(warmup|failure|dropset)\s+)?(\d+)\s*s$", re.IGNORECASE)
COMPACT_REPS = re.compile(r"^(?:(warmup|failure|dropset)\s+)?x\s*(\d+)$", re.IGNORECASE)
COMPACT_WD = re.compile(
    r"^(?:(warmup|failure|dropset)\s+)?([\d.]+)\s*kg\s*x\s*([\d.]+)\s*m$",
    re.IGNORECASE,
)
COMPACT_MD = re.compile(
    r"^(?:(warmup|failure|dropset)\s+)?([\d.]+)\s*m\s*/\s*(\d+)\s*s$",
    re.IGNORECASE,
)
COMPACT_EXPAND = re.compile(
    r"^(\d+)\s*x\s+([\d.]+)\s*kg\s*x\s*(\d+)(?:\s*-\s*(\d+))?$",
    re.IGNORECASE,
)

ROUTINE_ID_RE = re.compile(
    r"^([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12})",
    re.IGNORECASE,
)

@dataclass
class ParsedExercise:
    title: str
    rest_seconds: int | None = None
    superset_id: int | None = None
    notes: str | None = None
    sets: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class ParsedRoutine:
    title: str
    notes: str | None = None
    folder_id: int | None = None
    exercises: list[ParsedExercise] = field(default_factory=list)


def routine_id_from_share_filename(path: Path) -> str:
    m = ROUTINE_ID_RE.match(path.name)
    if not m:
        raise ValueError(f"Filename does not start with a routine UUID: {path.name}")
    return m.group(1)


def _num(v: str) -> float | int:
    f = float(v)
    return int(f) if f.is_integer() else f


def _empty_set(stype: str = "normal") -> dict[str, Any]:
    return {
        "type": stype,
        "weight_kg": None,
        "reps": None,
        "distance_meters": None,
        "duration_seconds": None,
        "custom_metric": None,
        "rep_range": None,
    }


def _apply_reps(s: dict, start: str, end: str | None) -> None:
    a = int(start)
    if end is not None and int(end) != a:
        s["rep_range"] = {"start": a, "end": int(end)}
        s["reps"] = None
    else:
        s["reps"] = a


def parse_set_body(body: str) -> dict[str, Any]:
    text = body.strip()
    stype = "normal"
    tag = TYPE_TAG_RE.search(text)
    if tag:
        stype = tag.group(1).lower()
        text = (text[: tag.start()] + text[tag.end() :]).strip()
    text = RPE_RE.sub("", text).strip()
    text = re.sub(r"\s+", " ", text)

    s = _empty_set(stype)

    m = PAT_WEIGHT_DIST.match(text)
    if m:
        s["weight_kg"] = _num(m.group(1))
        s["distance_meters"] = _num(m.group(2))
        if m.group(3):
            s["duration_seconds"] = int(m.group(3))
        return s

    m = PAT_WEIGHT_REPS.match(text)
    if m:
        s["weight_kg"] = _num(m.group(1))
        _apply_reps(s, m.group(2), m.group(3))
        return s

    m = PAT_REPS_ONLY.match(text)
    if m:
        _apply_reps(s, m.group(1), m.group(2))
        return s

    m = PAT_DIST_DUR.match(text)
    if m:
        s["distance_meters"] = _num(m.group(1))
        s["duration_seconds"] = int(m.group(2))
        return s

    m = PAT_DURATION.match(text)
    if m:
        s["duration_seconds"] = int(m.group(1))
        return s

    m = PAT_DISTANCE.match(text)
    if m:
        s["distance_meters"] = _num(m.group(1))
        return s

    m = PAT_WEIGHT_ONLY.match(text)
    if m:
        s["weight_kg"] = _num(m.group(1))
        return s

    raise ValueError(f"Unrecognized set line: {body!r}")


def _parse_quoted_notes(lines: list[str], i: int) -> tuple[str, int]:
    line = lines[i]
    if not line.startswith('"'):
        raise ValueError("expected quoted notes")
    if line.endswith('"') and len(line) > 1:
        return line[1:-1], i + 1
    chunks = [line[1:]]
    i += 1
    while i < len(lines):
        if lines[i].endswith('"'):
            chunks.append(lines[i][:-1])
            return "\n".join(chunks), i + 1
        chunks.append(lines[i])
        i += 1
    raise ValueError("Unclosed exercise notes quote")


def parse_share_text(text: str) -> ParsedRoutine:
    lines = [ln.rstrip() for ln in text.splitlines()]
    # drop trailing empties for indexing ease; keep internal blanks
    while lines and not lines[-1].strip():
        lines.pop()
    if not lines:
        raise ValueError("Empty routine file")

    title = lines[0].strip()
    i = 1
    note_lines: list[str] = []
    while i < len(lines):
        ln = lines[i].strip()
        if not ln:
            i += 1
            break
        if DATE_RE.match(ln):
            i += 1
            # skip following blank
            if i < len(lines) and not lines[i].strip():
                i += 1
            break
        note_lines.append(ln)
        i += 1
    notes = "\n".join(note_lines).strip() or None

    exercises: list[ParsedExercise] = []
    current: ParsedExercise | None = None

    while i < len(lines):
        raw = lines[i]
        ln = raw.strip()
        if not ln:
            if current is not None:
                exercises.append(current)
                current = None
            i += 1
            continue

        if SET_RE.match(ln):
            if current is None:
                raise ValueError(f"Set without exercise: {ln}")
            body = SET_RE.match(ln).group(1)  # type: ignore[union-attr]
            current.sets.append(parse_set_body(body))
            i += 1
            continue

        m = REST_RE.match(ln)
        if m and current is not None:
            current.rest_seconds = int(m.group(1))
            i += 1
            continue

        m = SUPERSET_RE.match(ln)
        if m and current is not None:
            current.superset_id = int(m.group(1))
            i += 1
            continue

        if ln.startswith('"') and current is not None:
            note, i = _parse_quoted_notes(lines, i)
            current.notes = note
            continue

        # New exercise title
        if current is not None:
            exercises.append(current)
        current = ParsedExercise(title=ln)
        i += 1

    if current is not None:
        exercises.append(current)

    if not exercises:
        raise ValueError("No exercises found in share file")

    return ParsedRoutine(title=title, notes=notes, exercises=exercises)


def _parse_compact_set(ln: str) -> list[dict[str, Any]]:
    m = COMPACT_EXPAND.match(ln)
    if m:
        count = int(m.group(1))
        s = _empty_set("normal")
        s["weight_kg"] = _num(m.group(2))
        _apply_reps(s, m.group(3), m.group(4))
        return [dict(s) for _ in range(count)]

    m = COMPACT_WD.match(ln)
    if m:
        s = _empty_set((m.group(1) or "normal").lower())
        s["weight_kg"] = _num(m.group(2))
        s["distance_meters"] = _num(m.group(3))
        return [s]

    m = COMPACT_MD.match(ln)
    if m:
        s = _empty_set((m.group(1) or "normal").lower())
        s["distance_meters"] = _num(m.group(2))
        s["duration_seconds"] = int(m.group(3))
        return [s]

    m = COMPACT_DUR.match(ln)
    if m:
        s = _empty_set((m.group(1) or "normal").lower())
        s["duration_seconds"] = int(m.group(2))
        return [s]

    m = COMPACT_REPS.match(ln)
    if m:
        s = _empty_set((m.group(1) or "normal").lower())
        s["reps"] = int(m.group(2))
        return [s]

    m = COMPACT_WEIGHT_REPS.match(ln)
    if m:
        s = _empty_set((m.group(1) or "normal").lower())
        if m.group(2):
            s["weight_kg"] = _num(m.group(2))
        _apply_reps(s, m.group(3), m.group(4))
        return [s]

    raise ValueError(f"Unrecognized compact set line: {ln!r}")


def parse_compact_text(text: str) -> ParsedRoutine:
    lines = [ln.rstrip() for ln in text.splitlines()]
    title = None
    notes = None
    folder_id = None
    i = 0
    # header
    while i < len(lines):
        ln = lines[i].strip()
        if not ln:
            i += 1
            continue
        upper = ln.split(None, 1)
        key = upper[0].upper()
        if key == "ROUTINE":
            title = ln[len("ROUTINE") :].strip()
            i += 1
            continue
        if key in ("CREATE", "UPDATE"):
            i += 1
            continue
        if key == "FOLDER":
            val = ln[len("FOLDER") :].strip()
            folder_id = None if val.lower() == "null" else int(val)
            i += 1
            continue
        if key == "NOTES":
            notes = ln[len("NOTES") :].strip() or None
            i += 1
            continue
        if key == "TARGET":
            i += 1
            continue
        break

    if not title:
        # first non-empty as title if no ROUTINE keyword
        for ln in lines:
            if ln.strip():
                title = ln.strip()
                break
    if not title:
        raise ValueError("Compact routine missing title")

    exercises: list[ParsedExercise] = []
    current: ParsedExercise | None = None

    while i < len(lines):
        raw = lines[i]
        ln = raw.strip()
        if not ln:
            if current is not None:
                exercises.append(current)
                current = None
            i += 1
            continue

        m = REST_RE.match(ln)
        if m and current is not None:
            current.rest_seconds = int(m.group(1))
            i += 1
            continue
        m = SUPERSET_RE.match(ln)
        if m and current is not None:
            current.superset_id = int(m.group(1))
            i += 1
            continue
        if (ln.lower().startswith("note ") or ln.lower().startswith("notes ")) and current:
            current.notes = ln.split(None, 1)[1]
            i += 1
            continue

        # set-like (indented or starts with digit / x / warmup)
        if current is not None and (
            raw.startswith((" ", "\t"))
            or re.match(r"^(warmup|failure|dropset|\d|x\s)", ln, re.I)
        ):
            try:
                current.sets.extend(_parse_compact_set(ln))
                i += 1
                continue
            except ValueError:
                pass

        if current is not None:
            exercises.append(current)
        current = ParsedExercise(title=ln)
        i += 1

    if current is not None:
        exercises.append(current)
    if not exercises:
        raise ValueError("No exercises found in compact file")
    return ParsedRoutine(title=title, notes=notes, folder_id=folder_id, exercises=exercises)


def parse_routine_text(text: str) -> ParsedRoutine:
    stripped = text.lstrip()
    if stripped.upper().startswith("ROUTINE ") or re.search(
        r"(?m)^(CREATE|UPDATE|TARGET|FOLDER|NOTES)\b", stripped
    ):
        return parse_compact_text(text)
    # Share format: has Set N: lines
    if re.search(r"(?m)^Set\s+\d+\s*:", text):
        return parse_share_text(text)
    return parse_share_text(text)


def parse_routine_file(path: Path) -> ParsedRoutine:
    return parse_routine_text(path.read_text(encoding="utf-8"))


def to_api_exercises(
    parsed: ParsedRoutine,
    resolve_id,
) -> list[dict[str, Any]]:
    """resolve_id(title) -> exercise_template_id"""
    from hevy_cli.exercises import normalize_routine_exercises

    exercises: list[dict[str, Any]] = []
    for ex in parsed.exercises:
        exercises.append(
            {
                "exercise_template_id": resolve_id(ex.title),
                "rest_seconds": ex.rest_seconds,
                "notes": ex.notes,
                "superset_id": ex.superset_id,
                "sets": ex.sets,
            }
        )
    return normalize_routine_exercises(exercises)


def preview_lines(parsed: ParsedRoutine, exercise_ids: dict[str, str] | None = None) -> list[str]:
    lines = [f'Title: {parsed.title}']
    if parsed.notes:
        note = parsed.notes if len(parsed.notes) < 80 else parsed.notes[:77] + "..."
        lines.append(f"Notes: {note}")
    for ex in parsed.exercises:
        eid = ""
        if exercise_ids and ex.title in exercise_ids:
            eid = f" [{exercise_ids[ex.title]}]"
        meta = []
        if ex.rest_seconds is not None:
            meta.append(f"rest {ex.rest_seconds}s")
        if ex.superset_id is not None:
            meta.append(f"ss {ex.superset_id}")
        meta_s = f" ({', '.join(meta)})" if meta else ""
        lines.append(f"- {ex.title}{eid}{meta_s}: {len(ex.sets)} set(s)")
    return lines
