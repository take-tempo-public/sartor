```toml
schema = 1
id = 139
kind = "item"
title = "capture_screenshots leaves its demo user behind: cleanup skips on failure, and DB rows always persist"
status = "closed"
decision_owner = "agent"
branches = ["feat/docs-assets-enforcement", "chore/run-loop-2026-12-19"]
refs = [
  "scripts/capture_screenshots.py:706-709",
  "tests/test_capture_cleanup.py",
  "docs/dev/blast-radius/docs-assets-enforcement.md",
]
summary = "cleanup() runs only on success; demo DB rows are never removed, so a stale import blocks later runs."
verified_by = [
  "tests/test_capture_cleanup.py::TestCreatedStateIsRemoved::test_failure_removes_everything_created_and_the_body_error_escapes",
]
resolution = "main() runs the capture in try/finally, and a run deletes only what it created (fix/capture-cleanup-demo-state)."
```

**Observed (2026-10-01, `feat/docs-assets-enforcement`, D4 step 4):**
- Two capture runs failed at Generate, and each left `configs/demo.config`, `resumes/demo/`
  and `output/demo/` behind. `cleanup()` (`scripts/capture_screenshots.py:408`) is called
  only after a successful run (`:536`), not from a `finally`.
- The demo candidate's database rows are never removed, by design (the comment at the end
  of `cleanup()`). An earlier run had imported the synthetic résumé with year-only dates,
  and those rows kept tripping the month-precision gate on every later run. The full
  evidence trail is the D4 dossier's step-4 addendum. The owner had the stale rows removed
  by hand on this branch.

**Why it matters:** the capture's output depends on whatever earlier runs left in the
owner's database, not only on the fixture. A run can fail, or show duplicate roles, for
reasons the script never sees.

**Fix direction (not built):**
- Move `cleanup()` into a `finally`.
- Have the script start from a known-empty demo candidate. That needs a delete path for a
  candidate's corpus, which doesn't exist yet (item 133). Until it does, a pre-run check
  that **refuses** when the demo candidate already holds roles would at least fail loudly
  at the start, instead of at Step 5 after the paid calls.

### 2026-10-02 — re-parented out of epic 39 (`chore/release-v1.1.0`)

Epic 39 merged as PR #150 and closed. The owner directed its open children to stand on their own under Open, rather than hold the epic open.

### 2026-12-09 — fixed on `fix/capture-cleanup-demo-state` (unattended run; status left open for the owner)

Both halves are built, and the delete path the fix direction waited on was not needed: item 133 is a product delete of a real profile; the script needs only to remove its one fixed username. `main()` runs the capture in `try`/`finally` (`scripts/capture_screenshots.py`, `main` and `_run_capture`), so cleanup runs on success, on an exception and on `KeyboardInterrupt`. `cleanup()` also runs `_delete_demo_candidate()`: one `DELETE` of the `candidate` row with `username = DEMO_USER` (`"demo"`), exact match; every dependent table cascades. Evidence: `docs/dev/diagnosis/capture-cleanup-demo-state.md` (Observed 8: four of the ten tests in `tests/test_capture_cleanup.py` failed on HEAD, in a temporary database; all ten pass now).

Not verified: a real capture run (needs the app, a browser, `.api_key` and paid calls; none used). Open limits: a killed process runs no cleanup; the identity is the name alone, so a real profile named `demo` would lose its database rows on a default run; the script's file paths follow the repo root while the database path follows `SARTOR_HOME` when set. The "refuse at start if the demo candidate already holds roles" idea in the fix direction was not built: with cleanup running on failure, a default run no longer leaves rows, and `--keep-user` iteration depends on them persisting.

### 2026-12-09 — fix round 1 on `fix/capture-cleanup-demo-state` (supersedes the limits above; status still open)

The review's top finding stands: the first fix keyed deletion on the name alone and so destroyed a pre-existing `demo` profile (or an earlier failed run's leftovers) on every exit path. The rule is now that a run deletes only what it created. `main()` snapshots the `demo` candidate row and each demo path before any setup; `cleanup()` removes only what was absent then, and names what it left in one line. Each cleanup step is independent, a failure is printed and never raised over the capture's own exception or Ctrl-C, a path counts as removed only after it is checked gone, and a successful run that could not clean up exits 1. `--purge-demo` (default off, mutually exclusive with `--keep-user`) is the explicit opt-in to delete pre-existing demo state; without it a default run cannot delete any. `docs/dev/screenshot-capture.md` and the `CHANGELOG.md` entry state the behaviour. Evidence: `docs/dev/diagnosis/capture-cleanup-demo-state.md` (Observed 9; the reviewer's mutation check is recorded there as the reviewer's result).

