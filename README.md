# Hevy CLI

Interactive tool for multi-profile Hevy routines: refresh local files, update from `routines-share`, create from a text file.

## Setup

1. Copy `.env.example` → `.env` and add keys from [Hevy developer settings](https://hevy.com/settings?developer):

```
HEVY_ACTIVE_USER=zahra
HEVY_API_KEY_zahra=…
```

2. Install (stdlib only; use a venv):

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Usage

```bash
hevy                 # pick profile → menu
hevy --profile zahra
hevy --yes           # skip confirm on create/update
hevy refresh
hevy update path/to/routines-share/….txt
hevy create path/to/new-routine.txt
hevy --self-check
```

### Menu

1. **Refresh** — fetch routines → `profiles/<user>/routines.json` + regenerate `routines-share/`
2. **Update** — pick a share file → preview → PUT → auto-refresh
3. **Create** — path to a Hevy share (or compact) `.txt` → preview → POST → auto-refresh

Profile data never lives at the repo root; keys stay in `.env` (gitignored).
