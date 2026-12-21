# Run loop-2026-12-19, unit tools2

Branch `chore/run-loop-2026-12-19`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-19.md`.

## Facts observed (written as found, at `be4c2b5b`)

- **Item 79 holds.** `scripts/ci_wait.py:414-418` (`_gh_checks`): an empty stdout that is not `gh`'s "no checks
  reported" raises `RuntimeError` at once, no retry. The same holds for the base read and the protection read
  (`_protected_contexts`, `:429-449`), the run-log read (`_scan_run`, `:460-468`, exit 2 "rerun scan incomplete")
  and the failed-step log read (`_report_failures`, `:536-539`). No stream is reconfigured anywhere in the module;
  the comment at `:132` names a `_safe_print` that does not exist (`grep -n _safe_print scripts/ci_wait.py`: that
  comment only).
- **Item 224 holds.** `.github/workflows/ci.yml:3-7`: `push` and `pull_request`, each `branches: [main]`.
  `_protected_contexts` resolved any base and went on; nothing in the module compares the base to `main`.
- **Consumers of `ci_wait`'s output and exits** (grep `ci_wait\|ci-wait` over `scripts/` and `tests/`, and
  `wrapper error` over the docs): `scripts/run_queue.py:105` (`_CI_VERDICT`, the last line),
  `:585-590` (`ci_green`: `code == 0`), `:653-668` (`wait_for_ci`: exit 0 green, any other 1);
  `scripts/flake_rates.py:142` imports `PredrainScan, scan_predrain, scan_reruns` (not touched);
  `tests/test_run_queue.py`, `tests/test_run_loop.py` (fixed strings); docs that list the exits:
  `docs/dev/maintainer-lane.md:79` (step 4), its verbatim copy `docs/dev/AGENT_HANDOFF_TEMPLATE.md:380` (a gated
  surface, `scripts/enforcement/blast_radius.py:117`; `tests/test_close_out_copies_in_step.py` ties the two), and
  `docs/dev/run-unit-orientation.md:112`. Handoffs under `docs/dev/handoffs/` quote the list (records). `ci_wait.py`
  is not in the gated-surface registry (`grep -n ci_wait scripts/enforcement/blast_radius.py`: nothing).
  `scripts/wiki_relevance.py:136` lists it as wiki-relevant.

## Red first

Tests written before any code change; `python -m pytest tests/test_ci_wait.py -q -p no:randomly` at `be4c2b5b`:
`9 failed, 44 passed`. Failure lines:

- `TestGhReadRetries::test_one_passing_fault_does_not_end_the_wait[checks|base|protection|run-log]`:
  `AssertionError: assert 2 == 0`, after e.g. `ci-wait: RuntimeError: could not read branch protection for
  `main` (Post "https://api.github.com/graphql": tls: failed to verify certificate: ...)`.
- `test_a_fault_that_persists_is_still_an_error_after_the_bound`: `assert 1 > 1` (no retry bound exists).
- `TestConsoleSafePrints::test_a_log_tail_the_console_cannot_encode_still_reports_the_failure`: the output
  (a cp1252, `errors="strict"` stdout) ends `ci-wait: ERROR (exit 2)`, where a failing check is exit 1.
- `TestNonMainBase::test_a_stacked_pr_is_named_in_one_line_with_its_own_exit`: a PR based on
  `feat/unattended-run-method` ran the whole watch and ended `ci-wait: GREEN (exit 0)` (the fake answers the
  protection read for any base; the real one 404s, which is exit 2).
- `test_the_new_exit_is_documented_in_the_docstring`, `test_the_base_ci_wait_expects_is_the_one_the_workflow_runs_on`:
  no exit-4 row, no `CI_BASE`.

## What was done

- **Item 79** (`scripts/ci_wait.py`): `_gh_read` tries each read-only `gh` call (checks, base, protection, run
  log, failed-step log) `_GH_READ_ATTEMPTS = 3` times, `_GH_RETRY_PAUSE_S = 5` s apart, one printed line per retry,
  paused through the `_sleep` seam. A clean read is one call, as before; the worst case adds 10 s per read to a
  run that would have ended in exit 2. `main` sets stdout and stderr to UTF-8 with `errors="replace"` (the
  `run_queue.py` precedent). The stale `_safe_print` comment now names that setup. Item 79 closed on
  `TestGhReadRetries` and `TestConsoleSafePrints`; its third candidate direction (exit 2 saying whether a verdict
  was known) is not built, said on the item.
- **Item 224**: `_pr_base` is read first; a base other than `CI_BASE = "main"` prints one line naming it and
  returns `EXIT_BASE_NOT_MAIN = 4` (label `NOT GREEN - base is not main`), with no watch and no protection read.
  Exit 4 is in the docstring's table. The last line keeps its shape, now built by `verdict_line`;
  `tests/test_run_queue.py::TestWaitForCi::test_every_real_ci_wait_verdict_parses_and_only_exit_0_is_green`
  feeds every real verdict line through `run_queue`'s `_CI_VERDICT` and `wait_for_ci`. A drift test pins `CI_BASE`
  to `ci.yml`'s `pull_request` filter (read with `yaml`). Workflow triggers not touched. Item 224 stays `open`
  with an Updates entry.
- `docs/dev/run-unit-orientation.md` §5 step 3.4 lists exit 4 with the exits that park.
- After the change: `python -m pytest tests/test_ci_wait.py tests/test_run_queue.py tests/test_flake_rates.py
  tests/test_run_loop.py -q -p no:randomly`: `249 passed`; `python -m ruff check` clean; `python -m mypy .`:
  `Success: no issues found in 506 source files`; `work_items check`: `OK (244 files)` after `board --write`.

## Deferred, with the reason

- `docs/dev/maintainer-lane.md:79` and its verbatim copy `docs/dev/AGENT_HANDOFF_TEMPLATE.md:380` list exits 0,
  3, 1, 8, 2 and not 4. The template is a gated surface and `tests/test_close_out_copies_in_step.py` ties the two,
  and the template is what `closeout` writes its handoff from tonight; changing it mid-run is not this unit's.
  Exit 4 cannot reach the close-out flow, whose PR is always to `main`. For the owner.
- `scripts/ci_wait.py` is wiki-relevant (`scripts/wiki_relevance.py:136`): for `closeout`'s wiki pass.
- The #270 case (base already moved to `main`, no run since): still exit 2, now after two retries; the reason is on
  item 224's new Updates entry.

## Stops and refusals

- `block-long-bash-command` refused the first command that appended the tests through a heredoc (7,707 characters
  against the 7,162 budget). Not a stop: the hook's own way through, the Edit tool, was used.
- The item-87 witness paused the first Edit, once; re-run as designed.

## Not seen

- No real `gh` run: every behaviour above is against faked `gh`. The message for a stacked PR was never printed by
  a live PR: `gh pr list --state open --json number,baseRefName` lists 20 open PRs, every one with base
  `main`. The retry was never met by a real TLS fault.
- Whether `gh` answers anything else when empty (`no required checks reported` is the only other wording on record,
  item 224) was not looked up.

## Fast gate

Free memory at the gate's start: 2.92 GB (`Win32_OperatingSystem.FreePhysicalMemory`, read just
before the commit). The result lines are on the card (nothing is committed after a fast gate).
