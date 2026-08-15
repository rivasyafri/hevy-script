"""Interactive Hevy CLI entrypoint."""

from __future__ import annotations

import argparse
from pathlib import Path

from hevy_cli.commands.create import run_create
from hevy_cli.commands.refresh import run_refresh
from hevy_cli.commands.update import run_update
from hevy_cli.config import Profile, list_profiles, load_dotenv, resolve_profile


def pick_profile(default: Profile | None = None) -> Profile:
    profiles = list_profiles()
    if not profiles:
        raise SystemExit(
            "No API keys found. Add HEVY_API_KEY_<name>=… to .env "
            "(https://hevy.com/settings?developer)."
        )
    if len(profiles) == 1:
        print(f"Using profile: {profiles[0].name}")
        return profiles[0]

    print("Profiles:")
    for i, p in enumerate(profiles, 1):
        marker = " (default)" if default and p.name == default.name else ""
        print(f"  {i}. {p.name}{marker}")
    raw = input("Select profile number: ").strip()
    if not raw and default:
        return default
    if not raw.isdigit() or not 1 <= int(raw) <= len(profiles):
        raise SystemExit("Invalid profile selection.")
    return profiles[int(raw) - 1]


def menu_loop(profile: Profile, *, yes: bool) -> None:
    while True:
        print(
            f"\n[{profile.name}]  1) Refresh profile  "
            "2) Update from share file  3) Create from file  q) Quit"
        )
        choice = input("> ").strip().lower()
        if choice in ("q", "quit", "exit"):
            return
        if choice == "1":
            run_refresh(profile)
        elif choice == "2":
            run_update(profile, yes=yes)
        elif choice == "3":
            run_create(profile, yes=yes)
        else:
            print("Choose 1, 2, 3, or q.")


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="hevy", description="Interactive Hevy routines CLI")
    p.add_argument("--yes", "-y", action="store_true", help="Skip confirm on create/update")
    p.add_argument("--profile", help="Profile name (skip picker)")
    p.add_argument(
        "--self-check",
        action="store_true",
        help="Run parse/share self-checks and exit",
    )
    sub = p.add_subparsers(dest="command")

    sub.add_parser("refresh", help="Refresh routines.json + routines-share")

    up = sub.add_parser("update", help="Update from a share file")
    up.add_argument("file", nargs="?", type=Path, help="routines-share file path")

    cr = sub.add_parser("create", help="Create from a routine text file")
    cr.add_argument("file", nargs="?", type=Path, help="Path to .txt")

    return p


def main(argv: list[str] | None = None) -> int:
    load_dotenv()
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.self_check:
        from hevy_cli.self_check import run_self_check

        run_self_check()
        print("self-check ok")
        return 0

    try:
        default = resolve_profile(args.profile) if args.profile else None
        if default is None:
            try:
                default = resolve_profile(None)
            except SystemExit:
                default = None
        profile = default if args.profile else pick_profile(default)
    except SystemExit as e:
        print(e)
        return 1

    if args.command == "refresh":
        run_refresh(profile)
        return 0
    if args.command == "update":
        run_update(profile, yes=args.yes, path=args.file)
        return 0
    if args.command == "create":
        run_create(profile, yes=args.yes, path=args.file)
        return 0

    menu_loop(profile, yes=args.yes)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
