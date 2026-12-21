# Run loop-2026-12-19, unit limits

Branch `chore/run-loop-2026-12-19`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-19.md`.

## Facts observed (written as found)

### Item 48: the browser job's durations

`gh run list --workflow ci.yml --limit 30`, then `gh api repos/{owner}/{repo}/actions/runs/<id>/jobs` per run, job
`UX / a11y / PDF (Playwright, py3.12)`, `completed_at - started_at`, read 2026-12-20 (a scratch script outside the
repo):

```
n=30 min=6.2 median=7.0 max=9.6   (minutes; runs 49748864689 .. 50720217707, 2026-12-16 .. 2026-12-21, all success)
```

The slowest of the 30 was run `50155389517` (9.6 min). The item's own outlier, PR #102 (2026-08-05), was 14m49s and
green. Chosen: `timeout-minutes: 30`, about four times the median and twice the slowest green run on record, so the
outlier the item was filed for would still pass. GitHub's default for a job is 360 minutes.

### The merge guard's sixth over-block (handoff `run-loop-2026-12-18.md` lines 7 and 47)

A scratch probe called `targets_main(command, cwd)` from `scripts/enforcement/guards/block_merge_to_main.py` at
`80730320`, with cwd the repo root on `chore/run-loop-2026-12-19`; `feat/x` is not `main`:

```
allow  cd C:/Dev/sartor && git merge feat/x
BLOCK  cd C:/PROGRA~1 && git merge feat/x
BLOCK  cd ~/src && git merge feat/x
BLOCK  cd ./dir* && git merge feat/x
BLOCK  git -C C:/PROGRA~1 merge feat/x
allow  git merge feat/x
```

The mechanism, read: `_resolve` (`block_merge_to_main.py:235-245`) returns `None` for a target matching
`_UNREADABLE_RE` (`:179`: `$`, backtick, `*`, `?`, `~`, `@{`), and `_lands_on_main` (`:306-308`) treats an unknown
directory as main.

**Met live in this unit:** a Bash heredoc appending the probe's output above to this file was refused by
`block-merge-to-main` (the heredoc's text holds those `cd C:/PROGRA~1 && git merge feat/x` lines). Not bypassed; this
file was written with the Edit tool instead.

### A different over-block, not the sixth and not accepted: a heredoc that no shell runs

That refusal was not the sixth over-block. A second scratch probe, same function and tree, on heredocs fed to `cat`
(text written to a file, never run):

```
allow  cat, merge line only
BLOCK  cat, plain cd then merge
BLOCK  cat, ~ cd then merge
BLOCK  cat, prose cd line, later merge line
BLOCK  bash, ~ cd then merge
```

So the guard judges a heredoc body whatever command reads it, and the word `cd` on any line before a `git merge`
line blocks, even in prose ("we cd into it"). `docs/dev/tooling.md`'s two heredoc bullets name only "a heredoc fed to
a shell". The owner has not accepted this case. **Not acted on in this unit** (the guard is not this unit's to edit;
documenting it as accepted would be a pick nobody made). Carried in the card for `closeout` to put to the owner.
Way round meanwhile: write such text with the Edit or Write tool.

### Items 67, 70, 73: where each limit is written, re-read at `80730320`

- **67.** `docs/dev/architecture.md:56`, `:110`, `:218` and `:927` already say the legacy fallback is reached only
  by a direct `POST /api/generate`. **No "user-facing API notes" exist:** `docs/user/` holds `coaching`, `install`,
  `iterating`, `README`, `templates`, `walkthrough`, `walkthrough-example`, and none names `/api/` (grep, no match).
  The brief's place is the nearest one a direct caller reads: the two route docstrings,
  `blueprints/generation.py:1122` (`run_generation`) and `:1477` (`run_generation_stream`), neither of which says it.
  `docs/user/walkthrough.md:391` ("no AI call") is true for the UI path, which is what it describes; not edited.
- **70.** Written: `tests/test_ux_stub_coverage.py:67-69`, the walker's docstring. The "not exploitable today" claim
  re-checked: `grep -rnE "^\s*import web_infra|web_infra\._get_client|import web_infra as" --include=*.py blueprints/
  app.py` exits 1 (no match); 15 blueprint files use `from web_infra import`.
- **73.** **The item's count no longer holds.** It says the click journey into the detail modal "rests on exactly
  one test". A second test now clicks a Pipeline row into it: `tests/ux/regression/test_20261208_pipeline_show_retired.py:58-60`
  (`retired.click()`, then waits for `PriorApps.MODAL`, `#appDetailModal`). That one opens a retired row only. The
  roster test still exists (`test_20260707_recruiter_roster_pipeline.py:111`). The limit is not written where a reader
  of the driver meets it: `ui_pages/prior_apps.py:27` reads "Open an application's detail modal directly, by id.", and
  `resume_application`'s docstring (`:46`) and `tests/ux/flows/test_output_surface_seeded.py:5-6` still describe a
  click that no longer happens (the item's own option (c)).

### Items 81, 83, 221, re-read at `80730320`

- **81.** **Narrower than filed.** The coverage ledger gives a deletion a second way out of the figure, a record with
  `blob: null`: `tests/test_wiki_freshness_gate.py:251-263` (`test_deletion_record_covers_absent_path`), passed on
  2026-12-20 (`-k "deletion or delete"`, 1 passed). Without a record a deletion still counts, as filed. The item's ref
  `scripts/wiki_freshness.py:105-110` is stale; `drift_count` is at `:253`, and its docstring did not say this.
- **83.** The waiting half now has a script on the headless loop (`run_queue.py wait-gate`); the launch is still
  prose. `docs/dev/n1-baseline-pipeline.md:206-208` called item 83 "the future consolidation, not yet built".
- **221.** The rule is in `docs/dev/unattended-runs.md`, "When the harness stops a gate for low memory", but the page
  did not say it is unenforced, nor that the owner accepted that.

## What was done

All seven items closed with a `closure_exception` quoting the owner's round 2 pick, "Accept as a limit", from the
program doc ("Round 2 picks, 2026-12-18", "Limits, one by one"), and the round 1 card `a1-b-limits` ("Show me each
first"). **The round 2 cards' ids are not printed in the program doc** (its only `a2-*` ids are `a2-105`, `a2-16`,
`a2-199`, `a2-227`, `a2-calib`, `a2-judge`, `a2-subscription`, `a2-tabhelp`, `a2-testers`), so each exception says
so instead of guessing one. Each item has a dated `## Updates` entry.

| Item | Where the limit is now written | Kind of edit |
|---|---|---|
| 48 | `.github/workflows/ci.yml`, job `ux`: `timeout-minutes: 30` with its reason; `tests/test_ci_workflow_timeouts.py` (also the item's `verified_by`) | config + new test |
| 67 | `blueprints/generation.py`, docstrings of `run_generation` and `run_generation_stream`; `docs/dev/architecture.md:927` "watching" now "accepted as a limit" | docstring, doc |
| 70 | already in `tests/test_ux_stub_coverage.py:67-69` | none |
| 73 | `ui_pages/prior_apps.py` (`open_detail`, `resume_application`); `tests/ux/flows/test_output_surface_seeded.py` module docstring | docstrings |
| 81 | `scripts/wiki_freshness.py`, `drift_count` docstring | docstring |
| 83 | `docs/dev/n1-baseline-pipeline.md:206-210` | doc |
| 221 | `docs/dev/unattended-runs.md`, a closing "Unenforced, and accepted as a limit" paragraph | doc |

The merge guard's sixth over-block is a sixth bullet in `docs/dev/tooling.md`, "What `block-merge-to-main` refuses that
is harmless", with the intro now saying six, the first five accepted 2026-12-11, the sixth 2026-12-18. The guard is not
edited.

`work_items check`: OK (237 files). `board --write`: `Open 9 / 10 ceiling | Blocked 14 | Deferred 13 | Watching 39 |
Epics 7 | Closed 146`. `python -m ruff check` and `ruff format --check` on the five Python files, and `python -m mypy .`
(506 files), clean.

### Red first (item 48, the one behaviour change)

Before the `ci.yml` edit, `python -m pytest tests/test_ci_workflow_timeouts.py`: 2 failed,

```
E   AssertionError: the ux job has no timeout-minutes; a hung run would hold the runner for GitHub's 360-minute default (item 48)
```

After it, 2 passed. Mutation, on copies of `ci.yml` pointed to by the test module in memory: `timeout-minutes: 10` and
`360` each fail the bounds test; the real file passes.

The other code-file edits are docstrings only and change no behaviour, so no test can fail first for them; said here,
as the brief's red-first rule asks of code changes. The `closes` unit did the same for its comment fix.

## Gate

Free memory just before the fast gate: 3.33 GB (`scripts.gate._available_memory_gb`). The gate's result lines go in
the card, not here (this entry is committed before the gate).

## Stops and refusals

- The item-87 witness paused the first Write once; re-run, as designed.
- `block-merge-to-main` refused one Bash heredoc that appended the probe output to this file (above). Not bypassed;
  written with the Edit tool. It was the seventh case above, not the sixth.

## Not acted on, and why

- **The seventh over-block** (a heredoc fed to `cat` is judged; `cd` in its text before a `git merge` line blocks):
  not accepted by anyone, so not documented as accepted and not fixed (the guard is not this unit's). For `closeout`
  to put to the owner.
- `docs/dev/tooling.md`'s first bullet lists `cd` among "something that can move" that makes the place unknown. The
  first probe shows a `cd` to a plain path is followed and allowed. The bullet reads as broader than the guard is;
  left as it is, since the owner accepted that bullet's wording on 2026-12-11. For `closeout` to note.
- `docs/dev/n1-baseline-pipeline.md` says never to launch a gate with the harness's `run_in_background`;
  `docs/dev/run-unit-orientation.md` §4 says to "start the gate in the background" and names no method. Not
  reconciled here (neither page is this unit's to rewrite).

## Not seen

- A CI run with the new `timeout-minutes`: nothing is pushed in this run until `closeout`. Whether GitHub accepts the
  key is not observed (it is a standard job key; the YAML parses).
- The UX tier, which would exercise the edited `ui_pages/prior_apps.py` and `test_output_surface_seeded.py`
  docstrings: not run (the fast gate skips it; the edits are docstrings).
- The decisions page: not read, per the brief.
