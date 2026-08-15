#!/usr/bin/env python3
"""Lookup Hevy exercise templates by title from a profile or root cache."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def project_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "hevy-openapi.json").exists() or (
            parent / "exercise-template.json"
        ).exists():
            return parent
    return here.parents[4]


ROOT = project_root()


def resolve_cache(profile: str | None, explicit: Path | None) -> Path:
    if explicit is not None:
        return explicit
    if profile:
        profile_path = ROOT / "profiles" / profile / "exercise-templates.json"
        if profile_path.exists():
            return profile_path
    root_cache = ROOT / "exercise-template.json"
    if root_cache.exists():
        return root_cache
    if profile:
        return ROOT / "profiles" / profile / "exercise-templates.json"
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


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("query", help="Exercise name to search")
    parser.add_argument(
        "--profile",
        help="Profile name → profiles/<profile>/exercise-templates.json",
    )
    parser.add_argument(
        "--file",
        type=Path,
        default=None,
        help="Explicit templates JSON path (overrides --profile)",
    )
    parser.add_argument("--limit", type=int, default=8, help="Max matches")
    parser.add_argument("--json", action="store_true", help="JSON output")
    args = parser.parse_args()

    cache = resolve_cache(args.profile, args.file)
    if not cache.exists():
        print(f"Missing templates file: {cache}", file=sys.stderr)
        return 1

    templates = load_templates(cache)
    ranked = []
    for item in templates:
        title = item.get("title") or ""
        s = score(args.query, title)
        if s:
            ranked.append((s, item))
    ranked.sort(key=lambda x: (-x[0], x[1].get("title") or ""))
    matches = [item for _, item in ranked[: args.limit]]

    if args.json:
        print(json.dumps(matches, indent=2))
        return 0

    if not matches:
        print("No matches")
        return 2

    for item in matches:
        tid = item.get("id", "?")
        title = item.get("title", "?")
        etype = item.get("type", "?")
        custom = " custom" if item.get("is_custom") else ""
        print(f"{tid}\t{title}\t{etype}{custom}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
