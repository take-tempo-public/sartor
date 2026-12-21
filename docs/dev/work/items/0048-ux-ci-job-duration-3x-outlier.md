```toml
schema = 1
id = 48
kind = "item"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-loop-2026-12-19"]
title = "UX CI job ran 14m49s against a ~5m baseline on PR #102 — 3x outlier, green, uncharacterized"
refs = [
  ".github/workflows/ci.yml",
  "scripts/ci_wait.py",
]
summary = "ux job took 14m49s on PR #102 vs ~5m1s on PR #100 — zero reruns, so not a flake; the runtime is the anomaly."
verified_by = [
  "tests/test_ci_workflow_timeouts.py",
]
closure_exception = "owner, 2026-12-18 -- accepted as a limit; the outlier's cause is not fixed, a job time limit bounds it. Round 2 card for this item: \"Accept as a limit\" (docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md, 'Round 2 picks, 2026-12-18', 'Limits, one by one'; the doc does not print that card's id). Round 1 card `a1-b-limits`: \"Show me each first\". The revised program places it as \"48 (with a job time limit)\"."
resolution = "Accepted as a limit with a job time limit: the ux job has timeout-minutes: 30 (.github/workflows/ci.yml), set from 30 green runs at 6.2-9.6 min (median 7.0); the 14m49s outlier stays unexplained."
```

Observed 2026-08-05 on PR #102 (`feat/ci-wait-wrapper`), reported by
`python -m scripts.ci_wait 102`:

- **PR #102** — `UX / a11y / PDF (Playwright, py3.12)` → `pass`, **14m49s**
- **PR #100** — same job, same workflow → `pass`, **5m1s** (recorded in the item-44 closure)

Roughly **3x** the established duration, on a branch whose diff contains **no UX-tier
change at all** (`scripts/ci_wait.py`, `tests/test_ci_wait.py` and docs; the 21 new tests
are non-UX and the local ux tier was unchanged at 138 passed / 1 xfailed / 1 xpassed).

**This is not a flake, and it must not be filed as one.** The job passed, and the wrapper
scanned the job log directly and found **zero `RERUN` markers and zero rerun-rate alarm
lines** — so no test needed a retry. Whatever this is, it is not the absorbed-retry class
items 44/46/47 cover. Filing it as a flake would corrupt that class's evidence base.

**Why it is worth watching rather than ignoring.** The UX tier's whole documented flake
class is timing/contention-sensitive (`ci.yml`'s "Flake policy" block; item 29's
CPU-saturation mechanism). A runner slow enough to triple the wall-clock is, by
construction, a runner under materially different load than the one the 5m baseline came
from — which is the same variable those flakes are sensitive to. A duration outlier is
therefore a **leading indicator** for that class even when the run is green.

**Deliberately not diagnosed here (n=1).** One sample cannot distinguish a slow shared
runner, a cache miss on the ~150MB Chromium download (`actions/cache` step), or a real
slowdown in the suite. The honest statement is that it is uncharacterized.

**What would settle it:** per-job duration is already in `gh pr checks --json` output;
`scripts/ci_wait.py` reads that JSON and currently discards the elapsed field. Recording it
per run — or having the wrapper flag a job exceeding some multiple of its own recent median
— would turn this from an anecdote into a series, at no extra API cost. Not built on this
branch (scope was the wrapper itself).

## Updates

### 2026-08-05 — filed during feat/ci-wait-wrapper (owner-directed)

Filed at the owner's explicit direction after the wrapper surfaced the duration on its
first real use. Owner context: the UX-suite flake class has consumed more than a month of
sessions, and a full redesign of the suite is under active consideration.

### 2026-08-06 — partial data, and it narrows the mechanism (`feat/flake-rate-measurement`)

**This does NOT settle the item — it measures a different thing than what was asked
for, and that gap is itself informative.** This item asks for per-*job* duration
(`gh pr checks --json`'s discarded `elapsed` field, or `gh run view --json jobs`) —
neither is collected by `scripts/flake_rates.py`, which only parses `pytest`'s own
terminal-summary wall clock from inside the job log (`SummaryCounts.duration_s`). The
two are not the same measurement: job duration includes checkout, Python/Playwright
setup, and Chromium install/cache; pytest's own duration is execution time only.

That distinction is exactly what the data says something about. Across the 30-run
backfill (2026-08-03 → 2026-08-06), the ux tier's own pytest step ran a **tight,
unremarkable 225.1s–275.4s** (median 242.1s, n=30) — including **run
[`31047661015`](https://github.com/take-tempo-public/sartor/actions/runs/31047661015)
itself**, the PR #102 run this item was filed from (its ux job was reported at 14m49s
= 889s total; its pytest step here measured 275.45s — the second-highest in the whole
window, but not a 3x outlier the way the full job time was).

**So: pytest's own execution was not the source of the 3x job-duration anomaly on
PR #102.** Whatever cost the extra ~10 minutes was outside the pytest step — checkout,
environment setup, or (the item's own leading candidate) a Chromium cache miss. This
doesn't identify which; it rules out one candidate (a real suite slowdown) with real
data rather than leaving it as pure conjecture. Still n=1 for the anomaly itself — no
second 3x outlier appears in this 30-run window. Raw series and every run's pytest-step
duration: `docs/dev/flake-rates/` (`kind: "session"` records, `duration_s` field for
`tier: "ux"`, `session_index: 0`).

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-limits` (round 1, "The owner's picks, 2026-12-18"): "Show me each first". Each limit became its own card in round 2. This item is on the card's list ("Accept as documented limits").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Limits, one by one"): "Accept as a limit".
- **Run:** A1, close as an accepted limit "with a job time limit" (unit `limits`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed as an accepted limit (run `loop-2026-12-19`, unit `limits`)

The owner's pick on this item's round 2 card: "Accept as a limit" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Round 2 picks, 2026-12-18", "Limits, one by one"; the doc does not print the card's id). Round 1 card `a1-b-limits`: "Show me each first". Both recorded on this item by unit `picks`. Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/limits.md`.

The revised program places it as "48 (with a job time limit)" ("The program as revised, 2026-12-18 (current)", run A1).
- `.github/workflows/ci.yml`, job `ux`: `timeout-minutes: 30`, with a comment giving the reason. GitHub's default is 360.
- The value: 30 green runs of `UX / a11y / PDF (Playwright, py3.12)`, 2026-12-16 to 2026-12-21 (runs `49748864689` to `50720217707`), took 6.2 to 9.6 minutes, median 7.0 (`gh run list` and the jobs API, read 2026-12-20). 30 is twice this item's own green outlier (14m49s), so that run would still pass.
- `tests/test_ci_workflow_timeouts.py` pins it (30 to 60 minutes). Red before the edit: `AssertionError: the ux job has no timeout-minutes; a hung run would hold the runner for GitHub's 360-minute default (item 48)`. A copy with 10 or with 360 fails the bounds test.
- What stays unknown: the cause of the PR #102 outlier. A hung run now ends at 30 minutes, red, instead of holding the runner.
- `decision_owner` is `agent`: closed on the owner's pick quoted above.
