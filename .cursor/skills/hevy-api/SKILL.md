---
name: hevy-api
description: Call the Hevy public API (routines, exercise templates, workouts), create or update routines from human text or Hevy workout share exports, and manage multi-user api-keys with per-profile data under profiles/<name>/. Use when the user mentions Hevy, routines, exercise templates, workouts, creating/updating a routine, Hevy share text, or API key setup.
---

# Hevy API

Project skill for https://api.hevyapp.com using `hevy-openapi.json`.

## Session bootstrap (always first)

Before any Hevy request, resolve **which user** and their **api-key**.

### Multi-user keys

Store named keys in project `.env` (never commit). Pattern:

```
# Active profile for this session (optional default)
HEVY_ACTIVE_USER=rivas

# Named keys: HEVY_API_KEY_<name> (name = lowercase letters/numbers/underscores)
HEVY_API_KEY_rivas=<uuid>
HEVY_API_KEY_pt=<uuid>

# Single-user shortcut (treated as user "default")
HEVY_API_KEY=<uuid>
```

Resolution order:

1. User names a profile in the message (`as pt`, `user: rivas`, `use HEVY_API_KEY_pt`).
2. Else `HEVY_ACTIVE_USER` if that named key exists.
3. Else sole available key (`HEVY_API_KEY` or exactly one `HEVY_API_KEY_*`).
4. Else list available profile names (not values) and ask which to use.
5. If none exist: ask for a profile **name** + key (from https://hevy.com/settings?developer). Append to `.env`:

   ```
   HEVY_API_KEY_<name>=<key>
   HEVY_ACTIVE_USER=<name>
   ```

When switching users mid-session, set `HEVY_ACTIVE_USER` in `.env` (or only for the current shell) and re-use that key for subsequent calls.

Never print full keys. Refer to profiles by name only.

### Profile data folders

All exported/cached API data for a user lives under:

```
profiles/<profile>/
  routines.json              # raw API dump
  routines-share/            # one readable file per routine
    <id>-<title>.txt         # Hevy share format
  workouts.json
  exercise-templates.json
```

- `<profile>` = active profile name (`zahra`, `rivas`, …). Use `default` only for the bare `HEVY_API_KEY` shortcut.
- Create `profiles/<profile>/` before writing any export.
- Never write `routines.json` (or other user dumps) at the project root.
- Shared project files stay at root: `hevy-openapi.json`, this skill, `.env`.

When listing routines/workouts/templates “to a file”, always write to the matching path above for the resolved profile.

**Whenever you write or refresh `routines.json`, also regenerate `routines-share/`** (one file per routine, Hevy share format — [hevy-share-format.md](hevy-share-format.md)):

```bash
python .cursor/skills/hevy-api/scripts/routines_to_share.py --profile "$PROFILE"
```

Filename: `<routineId>-<sanitized-title>.txt` (spaces → `-`, drop unsafe chars/emoji).  
Do not write a single combined `routines-share.txt`. Humans edit/read the per-id files; the agent uses `routines.json` for ids and exact API fields.

### Request defaults

- Header on every call: `api-key: <resolved key>`
- Base URL: `https://api.hevyapp.com`

```bash
set -a && [ -f .env ] && . ./.env && set +a
# zsh-safe named key
eval "API_KEY=\$HEVY_API_KEY_${HEVY_ACTIVE_USER}"
API_KEY="${API_KEY:-$HEVY_API_KEY}"
PROFILE="${HEVY_ACTIVE_USER:-default}"
DATA_DIR="profiles/${PROFILE}"
mkdir -p "$DATA_DIR"

curl -sS -H "api-key: $API_KEY" \
  "https://api.hevyapp.com/v1/routines?page=1&pageSize=10"
```

## Core endpoints

| Action | Method | Path | Notes |
|--------|--------|------|-------|
| List routines | GET | `/v1/routines` | `pageSize` max **10** |
| Get routine | GET | `/v1/routines/{routineId}` | Full exercises + sets |
| Create routine | POST | `/v1/routines` | Body: `{ "routine": { title, folder_id, notes, exercises } }` |
| Update routine | PUT | `/v1/routines/{routineId}` | Body: `{ "routine": { title, notes, exercises } }` |
| List exercise templates | GET | `/v1/exercise_templates` | `pageSize` max **100** |
| List workouts | GET | `/v1/workouts` | `pageSize` max **10** |

Details: [api-reference.md](api-reference.md). Spec: `hevy-openapi.json`.

## Exercise ID lookup

Routines require `exercise_template_id`, not display names.

1. Prefer `profiles/<profile>/exercise-templates.json`, else root `exercise-template.json`.
2. Else fetch templates (`pageSize=100`, all pages) and write to `profiles/<profile>/exercise-templates.json`.
3. Match titles case-insensitively: exact → starts-with → contains → fuzzy.
4. If ambiguous or no match, show candidates and ask. Never invent an id.

```bash
python .cursor/skills/hevy-api/scripts/lookup_exercise.py --profile zahra "Bench Press (Barbell)"
python .cursor/skills/hevy-api/scripts/lookup_exercise.py --profile zahra --json "chest fly"
```

## Input formats (human text, not JSON)

Accept either:

1. **Compact routine text** — [routine-format.md](routine-format.md)
2. **Hevy workout share export** — [hevy-share-format.md](hevy-share-format.md) (paste from Hevy)

Detect share export when you see a title, a date line like `Tuesday, Jul 14, 2026 at 8:33am`, and `Set N:` lines.

## Create routine workflow

```
Routine create:
- [ ] Resolve user + api-key
- [ ] Parse compact text or Hevy share export
- [ ] Resolve each exercise → exercise_template_id
- [ ] Build PostRoutinesRequestBody
- [ ] Show preview (title + exercise/set summary)
- [ ] POST only after user confirms (unless they said apply/create now)
```

1. Title from `ROUTINE …` or first line of a Hevy share.
2. Optional `folder_id` (default `null` → “My Routines”). Ask only if user mentions a folder.
3. Resolve exercise names; map sets (weights in **kg**).
4. Confirm → `POST /v1/routines`.

### POST body shape

```json
{
  "routine": {
    "title": "Push Day with PT",
    "folder_id": null,
    "notes": "optional",
    "exercises": [
      {
        "exercise_template_id": "D04AC939",
        "rest_seconds": 90,
        "notes": null,
        "superset_id": null,
        "sets": [
          { "type": "normal", "weight_kg": 60, "reps": 12 }
        ]
      }
    ]
  }
}
```

## Update routine workflow

```
Routine update:
- [ ] Resolve user + api-key
- [ ] Identify target routine (id or near-match title)
- [ ] GET existing routine
- [ ] Parse compact text or Hevy share export
- [ ] Resolve exercise → exercise_template_id
- [ ] Build PutRoutinesRequestBody
- [ ] Show preview / diff
- [ ] PUT after confirm (unless apply)
```

### Path A — near-match existing routine

1. List routines → pick closest / ask.
2. GET by id → base.
3. Apply user changes (from compact text or share export).
4. Confirm → PUT full replacement body.

### Path B — full text replacement

1. Parse text/share as the full new exercise list (unless user says merge/patch).
2. Resolve target via `TARGET id:` / `TARGET title:` / ask.
3. Confirm → PUT.

Creating vs updating: if user says **create** / **new routine**, always POST. If they give `TARGET` or say **update**, PUT. If unclear and a same-titled routine exists, ask create vs update.

## Set mapping notes

- Set `type`: `warmup` | `normal` | `failure` | `dropset` (default `normal`).
- Routine set schema has **no `rpe`**. When parsing Hevy share `@ X rpe`, drop RPE for the API body (optionally mention RPE in exercise `notes` only if the user asks to keep it).
- Duration-only sets (`40s`) → `duration_seconds`.
- Weights are kg.
- **Mixed reps / ranges (per exercise):** if any set uses `Y kg x a-b` (`rep_range` with `start != end`), convert sibling fixed reps `Y kg x N` to `rep_range: {start: N, end: N}` (clear `reps`). Hevy’s app often only shows range fields when mixed. Helper: `scripts/normalize_rep_ranges.py`. Pure fixed-rep exercises stay as `reps`.

## Read helpers

- **List routines / workouts**: paginate while `page < page_count`; show `id` + `title`.
- **Write exports** to `profiles/<profile>/routines.json` or `workouts.json` (include `"profile"` in the JSON).
- **After routines.json**: always run `routines_to_share.py` → `profiles/<profile>/routines-share/<id>-<title>.txt`.
- **Refresh templates**: write `profiles/<profile>/exercise-templates.json` when lookup fails or user asks.

## Rules

- Never invent exercise template ids.
- Never POST/PUT without a short preview unless user explicitly said to apply.
- On 401/403: wrong/missing key for the active user; remind Pro + developer settings.
- On ambiguous exercises: stop and ask.
- Keep secrets out of commits and chat echoes.
- Always state which **profile** is being used (`as zahra`), never the key.
- Always use `profiles/<profile>/` for per-user data files.
- Always keep `routines-share/<id>-<title>.txt` in sync with `routines.json` (regenerate the whole folder after refresh).
