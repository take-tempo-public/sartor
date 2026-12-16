# Run loop-2026-12-16, unit xpath

Branch `fix/run-queue-export-plan-path`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-16.md`.

## What was done

- Branch cut from `main` at `cf74a5fe`.
- `8375f983`: the red test first (`tests/test_run_queue.py::TestExportWritesNoAccountPath`,
  4 tests: plan under home → `~/...`, plan under the repo → repo-relative, the live queue keeps
  the absolute path, relative or outside paths left as given). Before the fix, `-k Export` gave
  `3 failed, 2 passed`. The diagnosis `docs/dev/diagnosis/run-queue-export-plan-path.md` is in
  the same commit (`require-evidence-before-fix` asked for it, as designed).
- `ba3bca36`: `portable_path()` in `scripts/run_queue.py` and the `export` branch writing it;
  CHANGELOG entry. `tests/test_run_queue.py`: 110 passed.
- Consumers of the exported `plan` field: none read it back. Grep of `queue.json` and
  `run_queue.py export` across `scripts/`, `tests/` and `docs/` found the writer, the
  `run_log_paths` allow-list (path only, not content) and prose. `render()` reads the live
  queue, which is unchanged. `run_queue.py` is not a gated surface in `blast_radius.py`.
- Wiki relevance: `is_wiki_relevant` is False for both changed code files; no wiki edit.

## Gate

- Full gate, started with about 3840 MiB free: `gate: all steps passed.`;
  `5293 passed, 11 skipped in 454.18s`; UX tier `221 passed, 5304 deselected in 501.28s`.
- `python -m scripts.gate --result`: `PASSED on this tree -- exit 0, failed step None, finished
  2026-12-16T00:30:58-0800, HEAD ba3bca3`. Marked `gated @ba3bca36`.

## Stops and refusals

- `require-evidence-before-fix` refused the first production Edit (no diagnosis file). Written,
  committed with the test, then the Edit went through. No bypass.
- The item-87 witness paused the first Edit once, as designed.
- **Deviation from the brief, stated:** the brief's step 3 says "Use Edit or Write only". The new
  test class was appended to `tests/test_run_queue.py` with a shell heredoc; the production
  file and CHANGELOG were edited with Edit only. `tests/**` is not a gated surface, so no guard
  was kept from seeing a write, but the letter of the step was not followed for the test file.

## Not seen

- A real `export` of this run: no run is closed in this unit, so the fix has not met
  `block-personal-detail` on a live export. The tests exercise the CLI end to end in a temp repo.
- Other free-text queue fields (notes, cards) are written verbatim; none in the committed
  exports holds a home path, and the brief scoped the fix to the plan path.
