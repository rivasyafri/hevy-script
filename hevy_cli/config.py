"""Load .env and resolve named Hevy profiles (never print keys)."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from pathlib import Path

_KEY_RE = re.compile(r"^HEVY_API_KEY_([A-Za-z0-9_]+)$")


def project_root() -> Path:
    here = Path(__file__).resolve()
    for parent in here.parents:
        if (parent / "hevy-openapi.json").exists() or (parent / "pyproject.toml").exists():
            return parent
    return here.parents[1]


ROOT = project_root()


def load_dotenv(path: Path | None = None) -> None:
    env_path = path or (ROOT / ".env")
    if not env_path.exists():
        return
    for raw in env_path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip("'").strip('"')
        if key and key not in os.environ:
            os.environ[key] = value


@dataclass(frozen=True)
class Profile:
    name: str
    api_key: str

    @property
    def data_dir(self) -> Path:
        return ROOT / "profiles" / self.name


def list_profiles() -> list[Profile]:
    load_dotenv()
    found: list[Profile] = []
    for key, value in os.environ.items():
        m = _KEY_RE.match(key)
        if m and value.strip():
            found.append(Profile(name=m.group(1), api_key=value.strip()))
    bare = os.environ.get("HEVY_API_KEY", "").strip()
    if bare and not any(p.name == "default" for p in found):
        found.append(Profile(name="default", api_key=bare))
    found.sort(key=lambda p: p.name)
    return found


def resolve_profile(name: str | None = None) -> Profile:
    profiles = list_profiles()
    if not profiles:
        raise SystemExit(
            "No API keys found. Add HEVY_API_KEY_<name>=… to .env "
            "(https://hevy.com/settings?developer)."
        )
    if name:
        for p in profiles:
            if p.name == name:
                return p
        raise SystemExit(f"Unknown profile {name!r}. Available: {', '.join(p.name for p in profiles)}")

    active = os.environ.get("HEVY_ACTIVE_USER", "").strip()
    if active:
        for p in profiles:
            if p.name == active:
                return p
    if len(profiles) == 1:
        return profiles[0]
    raise SystemExit(
        "Multiple profiles; set HEVY_ACTIVE_USER or pick one. "
        f"Available: {', '.join(p.name for p in profiles)}"
    )
