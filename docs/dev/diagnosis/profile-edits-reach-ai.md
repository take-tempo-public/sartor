# Diagnosis — a profile saved in Settings does not reach the AI once the user has onboarded

> **Status:** root cause PROVEN by a failing test (item 130's filed mechanism, until now code-read only)
> **Branch:** `fix/profile-edits-reach-ai`

---

## Symptom

A user who has already used the corpus edits Notes, name, email, phone, LinkedIn or website in
Settings and saves. The save succeeds. The next analyze or generate still uses the old values.

---

## Observed

- `tests/test_profile_edits_reach_context.py` at its first commit on this branch, run as
  `PYTHONUTF8=1 python -m pytest tests/test_profile_edits_reach_context.py -q -p no:cacheprovider`:
  `7 failed, 2 passed in 42.18s`. The test onboards a user from a config, saves a new profile through
  `PUT /api/users/alice/config` (HTTP 200), and reads `context_set["candidate"]` from
  `db/build_context.py:build_context_set_from_db`.
- The six per-field failures, quoted from that run:
  `assert 'Alice Old' == 'Alice New'`, `assert 'old@example.com' == 'new@example.com'`,
  `assert '555-0100' == '555-0199'`, `assert 'https://link.../in/alice-old' == 'https://link.../in/alice-new'`,
  `assert 'https://old.example.com' == 'https://new.example.com'`,
  `assert 'Old directiv...support work.' == 'New directiv...latform work.'`.
- The seventh: after saving with Notes emptied, the context still carried the old directive:
  `assert 'Old directiv...support work.' == ''`.
- The two that passed are the control (before any edit the context carries the onboarded values) and
  the check that saving for a config-only user creates no `Candidate` row.
- `blueprints/users.py:update_config` contains no database call: it validates, calls `_save_config`
  and returns (read at `blueprints/users.py:197-207` on this branch's base).
- The product reads the row, not the config: `build_context_set_from_db` is called at
  `blueprints/analysis.py:161` and `blueprints/analysis.py:343`, and the document header fields are
  read from the row at `blueprints/generation.py:320-323`, `blueprints/generation.py:357-360` and
  `corpus_to_json_resume.py:158-176`.
- Writers of those `Candidate` columns, from
  `git grep -n "candidate\.\(name\|email\|phone\|notes\|linkedin_url\|website_url\)\s*=" -- '*.py'`
  outside `tests/`: no hit. The only writer is the `setattr` loop and the constructor in
  `onboarding/corpus_import.py:177-196`, which fills a field only when it is empty.

---

## Inferred

- The same stale values reach the generated resume's header (name and contact lines), because the
  readers listed above take them from the same row. Read from the code; no document was generated.
- A user who edited their profile before this fix has a row that still differs from their config.
  Nothing in this branch repairs that until they save Settings again. Not measured: how many such
  rows exist on the owner's machine (personal data was not read).

---

## What the fix did

`web_infra/provisioning.py:sync_candidate_profile` copies the six fields from the saved config to the
row; `blueprints/users.py:update_config` calls it after the config write and commits. After the
change the same test file reads `9 passed`, and with `tests/test_users_routes.py`,
`tests/test_route_containment_gate.py` and `tests/test_build_context_db.py` the run reads
`84 passed in 13.95s`.

Choices, and what each costs:
- **Overwrite, and clear on empty.** The config is the only place a user edits these fields, so it
  wins. A request that omits a field clears it on the row, which matches what the same request
  already does to the config file (the route replaces the whole file).
- **No row is created.** A user with no row stays config-only; provisioning copies the config when
  the row is first made.
- **Two writes, not one transaction.** The config file is written first, then the row. If the
  database write fails the route answers 500 with the file already changed; saving again converges.
- **No repair of rows that are already stale.** `db/migrations/` was out of scope for this run.

---

## Falsified

- Nothing ruled out. The filed mechanism was the first one tested and the test shows it.
