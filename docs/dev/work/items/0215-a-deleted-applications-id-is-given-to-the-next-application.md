```toml
schema = 1
id = 215
kind = "item"
title = "A deleted application's id is given to the next application, and the id-keyed routes answer for whoever holds it"
status = "blocked"
decision_owner = "user"
blocked_on = "the owner's pick, before 1.1.0"
branches = ["chore/board-picks-sweep"]
refs = [
  "docs/dev/diagnosis/profile-delete-uncovered.md",
  "db/models.py:751",
  "blueprints/applications.py",
  "blueprints/templates.py",
  "tests/test_profile_delete.py",
  "docs/dev/work/items/0133-no-way-to-delete-a-candidate-profile.md",
]
summary = "SQLite reuses a deleted application id; 21 routes answer by id alone. Stopping it is a migration: decide before 1.1.0."
```

Split out of item 133 on the owner's decision of 2026-12-13 (question dialog): "Own item, decide before 1.1.0
(Recommended)". Nothing is built here. The evidence is item 133's, in
`docs/dev/diagnosis/profile-delete-uncovered.md`; the three observations it rests on are quoted by their labels.

**What was seen (2026-12-13, `fix/profile-delete-uncovered`):**

- **O-1.** The database hands a deleted application's id to the next application, and the id-keyed route then
  answers for the new owner. `tests/test_profile_delete.py`, `test_an_application_id_is_handed_to_the_next_profile`:
  a profile with one application (id `n`) is deleted, `GET /api/applications/n` answers 404, a second profile is
  seeded, its application holds id `n`, and `GET /api/applications/n` answers 200 naming the second profile.
- **O-5.** `application.id` is a plain integer key (`db/models.py:751`); `grep -c "sqlite_autoincrement" db/models.py`
  printed `0`.
- **O-6.** Twenty-one routes are keyed by the application id alone (18 in `blueprints/applications.py`, 3 in
  `blueprints/templates.py`).

**What it means in use.** Since PR #255 one browser tab carries nothing keyed to the old id across a profile switch.
A second tab left open on the old id would be served the new application. It needs one person, two tabs and a
delete in between. That case was reasoned from O-1 and not driven in a browser.

**What stopping it takes.** Never reusing an id means `AUTOINCREMENT` on the id-keyed tables, which in SQLite
rebuilds each table: a schema migration over tables that hold the owner's data. It would want a consumer
enumeration first (C-10), a backup, and a rehearsal on a copy of a real database. The other way, checking on each
of the 21 routes that the application belongs to the profile the page is on, changes no schema and was not
designed.

**For the owner, before 1.1.0:** migrate, guard the routes, or record it as an accepted limit.

## Updates

### 2026-12-13 -- filed on `chore/board-picks-sweep`

Filed when item 133 was closed. Not started. Which tables besides `application` are id-keyed in routes was not
enumerated.

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-2, `chore/a3-frozen-lines-migration`)

`docs/dev/handoffs/run-queue-loop.md@0b449e16`:443 (session `9aa81270`): "Whether a stale handle could have reached another profile's application was not examined (item
133 raised it; the dossier's I-2)." Item 133's resolution moved application id reuse here. Still not examined.
Status unchanged.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "the owner's pick, before 1.1.0"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:64`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)".

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-215` (round 1, "The owner's picks, 2026-12-18"): "Migrate to stop reuse" (rec.).
- **Run:** E ("215's migration"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