Not verified: a real capture run. Open limits: a killed process runs no cleanup; a run against a pre-existing `demo` user adds rows to it (applications, runs) and cleanup leaves them; Windows matches the file names case-insensitively while the database match is exact; file paths follow the repo root while the database path follows `SARTOR_HOME` when set.

### 2026-12-09 — fix round 2 on `fix/capture-cleanup-demo-state` (final; supersedes round 1's "left in place" design; status still open)

The re-review found that a default run still modified pre-existing demo state: the seed copy overwrote `resumes/demo/priya_master.docx`, a pre-existing demo directory kept this run's new files, a pre-existing candidate got new rows, a failed stat counted as "absent", and argparse prefixes enabled the purge. The contract is now simpler and true: **a default run refuses to start when any demo state exists** (the `demo` candidate row, any demo path, the scratch directory, the seed copy, or anything that cannot be checked with certainty), exits 2, and has written and deleted nothing. Over existing state you choose `--keep-user` (reuse it as before this branch, delete nothing; it may overwrite the seed and add files and rows) or `--purge-demo` (delete the exact-keyed demo state first, stop if that cannot finish, then run a normal capture whose cleanup removes what it created). Flags must be typed in full. `cleanup()` keeps the snapshot check as a second guard. Docs: `docs/dev/screenshot-capture.md`, the script docstring and help text, `CHANGELOG.md`, the dossier (Observed 10). 59 tests; 17 failed first.

Not verified: a real capture run (none made). Open limits: a killed process leaves state, which the next default run refuses on and names; the files are looked for under the checkout and the database at `SARTOR_HOME` when it is set; file names match case-insensitively on Windows while the database match is exact.

### 2026-12-10 -- caveats from the final read-only safety check (orchestrator)

A third reviewer read the final code (`26d64ba2`) and ran only `tests/test_capture_cleanup.py` (59 passed; its fixtures redirect every path and the database to a temp directory). It confirmed: every statement before the refusal is a read; an unreadable check counts as present; the purge is keyed on the exact username and five fixed paths and cannot be enabled by default, by abbreviation or by an environment variable; `--keep-user` deletes nothing. Caveats, none fixed here:

- The snapshot's database read opens a normal connection, not a read-only one, and the app's database runs in WAL mode. Whether that read can create or touch a WAL sidecar file was **not verified**; the tests would not see it. "Written nothing" in the script and the docs rests on this.
- No runtime guard stops an empty `DEMO_USER`; only a test pins the constant.
- A symlink or junction at a demo path is not tested.
- A second Ctrl-C during cleanup skips the remaining steps.
- Still not verified by a real run of the script, by design on this machine.

## Updates

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:27 UTC: "Move to watching". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Done: status is now `watching`.

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-3, `chore/a3-frozen-lines-migration`)

The `refs` lines have drifted. Still so on this branch: `refs` cite `scripts/capture_screenshots.py:408` and
`:536`; `cleanup()` is now defined at `:593` and called at `:687` and `:709`. Not edited here. Status unchanged.

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:895 (session `capture-cleanup-demo-state`): **Item 139's toml `refs` line numbers have drifted** (`:408` and `:536`, now about `:411` and `:542` and shifted again); not edited.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-fixed` (round 1, "The owner's picks, 2026-12-18"): "Close all" (rec.). This item is on the card's list ("Close as already fixed").
- **Run:** A1, close as fixed (unit `closes`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed (run `loop-2026-12-19`, unit `closes`)

The owner's pick `a1-b-fixed`: "Close all" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Close as already fixed"; recorded on this item by unit `picks`). Re-read at `223050db`. Where a bullet says the test fails, that was run with the fix mutated out in memory (the repo untouched). Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/closes.md`, "Item 139".

- With the `try/finally` replaced by the pre-fix sequence (cleanup only after success), the test fails for both an exception and a Ctrl-C (`2 failed, 3 passed`).
- Not seen: a real capture run (it needs paid calls). The open limits in the 2026-12-10 entry stand.
- `refs` corrected: `:408` and `:536` had drifted, as the 2026-12-15 entry noted.
