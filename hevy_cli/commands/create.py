from __future__ import annotations

from pathlib import Path

from hevy_cli.api import ApiError, HevyClient
from hevy_cli.commands.update import _confirm, _ensure_templates
from hevy_cli.config import Profile
from hevy_cli.exercises import ExerciseLookupError, resolve_exercise_id
from hevy_cli.parse import parse_routine_file, preview_lines, to_api_exercises
from hevy_cli.refresh import refresh_profile


def run_create(profile: Profile, *, yes: bool = False, path: Path | None = None) -> None:
    client = HevyClient(profile.api_key)
    if path is None:
        raw = input("Path to routine .txt: ").strip()
        if not raw:
            print("Cancelled.")
            return
        path = Path(raw).expanduser()
    else:
        path = path.expanduser()

    if not path.exists():
        print(f"Missing file: {path}")
        return

    try:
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

    print(f"\nCreate routine (profile {profile.name}):")
    for line in preview_lines(parsed, id_map):
        print(f"  {line}")
    if not _confirm("Apply POST?", yes=yes):
        print("Cancelled.")
        return

    body = {
        "title": parsed.title,
        "folder_id": parsed.folder_id,
        "notes": parsed.notes,
        "exercises": exercises,
    }
    try:
        client.create_routine(body)
    except ApiError as e:
        print(e)
        return

    print("Created. Refreshing local profile…")
    refresh_profile(profile, client)
    print("Done.")
