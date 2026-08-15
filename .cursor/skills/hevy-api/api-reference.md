# Hevy API reference (project)

Base: `https://api.hevyapp.com`  
Auth header: `api-key: $API_KEY` (resolved named profile; see SKILL.md)  
Spec: `hevy-openapi.json`

```bash
set -a && [ -f .env ] && . ./.env && set +a
eval "API_KEY=\$HEVY_API_KEY_${HEVY_ACTIVE_USER}"
API_KEY="${API_KEY:-$HEVY_API_KEY}"
PROFILE="${HEVY_ACTIVE_USER:-default}"
DATA_DIR="profiles/${PROFILE}"
mkdir -p "$DATA_DIR"
```

Per-profile exports go under `profiles/<profile>/` (`routines.json`, `routines-share/<id>-<title>.txt`, `workouts.json`, `exercise-templates.json`). Never write those at the project root. After writing `routines.json`, always run:

```bash
python .cursor/skills/hevy-api/scripts/routines_to_share.py --profile "$PROFILE"
```

## List routines

```bash
curl -sS -H "api-key: $API_KEY" \
  "https://api.hevyapp.com/v1/routines?page=1&pageSize=10"
# when exporting: write to $DATA_DIR/routines.json
```

Response: `{ page, page_count, routines: Routine[] }`

## Get routine

```bash
curl -sS -H "api-key: $API_KEY" \
  "https://api.hevyapp.com/v1/routines/{routineId}"
```

Response: `{ routine: Routine }`

## Update routine

```bash
curl -sS -X PUT \
  -H "api-key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d @payload.json \
  "https://api.hevyapp.com/v1/routines/{routineId}"
```

`PutRoutinesRequestBody`:

```json
{
  "routine": {
    "title": "string",
    "notes": "string|null",
    "exercises": [
      {
        "exercise_template_id": "string",
        "superset_id": null,
        "rest_seconds": 90,
        "notes": "string|null",
        "sets": [
          {
            "type": "normal",
            "weight_kg": 100,
            "reps": 10,
            "distance_meters": null,
            "duration_seconds": null,
            "custom_metric": null,
            "rep_range": { "start": 8, "end": 12 }
          }
        ]
      }
    ]
  }
}
```

Set `type` enum: `warmup` | `normal` | `failure` | `dropset`.

## Create routine

```bash
curl -sS -X POST \
  -H "api-key: $API_KEY" \
  -H "Content-Type: application/json" \
  -d @payload.json \
  "https://api.hevyapp.com/v1/routines"
```

`PostRoutinesRequestBody`:

```json
{
  "routine": {
    "title": "string",
    "folder_id": null,
    "notes": "string",
    "exercises": [
      {
        "exercise_template_id": "string",
        "superset_id": null,
        "rest_seconds": 90,
        "notes": "string|null",
        "sets": [
          {
            "type": "normal",
            "weight_kg": 100,
            "reps": 10,
            "distance_meters": null,
            "duration_seconds": null,
            "custom_metric": null,
            "rep_range": { "start": 8, "end": 12 }
          }
        ]
      }
    ]
  }
}
```

`folder_id`: number or `null` (default “My Routines”). Same set `type` enum as update. Routine sets have **no `rpe`**.

## List exercise templates

```bash
curl -sS -H "api-key: $API_KEY" \
  "https://api.hevyapp.com/v1/exercise_templates?page=1&pageSize=100"
```

Response items include: `id`, `title`, `type`, `primary_muscle_group`, `equipment`, `is_custom`.

Common `type` values: `weight_reps`, `reps_only`, `duration`, `distance_duration`, …

## List workouts

```bash
curl -sS -H "api-key: $API_KEY" \
  "https://api.hevyapp.com/v1/workouts?page=1&pageSize=10"
```

## Pagination

- Routines / workouts: max `pageSize` **10**
- Exercise templates: max `pageSize` **100**
- Loop while `page < page_count`
