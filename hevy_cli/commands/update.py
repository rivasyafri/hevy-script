from __future__ import annotations

from pathlib import Path

from hevy_cli.api import ApiError, HevyClient
from hevy_cli.config import Profile
from hevy_cli.exercises import (
    ExerciseLookupError,
    load_templates,
    resolve_cache,
    resolve_exercise_id,
)
from hevy_cli.parse import (
    parse_routine_file,
    preview_lines,
    routine_id_from_share_filename,
    to_api_exercises,
)
from hevy_cli.refresh import refresh_profile


def _confirm(prompt: str, *, yes: bool) -> bool:
    if yes:
        return True
    ans = input(f"{prompt} [y/N] ").strip().lower()
    return ans in ("y", "yes")


def _ensure_templates(profile: Profile, client: HevyClient) -> list[dict]:
    cache = resolve_cache(profile)
    if not cache.exists():
        print("Fetching exercise templates…")
        templates = client.list_exercise_templates()
        profile.data_dir.mkdir(parents=True, exist_ok=True)
        import json

        path = profile.data_dir / "exercise-templates.json"
        path.write_text(
            json.dumps({"profile": profile.name, "exercise_templates": templates}, indent=2),
            encoding="utf-8",
        )
        return templates
    return load_templates(cache)


def list_share_files(profile: Profile) -> list[Path]:
    share_dir = profile.data_dir / "routines-share"
    if not share_dir.exists():
        return []
    return sorted(share_dir.glob("*.txt"), key=lambda p: p.name.lower())


def run_update(profile: Profile, *, yes: bool = False, path: Path | None = None) -> None:
    client = HevyClient(profile.api_key)
    files = list_share_files(profile)
    if path is None:
        if not files:
            print("No routines-share files. Run #1 refresh first.")
            return
        print(f"routines-share for {profile.name}:")
        for i, f in enumerate(files, 1):
            print(f"  {i}. {f.name}")
        raw = input("Pick number (or path): ").strip()
        if raw.isdigit():
            idx = int(raw)
            if not 1 <= idx <= len(files):
                print("Invalid selection.")
                return
            path = files[idx - 1]
        else:
            path = Path(raw).expanduser()
    else:
        path = path.expanduser()

    if not path.exists():
        print(f"Missing file: {path}")
        return

    try:
        routine_id = routine_id_from_share_filename(path)
        parsed = parse_routine_file(path)
        templates = _ensure_templates(profile, client)
        id_map: dict[str, str] = {}

        def resolve(title: str) -> str:
            eid = resolve_exercise_id(templates, title)
            id_map[title] = eid
            return eid

        exercises = to_api_exercises(parsed, resolve)
    except (ValueError, ExerciseLookupError) as e:
        print(f"Parse/lookup error: {e}")
        return

    print(f"\nUpdate routine {routine_id} (profile {profile.name}):")
    for line in preview_lines(parsed, id_map):
        print(f"  {line}")
    if not _confirm("Apply PUT?", yes=yes):
        print("Cancelled.")
        return

    body = {
        "title": parsed.title,
        "notes": parsed.notes,
        "exercises": exercises,
    }
    try:
        client.update_routine(routine_id, body)
    except ApiError as e:
        print(e)
        return

    print("Updated. Refreshing local profile…")
    refresh_profile(profile, client)
    print("Done.")
