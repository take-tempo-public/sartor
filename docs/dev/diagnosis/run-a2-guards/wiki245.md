# Run a2-guards, unit wiki245

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md` (unit 7): a test on the
reminder's text first (it says "un-inspected" and names `python scripts/wiki_freshness.py record`), then the wording,
reusing `CLEAR_HINT`; keep `_TYPED_FIGURES`; item 245 `blocked` until the unit starts, back to `blocked` or closed
before unit 8.

## Facts observed (2026-12-22, session `8ac950d2`)

- **Status at the start:** item 245 `blocked` to `open` (`blocked_on` removed, this branch added), board regenerated;
  Open went from 7 to 8, under the ceiling of 10.
- **Gated surfaces:** none. `grep -n "wiki_reminder\|wiki_freshness" scripts/enforcement/blast_radius.py` has no match.
  `scripts/wiki_freshness.py` is read, not edited.
- **The text before** (`scripts/enforcement/adapters/wiki_reminder_hook.py:57-66` at `626b505a`), from the red run:
  `wiki may be stale: 1 file(s) changed since the last ingest (ae65cbaf). Consider /wiki-ingest; /wiki-lint for the
  drift report.` The figure is `drift_count`, the un-inspected count (`scripts/wiki_freshness.py:265-268`).
- **Where the old phrase lives:** `grep -rn "file(s) changed since the last ingest\|wiki may be stale"` over code and
  live docs: the hook's two lines, `tests/test_hook_witnesses.py:90`, the `_TYPED_FIGURES` comment
  (`wiki_freshness.py:379`) and a typed-figure fixture (`tests/test_wiki_freshness_gate.py:722`), plus records
  (`docs/wiki/log.md`, an archived design doc, the CHANGELOG), which are not edited. No live doc restates the
  reminder's wording (`docs/dev/tooling.md:50` and `CLAUDE.md` say only that it nudges).

## Red first, then the wording

- **Red** (`tests/test_hook_witnesses.py` before the change): `4 failed, 13 passed`.
  `test_the_figure_is_named_for_what_it_counts`, `test_it_names_the_scoped_pass_in_the_guards_own_words[1]` and
  `[10]`, `test_escalates_at_the_threshold`. One failure line: `AssertionError: assert 'python
  scripts/wiki_freshness.py record' in 'wiki may be stale: 1 file(s) changed since the last ingest (ae65cbaf).
  Consider /wiki-ingest; /wiki-lint for the drift report.'`
- **The change:** one sentence shape for both sizes: `wiki may be stale: N un-inspected wiki-relevant file(s) since
  the last full ingest (<sha8>)`, then `, large enough to run the loop` at or above `THRESHOLD`, then `CLEAR_HINT`
  (the sentence the merge guard and the CLI share) and the `/wiki-lint` pointer. `CLEAR_HINT` is imported inside the
  function with the other two names, so a Bash call that is not a commit still pays no `wiki_freshness` import.
- **After:** `tests/test_hook_witnesses.py` and `tests/test_wiki_freshness_gate.py`: `88 passed`. `ruff`, `mypy`
  clean.
- **`_TYPED_FIGURES` kept, and tested:** `test_a_pasted_nudge_is_still_a_typed_figure` holds both the old shape and
  the new text to `_is_typed_figure` (the new one matches the existing `\d+ un-inspected` pattern), so a pasted
  nudge of either shape stays refused in a handoff. `wiki_freshness.py` is unchanged.
- **Live, this repo:** the hook on a `git commit` payload printed `wiki may be stale: 40 un-inspected wiki-relevant
  file(s) since the last full ingest (63cad259), large enough to run the loop. To clear it: run a scoped
  /wiki-self-update ... python scripts/wiki_freshness.py record ...`, exit 0. `python scripts/wiki_freshness.py` at
  the same moment: `64 relevant / 24 covered / 40 un-inspected`. The two figures agree.

## Item 245

Closed in this unit (the item's `decision_owner` is `agent`; the plan requires it closed or back to `blocked` before
unit 8). `verified_by`: the two tests that fail on the old wording.

## Seen, not fixed here: the reminder misses `git -C <dir> commit`

`wiki_reminder_hook.py:38` is `_COMMIT = re.compile(r"\bgit\s+commit\b")`. The hook on `git -C . commit -m x` printed
nothing (exit 0); on `git commit -m x`, the text above. Item 226's class: unit commit226 widened `ruff-changed`'s
pattern to `block-personal-detail`'s (`\bgit\b[^;&|\n]*\bcommit\b`), and this third copy was not in that unit's
enumeration, which searched `_GIT_COMMIT_RE` and `diff-filter`, not this name. Harm: a missed nudge, nothing
refused. Unit 7's scope is the wording, so it is not changed here; put to the owner at the unit's report.
