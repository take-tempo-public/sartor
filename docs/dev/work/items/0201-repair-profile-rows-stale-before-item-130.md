```toml
schema = 1
id = 201
kind = "item"
title = "A one-time repair for candidate profile rows that went stale before item 130's fix"
status = "closed"
decision_owner = "user"
branches = ["chore/run-d1-correctness"]
refs = [
  "docs/dev/work/items/0130-profile-edits-never-reach-candidate-row.md",
  "docs/dev/diagnosis/profile-edits-reach-ai.md",
  "web_infra/provisioning.py",
  "blueprints/users.py",
  "db/build_context.py:205-220",
]
summary = "Profile rows left stale before item 130's fix are repaired from the saved configs once, at the next start of Sartor."
resolution = "At start-up, once per data folder, each saved config is copied to its row with the copy a Settings save makes. Not covered: a WSGI host that never calls main()."
verified_by = [
  "tests/test_profile_repair_at_startup.py",
]
```

Item 130 (closed 2026-12-09) made a Settings save copy the six Settings-owned fields (name, email, phone,
LinkedIn, website, Notes) to the candidate row the AI context is built from
(`web_infra/provisioning.py:sync_candidate_profile`, called from `blueprints/users.py:update_config`). A row
that went stale before that fix keeps its old values until the user saves Settings again; until then the
AI reads the old Notes and identity fields. This item is the question of whether to repair such rows once,
and how. Not designed here: the decision, and any design, are the owner's. The mechanism and the fix are in
`docs/dev/diagnosis/profile-edits-reach-ai.md`.

## Updates

### 2026-12-09 — filed on `chore/board-closes`

Filed when item 130 was closed on the owner's decision of the same day; the undecided repair was listed
under that item's "Still open" note on 2026-12-08. Nothing built, no data read, and how many rows are
stale on any machine was not measured.

### 2026-12-13 -- the owner's pick on the decisions page (`feat/first-run-account-name`)

Owner, decisions page, saved 2026-12-13 07:17 UTC: "Measure first, then decide". Recorded only: owner, question dialog, 2026-12-12, on picks that ask for work outside this run's four branches, "Record only (Recommended)". Nothing was done on this item in this run.

### 2026-12-13 -- measured on this machine, on the owner's pick "Measure first, then decide" (`chore/board-picks-sweep`)

A read-only scratch script opened `db/resume.sqlite` in read-only mode and compared each `candidate` row with its
config file on the six fields `sync_candidate_profile` copies (`SETTINGS_PROFILE_FIELDS`), the same way that function
reads them (an empty value and a missing one count as equal). It printed counts and field names only; no value from
a row or a config was printed. The database file's modification time was the same before and after.

```
fields compared: ['name', 'email', 'phone', 'linkedin_url', 'website_url', 'notes']
candidate rows: 6
config files: 4
rows with no config file: 2
rows matching their config on every field: 3
rows differing on at least one field: 1
differing rows per field: {'name': 0, 'email': 1, 'phone': 1, 'linkedin_url': 0, 'website_url': 0, 'notes': 1}
```

**What it shows:** on this machine one profile of four is stale, on three fields, Notes among them. **What it does
not show:** which side is the newer one (the comparison cannot tell a stale row from a config edited by hand); which
profile it is (not printed); anything about another machine. Two rows have no config file; whether those are
leftovers of deleted profiles or demo rows was not looked at.

**For the owner, now with a number:** repair once at start-up (copy config to row for every profile, the same copy a
Settings save makes), or leave it to the next Settings save. Not designed here. Status unchanged.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "the owner's pick: repair once at start-up, or wait for the next Settings save"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:59`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)".

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-201` (round 1, "The owner's picks, 2026-12-18"): "Repair once at start-up" (rec.).
- **Run:** D1, per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-28 -- closed on `chore/run-d1-correctness` (run `d1-correctness`, unit `repair201`)

Built to the owner's pick, "Repair once at start-up". `app.main()` calls `web_infra/provisioning.py:repair_stale_profile_rows`,
which runs `sync_candidate_profile` for each saved config and then leaves a marker file beside the database. A row with no
config is untouched; a failure is logged, does not stop the start, and is tried again at the next one. The evidence and the
limits: `docs/dev/diagnosis/run-d1-correctness/repair201.md`.
