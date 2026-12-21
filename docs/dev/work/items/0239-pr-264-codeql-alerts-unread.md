```toml
schema = 1
id = 239
kind = "item"
title = "PR #264 merged with CodeQL red: six new alerts, two of them errors, never looked at"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "docs/dev/handoffs/run-loop-2026-12-18.md",
  "docs/dev/work/items/0217-codeql-findings-never-block-and-open-alerts-are-untracked.md",
  "tests/test_education_import_trace.py",
  "tests/test_education_review_state.py",
  "db/migrations/versions/0017_education_review_state.py",
]
summary = "CodeQL check run 151230252899 on #264: two assert-with-side-effect errors in tests, four unused globals. Run L."
```

Filed on 2026-12-20 on `chore/run-loop-2026-12-19` (unattended run `loop-2026-12-19`, unit `file`), by the owner's
pick `a1-b-file` "File them in run A", quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md` (line
245). The line is `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 line 22, quoted: "**PR #264's CodeQL failure** (6
new alerts, 2 errors) was never looked at; item 217 covers CodeQL policy, not this run. `cbd7348b` [216]".

## Seen (2026-12-20, read-only `gh`)

`gh pr view 264`: `MERGED` 2026-12-14T01:35:24Z; every check `SUCCESS` except `CodeQL`, `FAILURE` (the smoke eval
`SKIPPED`). Check run `151230252899`, title "6 new alerts including 2 errors", summary "2 errors / 4 notes". Its
annotations (`gh api .../check-runs/151230252899/annotations`):

- `failure` `tests/test_education_import_trace.py:226`: An assert statement has a side-effect
- `failure` `tests/test_education_review_state.py:185`: An assert statement has a side-effect
- `notice` `db/migrations/versions/0017_education_review_state.py:35`, `:36`, `:37`, `:38`: Unused global variable

The lines at `ddb7e65a`:

- `db/migrations/versions/0017_education_review_state.py:35-38` are `revision`, `down_revision`, `branch_labels` and
  `depends_on`: Alembic's module globals, which Alembic reads by name, so "unused" is a false positive there.
- `tests/test_education_review_state.py:185` is `assert client.delete(f"/api/education/{pending_id}").status_code ==
  200`: the request is made inside the `assert`, so under `python -O` (asserts stripped) the delete would not happen.
- `tests/test_education_import_trace.py:226` is now `session.close()`; the line has moved since #264 (unit i264's
  commits touched these tests), so the flagged assert was not located.

Not read: whether the alerts are still open on `main` (the code-scanning list was not queried).

## Where it goes

Run L, "Security and dependencies": "217 and PR #264's alerts" (the program doc, "The program as revised, 2026-12-18
(current)"). Item 217 holds the CodeQL policy (`a1-217` "Triage, then block new high"); this item holds these six.

## Updates

### 2026-12-20 -- filed on `chore/run-loop-2026-12-19` (unit `file`)
