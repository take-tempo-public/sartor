```toml
schema = 1
id = 261
kind = "item"
title = "ci_wait can never exit 0 when an advisory job in a required run was cancelled before it got a runner"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-d1-correctness", "chore/run-f1-followups"]
refs = [
  "scripts/ci_wait.py",
  ".github/workflows/ci.yml",
  "docs/dev/diagnosis/run-d1-correctness/closeout.md",
  "docs/dev/work/items/0079-ci-wait-crashed-twice-on-wrapper-faults.md",
  "docs/dev/work/items/0224-stacked-prs-get-no-ci-until-reopened.md",
]
summary = "A cancelled advisory job with no log makes the run's log unreadable, so ci_wait exits 2 on a green PR."
resolution = "The rerun scan reads each required job's own log, and waits inside its deadline while the run is unfinished."
verified_by = [
  "tests/test_ci_wait.py",
]
```

Filed on 2026-12-28 on `chore/run-d1-correctness`, at the close-out of run `d1-correctness`, on the owner's pick
"Bundle into 4 items (Recommended)" (question dialog, 2026-12-28).

## Observed

PR #310 at `8bb894b1`, CI run `52340550858`:

- `python -m scripts.ci_wait 310`, run on 2026-12-28 after every job had finished, printed all 7 required contexts
  as `pass`, then:

  ```text
  ci-wait: scanning 3 run log(s) for absorbed reruns
  ci-wait: `gh run view` read failed (try 1 of 3): log not found: 161882478644 - trying again in 5 s
  ci-wait: `gh run view` read failed (try 2 of 3): log not found: 161882478644 - trying again in 5 s
  ci-wait: could not fetch log for run 52340550858: log not found: 161882478644
  ci-wait: rerun scan incomplete - refusing to report a clean green
  ci-wait: ERROR (exit 2)
  ```

- Job `161882478644` is `Starter: macOS`, an advisory job. `gh run view 52340550858 --json jobs` gives it
  `completed`, `cancelled`, started `2026-12-28T16:48:28Z`, completed `2026-12-28T17:03:29Z` (15 minutes).
  `gh api repos/take-tempo-public/sartor/actions/jobs/161882478644` gives `runner_name ""` and `steps []`: it never
  got a runner, so it has no log and never will.
- The run's closing unit met the earlier shape of the same thing: while that job was still queued, `ci_wait` gave up
  after its 3 tries and exited 2 (the `closeout` card, 2026-12-28T16:56:20Z).

So on this head `ci_wait` cannot exit 0 however long anyone waits, and the lane's rule is to merge only on exit 0.

## Inferred (not verified)

- `_scan_run` reads one log for the whole run, and `gh` refuses the whole read when any one job has none. Read from
  the output above, not from `gh`'s code.
- Why no macOS runner was given in 15 minutes is unknown. Whether 15 minutes is the job's own time limit or GitHub's
  was not read.

## What it means

It fails closed, which is right, but an unattended run's last unit cannot reach `green` on it, and the only ways
through are a person re-running the job or `--no-rerun-scan`, which gives up the retry evidence. It is the third
`ci_wait` ending in its own error on a pull request with no failed check (items 79 and 224).

## What would close it

The rerun scan reads the logs it needs job by job (the required jobs, and the UX tier's pre-drain report), so a job
with no log outside that set cannot block it; a required job with no log still refuses. With a test built from this
run's job list. While a non-required job is still queued, the wait should say so and keep waiting inside its deadline
instead of spending its 3 tries.

## Updates

### 2026-12-28 -- the way through taken for PR #310

The owner's pick for a repeat on the next CI run: "Re-run that job once, then stop (Recommended)". What happened on
that later CI run is in the comments of PR #310, because a commit recording it would start CI again.

### 2026-12-28 -- closed on `chore/run-f1-followups` (run `f1-followups`, unit `ciwait261`)

Both halves are built. The scan reads the log of each required check's own job, so an advisory job with no log is never
asked for. A required check with no job id, or whose job has no log, still ends in exit 2 and is named. While `gh` says the
run is still in progress, the scan says so and tries again inside the deadline, then exits 8. The first inferred line above
is confirmed: `gh` 2.96.0 refuses the whole read. It also refuses a finished job's log until the whole run has finished,
which is why the wait is needed. Evidence: `docs/dev/diagnosis/run-f1-followups/ciwait261.md`.
