from __future__ import annotations

from hevy_cli.api import HevyClient
from hevy_cli.config import Profile
from hevy_cli.refresh import refresh_profile


def run_refresh(profile: Profile) -> None:
    print(f"Refreshing profile {profile.name!r}…")
    result = refresh_profile(profile, HevyClient(profile.api_key))
    print(
        f"Wrote {result['routine_count']} routines → {result['routines_path']}\n"
        f"Share files: {result['share_count']} under {result['share_dir']}"
    )
