# Hevy workout share export

Paste from Hevy’s standard workout share / copy output. Convert to create or update a **routine** (templates + planned sets), not a logged workout, unless the user asks to post a workout.

Also used **outbound**: when exporting routines from the API, write one share-format file per routine under `profiles/<profile>/routines-share/<id>-<title>.txt` (via `scripts/routines_to_share.py`).

## Example (canonical)

```
Push Day with PT 💪🔥🔥
notes of the day
Tuesday, Jul 14, 2026 at 8:33am

Chest Fly (Machine)
Set 1: 40 kg x 15 @ 6 rpe [Warmup]
Set 2: 50 kg x 15 @ 6 rpe [Warmup]

Bench Press (Barbell)
Set 1: 55 kg x 12 @ 7 rpe
Set 2: 60 kg x 12 @ 8 rpe
Set 3: 60 kg x 12 @ 9 rpe

Chest Dip (Weighted)
"not slow tempo but full ROM.
last set, stop temporarily on after rep 9 for 20s then push to 12"
Set 1: 6 kg x 12 @ 6 rpe
Set 2: 8.5 kg x 10 @ 8 rpe
Set 3: 8.5 kg x 12 @ 9.5 rpe

Dead Hang
Set 1: 40s
Set 2: 30s
```

## Structure

| Block | Rules |
|-------|--------|
| Line 1 | Workout/routine **title** |
| Lines after title until date | Routine **notes** (optional; may be empty) |
| Date line | Matches `..., Mon D, YYYY at …` → **ignore** for routines (history only) |
| Blank line | Separates header from exercises / exercises from each other |
| Exercise title | Exact Hevy name when possible (incl. equipment suffix) |
| `rest <N>s` | Exercise **rest_seconds** (export when set; same as [routine-format.md](routine-format.md)) |
| `superset <n>` | Exercise **superset_id** (same integer links exercises into one superset; `0` is valid) |
| Quoted `"..."` | Exercise **notes** (may span lines until closing `"`) |
| `Set N: …` | One set |

Exercise block order: title → optional `rest` / `superset` → optional notes → sets.

## Set line patterns

```
Set <n>: <weight> kg x <reps> @ <rpe> rpe [Warmup|Failure|Dropset]
Set <n>: <weight> kg x <reps> @ <rpe> rpe
Set <n>: <weight> kg x <reps>
Set <n>: <weight> kg x <meters> m
Set <n>: <meters> m / <seconds>s
Set <n>: <seconds>s
```

| Token | Maps to |
|-------|---------|
| `40 kg x 15` | `weight_kg=40`, `reps=15` (or `{start:15,end:15}` if a sibling set uses a real `a-b` range — see below) |
| `65 kg x 8-12` | `weight_kg=65`, `rep_range={start:8,end:12}` |

**Per-exercise range coercion:** If any set in the same exercise is `Y kg x a-b` with `a != b`, treat every fixed `Y kg x N` in that exercise as `N-N` for the API (`rep_range: {start:N,end:N}`, `reps` null). Use `scripts/normalize_rep_ranges.py`. Do not coerce when every set is a single number.

| `30 kg x 16 m` | `weight_kg=30`, `distance_meters=16` (e.g. Farmers Walk) |
| `200 m / 120s` | `distance_meters=200`, `duration_seconds=120` |
| `@ 6 rpe` / `@ 9.5 rpe` | **Dropped** for routine API (no RPE field). Keep only if user asks → put summary in exercise notes |
| `[Warmup]` | `type=warmup` |
| `[Failure]` | `type=failure` |
| `[Dropset]` | `type=dropset` |
| (no bracket) | `type=normal` |
| `40s` / `30s` | `duration_seconds` only |

`Set N` index is display-only; preserve order, do not require contiguous numbers.

## Create vs update from a share

- **Create**: user says create/new, or no `TARGET` / no existing match → `POST /v1/routines` with title + notes + exercises.
- **Update**: user says update, or `TARGET title: …` / `TARGET id: …` → map exercises into PUT body for that routine.
- Same title already exists and intent unclear → ask create vs update.

## Agent conversion steps

1. Parse title, notes, exercises, sets, quoted notes.
2. Lookup each exercise title (prefer exact, including `(Barbell)` / `(Machine)` suffixes).
3. Build routine JSON; strip RPE unless user wants it preserved in notes.
4. Preview, then POST or PUT.

### Preview example

```
Create routine "Push Day with PT 💪🔥🔥" (user: rivas)
notes: notes of the day
- Chest Fly (Machine) → …: 2 warmup sets
- Bench Press (Barbell) → …: 3 sets @ 55–60kg
- …
```

## Export: routines.json → routines-share/<id>-<title>.txt

When listing/saving routines for a profile:

1. Write `profiles/<profile>/routines.json` (API dump).
2. Immediately regenerate per-routine share files:

```bash
python .cursor/skills/hevy-api/scripts/routines_to_share.py --profile <profile>
```

Output directory: `profiles/<profile>/routines-share/`

- One file per routine: `<routineId>-<sanitized-title>.txt`
- Title slug: spaces → `-`, strip emoji/unsafe punctuation
- Script clears old `*.txt` in that folder before writing (stale routines removed)
- Do **not** write a combined `routines-share.txt`
- Body is share format (title, optional notes, `updated_at` as date line, exercises/sets)
- Per exercise: emit `rest <N>s` when `rest_seconds` is set; emit `superset <n>` when `superset_id` is set (incl. `0`)
- Set types → `[Warmup]` / `[Failure]` / `[Dropset]`
- Duration → `40s`; weight+reps → `60 kg x 12`; reps-only → `12 reps`
- Weight+distance → `30 kg x 16 m`; distance+duration → `200 m / 120s`; distance-only → `16 m`
- When `reps` is null but `rep_range` is set → use range: `25 kg x 8-10` (or `15 kg x 12` if start==end)
- Routine API has no RPE; exported share lines omit `@ rpe` unless present on the set
