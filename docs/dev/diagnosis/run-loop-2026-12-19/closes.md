# Run loop-2026-12-19, unit closes

Branch `chore/run-loop-2026-12-19`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-19.md`.

The owner's pick, quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md` (line 245): `a1-b-fixed`
"Close all". Items 2, 46, 56, 60, 65, 85, 139, 218.

Method for every item: re-read the evidence at HEAD (`223050db`), then mutate the fix in memory (a scratch script
outside the repo that patches the module the test itself imports) and run the named test, so the `verified_by` is a
test seen red without the fix, not one assumed to be.

## Per item

### Item 2 (wordmark exclusions)

- Evidence holds: `scripts/doc_lints.py:77` `_WORDMARK_EXCLUDE_PREFIXES = ("docs/wiki/", "docs/dev/reviews/")`,
  used at `:206`.
- `tests/test_doc_lints.py::test_5_4_wordmark_skips_excluded_paths`, mutated: prefixes `()` -> `FAIL
  AssertionError`; `("docs/dev/reviews/",)` (wiki dropped) -> `FAIL AssertionError`; `("docs/wiki/",)` (reviews
  dropped) -> `PASS`. The reviews folder is excluded twice: `docs/dev/reviews/` is also in
  `scripts/doc_registry.py:36` `RECORD_PREFIXES`, and `lint_wordmark` skips `is_record` paths first. So the test
  guards the invariant (neither folder is linted), not that one constant.
- A first mutation patched `scripts.doc_lints`, while the test imports `doc_lints` (a second module object, via
  its `sys.path` insert); it passed every arm. Patching `tests.test_doc_lints.dl` is the faithful mutation.
- What the close does not claim: the ~107-file sweep itself is not done; it stays opportunistic, as the item
  always said.

### Item 46 (torn-read control arm)

- The item's own closing bar (its 2026-12-12 entry): "the py3.13 leg green on this test over enough CI runs".
- The fix `1cec6823` reached `main` in `31edcefd` (#248), 2026-12-12T10:43:23Z (`git log origin/main
  --first-parent` with `merge-base --is-ancestor`).
- `gh run list --workflow ci.yml --created '>=2026-12-12' --limit 200`: 138 runs; 116 created after #248 merged,
  of which 107 `success` on attempt 1, 4 `cancelled`, 5 `failure`. The `quality` pytest is single-attempt (the item's
  own note on `--reruns`), so each green run ran this test once and passed.
- The 5 post-merge failures (`50155389517`, `49872586720`, `49872559032`, `49715151177`, `49702839782`):
  `gh run view <id> --log-failed`, `grep -c test_reader_never_observes` = 0 in each; they are mypy failures (e.g.
  `49872559032`: `scripts/enforcement/adapters/claude_hook.py:84: error: Returning Any ...`). The two earlier
  failures, `48904107609` (7 hits, `FAILED tests/test_hardening.py::TestWriteContextAtomic::test_reader_never_observes_a_partial_file`)
  and `48928429342` (#246), are both before #248.
- Mutation, Windows, Python 3.13: the test as shipped `PASS`; with the subject's `write_context_atomic` swapped for
  a plain `write_text`: `FAIL write_context_atomic exposed a partial file: ['Expecting value: line 1 column 1
  (char 0)', ...`.
- Not seen: whether every one of the 107 runs was on a tree holding the fix (a stale branch could predate it); the
  subject arm's power on a fast Linux runner (the test's own docstring says unmeasured).

### Item 56 (plan retirement half-completes)

- Evidence holds: `scripts/enforcement/plan_gate.py:239` `_unlink(state.marker, state.current, state.stamp)  #
  kill-safe: fail closed from here on`, before the archive loop's `archive_dir.mkdir` (`:257`). The shell
  reconciler the item names (`hooks/lib/retire-approved-plan.sh`) is gone; the Python gate replaced it.
- `tests/test_plan_approval_scoping.py::TestStaleStampAndKilledRetire::test_killed_retire_never_leaves_a_live_marker`
  kills the retire at `shutil.move`. Mutation by a scratch pytest plugin setting `plan_gate._unlink` to a no-op
  (the same state as removing the pointers after the move): `MUT56=0` -> `1 passed in 47.39s`; `MUT56=1` ->
  `E AssertionError: a hook killed mid-retire must never leave a live marker behind` (`:905`).
- Residual, stated: the item's cost (b), an empty archive dir per interrupted attempt, can still happen (a kill
  between `mkdir` and `move` leaves the dir). Cost (a), the stale approval staying live, cannot: the pointers are
  gone first. The item's two candidate mechanisms (sibling kill, timeout) were never discriminated; both end in a
  kill mid-retire, which is what the test injects.

