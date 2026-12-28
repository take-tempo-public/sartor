```toml
schema = 1
id = 223
kind = "item"
title = "Move the database path into Config, so a test app is isolated by construction"
status = "deferred"
blocked_on = "the owner's go-ahead for a product change to db/session.py, which needs a C-10 consumer list first"
decision_owner = "user"
branches = ["chore/run-picks-2026-12-14"]
refs = [
  "docs/dev/work/items/0219-tests-can-reach-the-checkouts-own-database.md",
  "db/session.py:32",
  "db/session.py:88-98",
  "tests/conftest.py",
]
summary = "Item 219's point 5: the database path lives outside Config, so test isolation rests on a fixture, not on construction."
```

Filed on 2026-12-14 from item 219's point 5, on the owner's pick (question dialog, 2026-12-14): "Close 219, file
point 5 on its own".

**What it is.** Item 219 (closed) kept tests off the checkout's own database with an autouse fixture and a guard
that refuses a connect to the real file (PR #267). Both are in the tests. The database path itself is read in
`db/session.py`, outside `Config`, so a test app is isolated only because a fixture remembered to redirect it.
Moving the path into `Config` would make a test app isolated by construction.

**Before any edit.** Item 219 counted `db/session.py` as imported by 101 Python files, 22 outside `tests/`, by
`git grep` for its import forms (2026-12-13; not re-counted here). That is a shared contract under charter C-10, so
the consumer list comes first.

**Why deferred, not open.** It is a product change with no failure today: the guard from item 219 fails a test that
opens the real file. Item 219's known limits (a child process, a path spelled another way) are the cases this item
would close.

## Updates

### 2026-12-14 -- filed (`chore/run-picks-2026-12-14`)

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-223` (round 1, "The owner's picks, 2026-12-18"): "Pull into run E" (rec.).
- **Run:** E, per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-25 -- the guard failed a full gate (run `k1-followups`, unit `closeout`)

**Observed.** The first full gate on `982e49b5` (local Windows) ended `224 passed, 5996 deselected, 1 error` in its browser tier:

```text
ERROR at teardown of test_populated_corpus_lands_on_tailor
E   Failed: this test tried to open the checkout's own database 1 time(s) (...\db\resume.sqlite); the connect was refused (item 219)
```

The test itself passed. The file on disk is unchanged (2,134,016 bytes, modified 2026-12-13). The test's whole file then passed 8
of 8 runs, two at a time, with reruns off. The branch changes no code that this test runs.

**Inferred, not shown:** a request still running in the app when the test ended, after the test's database path had been put back.
Item 219 names that limit ("a refused connect from an app worker thread that outlives its test"). The guard does not record who
made the connect, so nothing here proves it.

**So "no failure today" above no longer holds.** For run E: record the thread and the stack at the refused connect first, then
decide. The status is the owner's and is unchanged.

### 2026-12-27 -- second sighting, the first in CI (run `item5-fix`, unit `leftovers`)

**Observed.** Pull request #306 (run `b-evalprep`, head `b2ecbdf7`): `python -m scripts.ci_wait 306` ended with exit 3, all
seven required checks passed and one test retried. CI run 52175206361, job 161339450194 ("UX / a11y / PDF (Playwright,
py3.12)"). Quoted from the job's log, read with `gh run view` on 2026-12-27, timestamps cut:

```text
tests/ux/regression/test_20260611_wizard_flow_polish.py::test_iterate_clarify_questions_scroll_into_view PASSED [ 17%]
[ux] RERUN — this attempt FAILED: tests/ux/regression/test_20260611_wizard_flow_polish.py::test_iterate_clarify_questions_scroll_into_view
tests/conftest.py:445: in _default_db_path
    _fail_if_real_db_opened(_REAL_DB_OPENS)
E   Failed: this test tried to open the checkout's own database 1 time(s) (/home/runner/work/sartor/sartor/db/resume.sqlite); the connect was refused (item 219)
```

The first attempt's body passed and its teardown failed: `tests/conftest.py:445` is the end of `_default_db_path`, after
its `yield`. The retry passed. The job ended `225 passed, 1 skipped, 6314 deselected, 1 xfailed, 1 rerun`. The queue note
of run `b-evalprep` and this run's brief say "at setup"; the log's only "setup" is the heading of the captured
stderr it prints under the failure.

**The same shape as 2026-12-25:** a browser test whose body passed, one refused connect, failed at teardown. A different
test, and Linux this time, so it is not one test and not only this machine. The log does not say who made the connect,
so the inference above is still not shown. The status is the owner's and is unchanged.

### 2026-12-28 -- the cause shown, and a wait added in the tests (run `d1-correctness`, unit `page228`)

The failure came back in 6 of 22 runs of three browser test files. A temporary recorder at the refused connect named the
thread 3 of 3 times: a server request thread still answering a request the page had sent, after its test had put the
database path back. That is the mechanism inferred on 2026-12-25. The browser suite's server now waits for its request
threads, at most 5 seconds, before a test ends (`tests/ux/serving.py`, tested by `tests/test_ux_server_drain.py`); the same
files then passed 20 of 20. A request that outlasts the 5 seconds can still do it. The product change this item is about
is not made, and the status is the owner's and is unchanged. The lines: `docs/dev/diagnosis/run-d1-correctness/page228.md`.
