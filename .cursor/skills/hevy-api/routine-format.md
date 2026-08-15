# Human routine text format

Use when creating or updating a routine. Easy for humans; agent converts to API JSON.

For Hevy’s native share/copy paste, see [hevy-share-format.md](hevy-share-format.md) instead.

## Template

```
ROUTINE Push A
CREATE
FOLDER null
NOTES Focus on form. Controlled tempo.

Bench Press
rest 90s
  80kg x 8
  80kg x 8
  82.5kg x 6

Incline Dumbbell Press
rest 90s
note pause at bottom
  30kg x 10-12
  30kg x 10-12
  27.5kg x 12

Diamond Push Up
  x 15
  x 12
  x 10

Plank
  60s
  60s
```

## Fields

| Line | Meaning |
|------|---------|
| `ROUTINE <title>` | Routine title (required) |
| `CREATE` | Force **POST** new routine |
| `UPDATE` | Force **PUT** (requires TARGET) |
| `TARGET id:<id>` | Exact routine to update |
| `TARGET title:<name>` | Near-match existing routine by title |
| `FOLDER <id>` / `FOLDER null` | Create only; folder id (null = default “My Routines”) |
| `NOTES <text>` | Routine-level notes |
| Blank line | Separates exercises |
| Exercise title alone | Starts an exercise block (resolve via templates) |
| `rest <N>s` / `rest <N>` | Rest seconds |
| `note <text>` / `notes <text>` | Exercise notes |
| `superset <n>` | Optional superset id |

If neither `CREATE` nor `UPDATE`/`TARGET`: follow the user’s wording; if still unclear, ask.

## Set lines

| Pattern | Meaning |
|---------|---------|
| `80kg x 8` | `weight_kg=80`, `reps=8`, type `normal` |
| `80 x 8` | Same (kg assumed) |
| `x 15` | reps_only |
| `30kg x 10-12` | weight + `rep_range` |
| `60s` | `duration_seconds=60` |
| `30kg x 16 m` | `weight_kg=30`, `distance_meters=16` |
| `200 m / 120s` | distance + duration |
| `warmup 40kg x 8` | type `warmup` |
| `failure 80kg x 6` | type `failure` |
| `dropset 60kg x 8` | type `dropset` |
| `3x 80kg x 8` | expand to **3 identical** normal sets |

## Shorthand block (optional)

```
ROUTINE Legs
CREATE

Squat | 4x | 100kg | 5 | rest 180s
RDL | 3x | 80kg | 8 | rest 120s | note soft knees
Hang Leg Raise | 3x | - | 12
```

Columns: `name | sets | weight | reps | optional rest/note`.

## Resolution rules

1. Keep exercise order as written.
2. Resolve each title → `exercise_template_id`.
3. Full exercise list in the text = full routine body (unless user says merge/patch).
4. Preview before POST/PUT:

```
Create routine "Push A" (user: rivas)
- Bench Press (D04AC939): 3 sets @ 80–82.5kg
- Diamond Push Up (6575F52D): 3 sets reps-only
```
