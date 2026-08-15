"""Fetch routines (+ templates if needed) and write profile folder."""

from __future__ import annotations

import json

from hevy_cli.api import HevyClient
from hevy_cli.config import Profile
from hevy_cli.share import write_share_files


def refresh_profile(profile: Profile, client: HevyClient | None = None, *, ensure_templates: bool = True) -> dict:
    client = client or HevyClient(profile.api_key)
    profile.data_dir.mkdir(parents=True, exist_ok=True)

    routines = client.list_routines()
    data = {"profile": profile.name, "routines": routines}
    routines_path = profile.data_dir / "routines.json"
    routines_path.write_text(json.dumps(data, indent=2), encoding="utf-8")

    share_dir = profile.data_dir / "routines-share"
    written = write_share_files(data, share_dir)

    templates_path = profile.data_dir / "exercise-templates.json"
    if ensure_templates and not templates_path.exists():
        templates = client.list_exercise_templates()
        templates_path.write_text(
            json.dumps(
                {"profile": profile.name, "exercise_templates": templates},
                indent=2,
            ),
            encoding="utf-8",
        )

    return {
        "routines_path": routines_path,
        "share_dir": share_dir,
        "share_count": len(written),
        "routine_count": len(routines),
    }