### Item 60 (corpus count vs retired cards)

- Evidence holds: `static/app.js:4224-4228`, `_corpusLiveCountText()` appends `` ` · ${retired} retired` ``.
- `tests/ux/regression/test_20261209_corpus_count_retired.py`: run now, `5 passed in 54.38s`. Its red without the
  fix is on record, not re-made here: `docs/dev/diagnosis/corpus-count-retired.md:24` (`2 failed, 3 passed in
  68.38s` on the pre-fix HEAD) and `:28` (`AssertionError: Locator expected to have text '0 experiences · 2
  retired'`). No mutation of `static/app.js` was run (it would need a second worktree for one JS line; the record
  already shows the test red without the fix).
- Left as the item records them, for the owner (copy decisions, not this item): the unticked retired-only hint,
  and the onboarding banner beside "0 experiences · N retired" (the item's 2026-12-10 entry).

### Item 65 (freshness counter measures commit distance)

- Evidence holds: `scripts/wiki_freshness.py` docstring, "What the figure counts (item 98 option 1, the coverage
  ledger)": a scoped pass appends to `docs/wiki/coverage.jsonl`, and the figure is relevant paths since the anchor
  minus those a record inspected at their current content (`_cover`, `:237-250`). That is this item's option 1,
  built under item 98; the CLI prints `N relevant / M covered / K un-inspected`, which also answers option 3's
  "say so in the gate's own output".
- `tests/test_wiki_freshness_gate.py::TestCoverageLedger::test_recorded_path_is_covered`. Mutation by a scratch
  plugin replacing `wiki_freshness._cover` with one that covers nothing (commit distance again): `MUT65=0` -> `1
  passed in 2.57s`; `MUT65=1` -> `E assert (3, 0, 3) == (3, 2, 1)`.

### Item 85 (PreCompact `trigger` always `unknown`)

- Evidence holds. A scratch script over every `"event": "compacted"` row in `docs/dev/ledger/*.jsonl`:
  `Counter({'unknown': 134, 'auto': 38})`, `auto` in 23 files, first `auto` `2026-10-10T22:40:23Z`, last `unknown`
  `2026-10-04T21:21:17Z`. No `manual` row exists, so the manual path is seen only in the test.
