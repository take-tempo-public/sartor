```toml
schema = 1
id = 216
kind = "item"
title = "Every CI job runs on Linux: there is no Windows or macOS test job"
status = "blocked"
decision_owner = "user"
blocked_on = "the owner's answer: which OS, which tier, before 1.1.0 or not"
branches = ["chore/board-picks-sweep"]
refs = [
  ".github/workflows/ci.yml",
  "docs/dev/work/items/0200-ci-gaps-found-in-the-release-readiness-review.md",
  "docs/dev/work/items/0145-launcher-and-per-os-pushbuttons.md",
]
summary = "ci.yml has no Windows or macOS job, though the launcher targets all three. Wanted before 1.1.0?"
```

Split out of item 200 (point 1) on the owner's pick of 2026-12-13: "Split into three items".

**Observed 2026-12-08 on `main` at `14b3352` (item 200's observation, not re-checked today):** every CI job runs on
`ubuntu-latest`. `.github/workflows/ci.yml` has no Windows or macOS job, though the launcher work (item 145) targets
all three systems and the owner's first-run test was on macOS.

**For the owner:** is a Windows or macOS job wanted before 1.1.0, and for which tier (the unit tests, or the browser
tests too)? Not measured: how long either would take, or how many tests fail off Linux today. Two POSIX-only tests
are skipped on Windows (`tests/test_personal_detail_commit_guard.py`), and local runs on this Windows machine pass
the gate, which is evidence for Windows only as far as one machine goes.

## Updates

### 2026-12-13 -- filed on `chore/board-picks-sweep`

Filed from item 200's point 1. Nothing built.

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-2, `chore/a3-frozen-lines-migration`)

`docs/dev/handoffs/run-queue-loop.md@0b449e16`:559 (session `e265219a`), item 133's unfixed points: "the case-variant name check was not verified on macOS". Item 133
closed without it; a macOS CI job would be what checks it (`blueprints/users.py:164`, `safe.casefold()`). Status
unchanged.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "the owner's answer: which OS, which tier, before 1.1.0 or not"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:65`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)".
