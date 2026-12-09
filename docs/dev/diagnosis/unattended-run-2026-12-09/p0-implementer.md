# P0 `chore/board-closes`: implementer report

Branch `chore/board-closes`, cut from main `7f9fc66` (tip before this commit: `bb96c0e`). All commands run
2026-12-09 on this tree with `PYTHONUTF8=1`, output redirected to a file (no pipe), exit code printed after.
No paid call, no model call, no hook block met.

## Per item

| Item | Evidence run (exact command) | Result | Outcome |
|---|---|---|---|
| 130 | `python -m pytest tests/test_profile_edits_reach_context.py -q -p no:randomly` | 9 passed, EXIT=0 | closed |
| 131 | `python -m pytest tests/test_users_routes.py::TestCandidateRoster -q` | 8 passed, EXIT=0 | closed |
| 131 | `python -m pytest tests/ux/regression/test_20261208_pipeline_show_retired.py -q -m ux -rs` | 1 passed, EXIT=0 (Chromium present; ran, did not skip) | closed |
| 198 | `python -m pytest tests/test_wheel_install.py -q -rs` | 5 passed in 58 s, EXIT=0 (wheel build ran; none skipped) | closed |
| 195 | `python -m pytest "tests/test_hardening.py::TestComputeClaimsReport" "tests/test_eval_runner.py::TestClaimsReportInPayload" -q` | 50 passed, EXIT=0 | closed |
| 179 | `python -m pytest "tests/test_eval_runner.py::TestRunSuite::test_run_suite_default_out_dir_follows_patched_results_dir" -q` | 1 passed, EXIT=0 | closed |
| 175 | `python -m pytest tests/test_call_provenance.py tests/test_judge_call_provenance.py tests/test_refinement_scope.py -q` | 41 passed, EXIT=0 | closed |
| 191 | `python -m pytest tests/test_golden_set.py::TestCommittedSuite tests/test_golden_facts.py -q` | 81 passed, EXIT=0 | closed |
| 191 | `python -m evals.golden_set check` | `golden_set: OK (96 cells)`, EXIT=0 | (same) |

Test ids were found from the item files, `git show --stat` of the named commits and the grep of the test
files; none was guessed. Notes:

- 130: `ad3cfbb` added `tests/test_profile_edits_reach_context.py` (red 7 of 9 at that commit, per the item);
  `210558c` is the code. The red-first claim is the item's, not re-observed here.
- 131: `9e86e2d` added the roster route tests; `17d1eb9` the UX test. The roster class has 8 tests; the three
  named in `verified_by` are the `include_retired` ones.
- 175: the two test files named in `docs/dev/diagnosis/llm-call-provenance.md` are the provenance pair. I
  added `tests/test_refinement_scope.py` (retry keeps `max_tokens`, gap 4) because that dossier cites it. The
  "mutation-checked" claim is the item's own; not re-checked.
- 179: `pytest_sessionfinish` exists at `tests/conftest.py:98`. Not re-proved against the old runner this
  session. It ran at the end of each pytest invocation above without failing the session.
- 191: the item has no test named in its own file; I chose `TestCommittedSuite` and `test_golden_facts.py`
  as the golden-set tests, plus the free `golden_set check`.
- The PR numbers in the resolutions (#188, #192, #204, #214, #215, #217, #218) come from `git log` subjects on
  this tree, not from `gh`.

## What changed

- Items 130, 131, 175, 179, 191, 195, 198: `status = "closed"`, `resolution`, `verified_by`, a dated
  `### 2026-12-09` entry at the top of `## Updates` stating the owner's decision and what is NOT covered
  (130: stale rows filed as item 201, Notes user doc not written, no live run; 191: four of 96 cells
  hand-read, no calibration run, rest in item 194; 175: D-2 and D-4 not filed). Stale one-line summaries
  were rewritten (frontmatter is mutable); 130 and 131 also gained their fix branch in `branches` and a
  dossier in `refs`.
- New item `docs/dev/work/items/0201-repair-profile-rows-stale-before-item-130.md` (next free id; 0200 was the
  highest): open, `decision_owner = "user"`, points at item 130 and `docs/dev/diagnosis/profile-edits-reach-ai.md`,
  no design.
- `docs/dev/work/BOARD.md` regenerated with `python -m scripts.work_items board --write` (EXIT=0).
- No other item edited. Item 10's `depends_on = [191]` is untouched (it is sequencing, not a closure gate).
- `CHANGELOG.md` not touched: the previous pure close PR (#202, `77decd4`) did not touch it, and closes are
  logged there only as an "Also" line beside a code change.
- No Python touched, so `ruff` was not run.

## Board header

- Before: `**Open 32 / 10 ceiling -- OVER** | Blocked 4 | Deferred 9 | Watching 46 | Epics 7 | Closed 96`
- After: `**Open 26 / 10 ceiling -- OVER** | Blocked 4 | Deferred 9 | Watching 46 | Epics 7 | Closed 103`
- Open dropped by 7 closed and rose by 1 filed (32 - 7 + 1 = 26); Closed rose by 7.

## Checks

- `python -m scripts.work_items check`: first run FAILED on one defect of mine (item 179's new summary was
  124 characters, cap 120), fixed; the next FAILED with `BOARD.md is stale` (expected before regeneration);
  after `board --write`: `work_items: OK (201 files)`, EXIT=0.
- `python -m pytest tests/test_work_items.py tests/test_work_items_closure_bar.py -q`: 81 passed, 1 skipped
  (`tests/test_work_items.py:882`, "no active BOARD_DEFERRAL.md marker"), EXIT=0.
- The full gate was NOT run here (that is the orchestrator's step 6).

## Surprising / worth a look

- A slip of mine, corrected before any check: while editing item 198 I first wrote a stray placeholder key
  into its frontmatter and replaced it in the next edit; the file as committed has no such key.
- Item 195's `## Updates` is ordered oddly (the 2026-10-31 entry is first); the new entry sits above it, in
  line with the other items' newest-first habit.
- The board is still OVER the 10-open ceiling (26); advisory only.
- Item 198's "Done means" names a CI job; whether it has run green on `main` was not checked here.