- The stale comment was `scripts/enforcement/adapters/claude_context_hook.py:208-217` ("KNOWN GAP ... `trigger` also
  reads "unknown" in all 52 historical rows"). Rewritten to the observation, comment only; `python -m ruff check`
  and `format --check` clean.
- Cause, not established and not claimed: `git log -S'payload.get("trigger"'` shows the line unchanged since
  `1524ad75` (2026-08-05). Between the last `unknown` and the first `auto`, the hooks went Python-direct
  (`0fd590f8`, 2026-10-07), dropping the shell wrapper. Whether that or a harness change supplied the key was not
  seen; the comment says so.
- No red-first test: a comment change has no behaviour to make red. `verified_by` is the round-trip test
  `tests/test_c12_disclosure_gate.py` (`:156-168`, `trigger: "auto"` comes through) plus the 23 ledger files, which
  are the observation the item asked for (a live payload carrying the key).

### Item 139 (capture leaves demo state behind)

- Evidence holds: `scripts/capture_screenshots.py:706-709`, `try: _run_capture(args)` / `finally: problems =
  cleanup(snapshot, keep_user=args.keep_user)`. The DB half (rows never removed) is answered by the snapshot design
  (the item's 2026-12-09 round 2 entry: a run deletes only what it created, and refuses on pre-existing state).
- `tests/test_capture_cleanup.py::TestCreatedStateIsRemoved::test_failure_removes_everything_created_and_the_body_error_escapes`.
  Mutation by a scratch plugin that re-executes the module with the `try/finally` replaced by the pre-fix sequence
  (cleanup only after success): `MUT139=0` -> `5 passed in 3.34s`; `MUT139=1` -> `FAILED ...[exception]`, `FAILED
  ...[keyboard-interrupt]`, `2 failed, 3 passed in 4.46s`.
- Not seen, as the item already says: a real capture run (needs paid calls; none made). The open limits the item
  lists (a killed process, WAL sidecar, symlinks, a second Ctrl-C) stay as written there.
- The item's `refs` line numbers had drifted (`:408`, `:536`; the 2026-12-15 entry says so); corrected on closing.

### Item 218 (no docker entry in dependabot.yml)

- Evidence holds: `.github/dependabot.yml:82` `- package-ecosystem: "docker"`, weekly, with the `python`
  minor/major ignore.
- Newly seen, which the item's 2026-12-15 entry listed as not seen (Dependabot's own parse of the entry): `gh pr
  view 280`: `chore(deps): bump python from `eb43ff1` to `168d3a5``, author `app/dependabot`, head
  `dependabot/docker/python-168d3a5`, created 2026-12-16T04:02:41Z, `OPEN`. A digest refresh on the 3.13 line, as
  the entry intends. Not merged here (the run's limits: no Dependabot merge).
- `tests/test_dependabot_config.py`. Mutation by a scratch plugin pointing the test's `CONFIG` at a copy with the
  docker entry removed: `MUT218=0` -> `4 passed in 1.62s`; `MUT218=1` -> `FAILED
  ...::test_every_dockerfile_directory_has_a_weekly_docker_entry`, `FAILED
  ...::test_docker_entry_holds_the_python_version_line`, `2 failed, 2 passed`.
- Still not seen: an image built from a bumped base; no PR check builds it (`docker.yml` runs on tags and by hand;
  item 171's question).

## What was done

- All eight items held on re-reading; all eight closed (`watching` -> `closed`), each with `verified_by`, a
  `resolution`, this branch in `branches`, and a closing `## Updates` entry quoting `a1-b-fixed`. Items 56, 65 and
  218 are `decision_owner = "user"`; each entry says it is closed on the owner's pick. Refs corrected on 85 and 139;
  `plan_gate.py:239` added to 56's.
- One code-file edit, comment only: `scripts/enforcement/adapters/claude_context_hook.py:208-213` (item 85). It
  shifts that file's lines after 213 up by 4; the only live cites past it are item 225's, which are pinned to
  `003aed45` and were left. The file is wiki-relevant; the `closeout` unit's wiki pass owns that check.
- `python -m scripts.work_items check`: `work_items: OK (237 files)`; `board --write`: header `Open 10 / 10 ceiling |
  Blocked 14 | Deferred 13 | Watching 45 | Epics 7 | Closed 139` (no item here was `open`, so Open is unchanged).
- The item files were written by a scratch script outside the repo (`close_items.py`, LF endings, asserts on every
  anchor); the mutation plugins too. Nothing in the repo was mutated.

## Gate

Free memory at the fast gate's start: 3.20 GB of 15.73 GB (`Win32_OperatingSystem.FreePhysicalMemory`). The gate's
result lines go in the card (the entry is committed before the gate).

## Stops and refusals

The item-87 witness paused the first Write once; re-run, as designed. No other refusal.

## Not seen

- Item 60's red was not re-made (record cited). Item 85 has no red-first test (comment only).
- A real capture run (139), a bumped image built (218), the subject arm's power on Linux (46).
- The UX tier beyond item 60's one file: the fast gate skips it.
