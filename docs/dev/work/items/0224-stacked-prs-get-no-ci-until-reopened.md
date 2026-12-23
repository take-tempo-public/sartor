```toml
schema = 1
id = 224
kind = "item"
title = "A PR stacked on another branch gets no required checks, and its automatic move to main starts none; ci_wait then errors (exit 2)"
status = "open"
decision_owner = "user"
branches = ["chore/run-picks-2026-12-14"]
refs = [
  ".github/workflows/ci.yml",
  "scripts/ci_wait.py",
  "docs/dev/unattended-runs.md",
]
summary = "PR on another branch gets no CI; its move to main starts none, so ci_wait exits 2. Close and reopen starts it."
```

Filed on 2026-12-14 during the unattended run of that date (`docs/dev/diagnosis/unattended-run-2026-12-14.md`), on the
owner's words "track what happened that broke this session".

## Seen

- **The stop.** After `gh pr merge 269 --merge` (merge commit `2ffcf13b`), `python -m scripts.ci_wait 270` printed
  `6 required context(s) from branch protection on PR #270`, each `<- not registered yet`, then
  `no required checks reported on the 'fix/handle-strip' branch`, `RuntimeError: ... produced no JSON (exit 1)` and
  `ci-wait: ERROR (exit 2)`. The plan's rule for exit 2 stopped #270 and #271, which were left open.
- **Why no checks existed.** `.github/workflows/ci.yml:3-7` runs on `push` to `main` and on `pull_request` with
  `branches: [main]`. #270 was opened with base `feat/unattended-run-method`, so only the `verify` check ran on it.
  `gh run list --branch fix/handle-strip` showed one run, `chain-verify pull_request ... success`.
- **The base move starts nothing.** #270's issue events: `automatic_base_change_succeeded 2026-12-14T19:42:15Z`, and
  no CI run after it. A base change is not among the `pull_request` events the workflow's default types fire on.
- **The way through, on the owner's answer** ("yes, close and reopen #270 then #271"): `gh pr close 270`, then
  `gh pr reopen 270` (events `closed 21:09:33Z`, `reopened 21:09:35Z`). Twenty seconds later `gh pr checks 270`
  listed all six required checks as `pending`.
- **Cost:** about 1 h 27 min with the run stopped, from the base move to the owner's answer.
- **Not seen before in the records:** `git grep` over `docs` and `scripts` for close-and-reopen, retarget and
  base-change wording found no earlier case. Phase 1 of the same run used one PR to `main` and did not meet it.

## What it means

- The run method (`docs/dev/unattended-runs.md`, "The build order", steps 2 and 4) stacks each branch on the one
  before and opens each PR before building the next. Its line "The pull request's required checks are the only
  mechanism behind them" is not true for any PR after the first until that PR is moved to `main` and a new event
  fires. Branches B and C had their local gates and no CI until then.
- A stacked PR whose base is not `main` is under no branch protection, so it could have been merged into its base
  branch with no checks at all. That did not happen here.

## Options (for the owner)

1. **Open stacked PRs against `main`** from the start. CI runs at once on each; the diff shown includes the branches
   below it until they merge. Free.
2. **Keep stacked bases; close and reopen each PR after its base moves** (what was done). Free; one more step each.
3. **Let CI also run for PRs to any branch** (`ci.yml` `pull_request` without the `branches` filter, or with
   `types` including `edited`). Costs CI minutes on every stacked PR; a workflow change.
4. **A mechanism in `ci_wait`:** when a PR has no required checks registered, read its base and its runs and say
   "no CI run since the base moved: close and reopen" in place of a bare exit 2. Fails closed already (exit 2);
   this only makes the cause readable.

Recommendation: 1 for unattended runs, with 4 as the backstop. Not built: out of this run's scope.

## Updates

### 2026-12-14 -- filed on `chore/run-picks-2026-12-14`

Filed `open`, decision owner `user`. The reference's build order gained one sentence naming the step that was
missing (close and reopen after the base moves).

### 2026-12-20 -- `ci_wait`'s half built on `chore/run-loop-2026-12-19` (run `loop-2026-12-19`, unit `tools2`)

Part of option 4, as the run's brief asked: a PR whose base is not `main` now gets one line naming the base, e.g.
`ci-wait: PR #270's base is 'feat/unattended-run-method', not 'main': CI runs only on pull requests to 'main'
(.github/workflows/ci.yml), so no required check will report on it (item 224)`, and its own exit, **4**
(`EXIT_BASE_NOT_MAIN`, documented in the module docstring), with nothing watched and no protection read.
`run_queue.py` reads exit 4 as not green (`tests/test_run_queue.py::TestWaitForCi`). A drift test pins
`ci_wait.CI_BASE` to `ci.yml`'s `pull_request` filter. The workflow's triggers are not touched.

**Still open, for the owner:** the choice among options 1 to 3. **Not built:** the case seen on #270 itself, a PR
moved to `main` with no CI run since the move. That one still ends in exit 2, because `gh pr checks --required`
answers `no required checks reported on the '<branch>' branch`, which `_gh_checks` does not take as the "no checks
yet" state (it matches `no checks reported` only). Reading it as that state would make the wait run to the
30-minute deadline (exit 8) where it now stops after item 79's two retries (about 10 s); that trade is the rest of option 4 and was not made here.

### 2026-12-21 -- the close-out docs edit approved (branch `docs/run-a2-brief`)

The owner approved adding exit 4 to the close-out steps' list of `ci_wait` exits: `docs/dev/maintainer-lane.md:79` (step
4) and its verbatim copy `docs/dev/AGENT_HANDOFF_TEMPLATE.md:375-380`, which list 0, 3, 1, 8 and 2 and not 4 (handoff
`docs/dev/handoffs/run-loop-2026-12-19.md`, part 1, line 2). It is scheduled as unit `exit4docs` of run `a2-guards`
(brief `docs/dev/diagnosis/run-a2-guards.md`): the template is a gated surface, so the unit writes its consumer dossier
first, and `tests/test_close_out_copies_in_step.py` keeps the two copies identical. Exit 4 cannot reach the close-out flow
itself, whose pull request always targets `main`; the edit makes the list true for a stacked pull request.

**Still open, for the owner:** the choice among options 1 to 3, and the #270 case, as above. No status change.

### 2026-12-23 -- exit 4 added to the close-out steps (run `a2-guards`, unit `exit4docs`)

Step 4's list of `ci_wait` exits now names exit 4 in both copies, in the same words: "**4** a pull request whose base is not `main`, so no required check will ever report on it: not green, and nothing is watched" (`docs/dev/maintainer-lane.md:79`, `docs/dev/AGENT_HANDOFF_TEMPLATE.md:380-382`). Consumers were listed first (`docs/dev/blast-radius/run-a2-guards.md`, rows 34 to 43); no merged handoff is affected, because a handoff is checked against the template as it was at its own stamped commit. `tests/test_close_out_copies_in_step.py` and the template's other consumers' tests: 171 passed.

**Still open, for the owner:** the choice among options 1 to 3, and the #270 case, as above. No status change.
