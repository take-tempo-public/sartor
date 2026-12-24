# Run a3-commit-gate, unit govtext

Branch `chore/run-a3-commit-gate`. The run's brief is `docs/dev/diagnosis/run-a3-commit-gate.md`.

Lines 4 and 5 of the A2 handoff (`docs/dev/handoffs/run-a2-guards.md`). Both are done. Neither has a board item.

## Line 4: the text, against the code

Counts and names re-derived from `_GUARD_ORDER` in the two dispatchers and from `git_hook.py`'s imports:

| Source | What it runs |
|---|---|
| `claude_dispatcher.py` | the plan gate, then eight guards |
| `bash_dispatcher.py` | eight guards |
| `git_hook.py` | eight guard modules |

- `CLAUDE.md`, the wiring note: seven Edit/Write guards becomes eight. Its Bash count and list were right.
- `docs/governance/enforcement.md`, the reach table: the git-hook row gains `block_record_rewrite`. The "binds
  everyone" row was behind too, and gains the two rules the gate runs as tests: `test_personal_detail_check.py` (every
  tracked file) and `test_record_rules.py` (`test_this_branch_rewrites_no_record`).
- The same file, "Implementation status": "seven guards" and "seven" become the plan gate and eight, and eight, dated
  2026-12-23.
- The same file, the pause: a subagent's hand-back begins with an `<agent-message` tag, not `<task-notification>`. From
  `witness169.md`: "At the hook, a hand-back's prompt begins with an `<agent-message` tag at character 0." That trace
  has two such records; the first hand-back's opening was not recorded. A cron firing has no marker and still arms; the
  text now says so.

`docs/dev/tooling.md` already had the right counts.

## Line 5: `scripts/enforcement/__init__.py`

It holds no code: parsed, the file is a docstring and `from __future__ import annotations`. It is now in
`ACKNOWLEDGED_NOT_GATED`.

**The entry alone would have failed the audit.** The package had 7 non-test importers, and
`test_no_stale_acknowledgements` refuses an entry under 8. It had 7 only because run A2 respelled one import in
`block_record_rewrite.py` to stay under the line (`record206.md`: "This avoids the threshold by spelling and decides
nothing"). That import is back to `from scripts.enforcement import record_rules`, the form its sibling guards use, and
the count is 8. The guard's file is outside the plan's named files for this unit; the change is that one line, and the
other way to keep the audit green was to loosen its test.

**Red first**, with the import restored and no entry: `1 failed, 6 passed`,

```
AssertionError: Unclassified widely-consumed module(s) - [('scripts/enforcement/__init__.py', 8)] cross
FAN_IN_THRESHOLD=8 non-test importers but appear in neither GATED nor ACKNOWLEDGED_NOT_GATED.
```

## Refusals

- The interrogative witness's one pause. Five edits were sent together: the first was paused and the second refused as
  its sibling, and the other three landed, because they arrived after the 3-second window. That is the limit
  `enforcement.md` states for it. The two refused calls were re-run.
- `verify-binary-on-path` refused a command that began with `free`, which this machine does not have. Memory was read
  another way.

## Seen and not changed

- `scripts/enforcement/__init__.py`'s docstring calls `ci_backstop.py` "inert until the git remote activates". It runs in
  CI's `quality` job today. Outside lines 4 and 5.
- Older registry entries quote importer counts that are behind (`analyzer.py` says 13, the audit gives 18). In the
  dossier's Deferred.

## Limits, and what was not seen

- The package sits exactly on the threshold. A change that removes one of its eight importers fails the audit, which
  then asks for the entry to be removed.
- `docs/wiki/` was not checked for the same stale counts; the closeout's wiki pass covers it.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
