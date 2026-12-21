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
