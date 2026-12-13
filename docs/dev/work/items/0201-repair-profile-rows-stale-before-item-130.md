```toml
schema = 1
id = 201
kind = "item"
title = "A one-time repair for candidate profile rows that went stale before item 130's fix"
status = "open"
decision_owner = "user"
refs = [
  "docs/dev/work/items/0130-profile-edits-never-reach-candidate-row.md",
  "docs/dev/diagnosis/profile-edits-reach-ai.md",
  "web_infra/provisioning.py",
  "blueprints/users.py",
  "db/build_context.py:205-220",
]
summary = "Rows stale before item 130's fix are repaired only when Settings is saved again; whether to repair once is undecided."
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
