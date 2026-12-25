```toml
schema = 1
id = 216
kind = "item"
title = "CI runs each starter's tests on its own system: Windows, macOS and Linux"
status = "blocked"
decision_owner = "user"
blocked_on = "the first CI result of its three jobs; run K1's close-out records it and closes the item"
branches = ["chore/board-picks-sweep", "chore/run-k1-install"]
refs = [
  ".github/workflows/ci.yml",
  "docs/dev/work/items/0200-ci-gaps-found-in-the-release-readiness-review.md",
  "docs/dev/work/items/0145-launcher-and-per-os-pushbuttons.md",
]
summary = "Three jobs run each starter's tests on its own system, engine stubbed. Built in run K1; first result pending."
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

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-216` (round 1, "The owner's picks, 2026-12-18"): "Windows and macOS, required once stable" (rec.).
- **Superseded** (question dialogs, "The owner's answers at the planning session"): "CI systems: 'Starter tests and the image check only (Recommended)'. This replaces the round 1 pick on item 216."
- **Run:** K1 ("item 145 and item 216 rewritten"), per the revised run sequence ("The program as revised, 2026-12-18 (current)"). The revised program supersedes this item's scope; its status is kept here and run K1 rewrites it.

### 2026-12-24 -- the scope, rewritten around the starter (run `a4-leftovers`, unit `k1draft`)

**This section is the item's current scope.** The question above is answered: on 2026-12-18 the owner replaced the
round 1 pick with "Starter tests and the image check only (Recommended)". The status and `blocked_on` are unchanged by
this unit's brief, so **`blocked_on` still names a question that has its answer**; run K1's sitting should reopen the
item. The title was "Every CI job runs on Linux: there is no Windows or macOS test job" and the summary "ci.yml has no
Windows or macOS job, though the launcher targets all three. Wanted before 1.1.0?"

**What this item delivers now:** each starter's tests run in CI on the starter's own system: PowerShell on Windows, the
shell script on macOS and on Linux. The container engine is a stand-in that records its calls, because the program
says "with the engine stubbed where a runner cannot run one". The image check itself is on item 145.

**Not in it:** the unit tests or the browser tests on Windows or macOS. Users run one Linux image, so those tests keep
running on Linux only. Two things therefore stay unchecked: Python code on macOS (item 133's case-variant name check
is the known case, above), and Windows beyond the owner's own machine.

**Required or not** is a branch protection setting, which only the owner can change; the recommendation is in
`docs/dev/diagnosis/run-k1-draft.md`, question 6.

**Done when:** the starter jobs run on a pull request and pass on all three systems, and a starter broken on purpose
turns its own job red.

### 2026-12-25 -- the jobs are built (run `k1-install`, unit `startci`)

Reopened by this unit, since the question in `blocked_on` had its answer: "Starter tests and the image check only
(Recommended)". Now `blocked` on one thing, the first result of the jobs, which arrives after the last commit this unit may
make. Run K1's close-out reads it and closes the item.

`ci.yml` has `Starter: Windows`, `Starter: macOS` and `Starter: Linux`. Each runs its starter's tests with the stand-in
engine, then breaks the starter in the runner's own copy and wants the test to fail. `tests/test_starter_ci.py` pins them.
They are not required checks; making them so is the owner's step, once they have been stable.
