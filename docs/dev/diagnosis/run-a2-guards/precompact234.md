# Run a2-guards, unit precompact234

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md` (unit 6): read
`record_compaction` in full and how the hook finds the ledger and branch; answer whether the row can be written where
the session's own work is, not in whatever tree it shares; a test first, red, if so; a design the owner has not made
stops the unit with options. Item 234.

## Facts observed (2026-12-21, session `8ac950d2`, written as found)

### How the hook picks the file today

- `record_compaction` (`scripts/enforcement/adapters/claude_context_hook.py:178-230`) takes the branch from
  `git_branch(str(project_dir))`, where `project_dir` is the checkout holding the payload's `cwd`
  (`_project_dir`, `:81-84`). That is the branch checked out **now**, by whoever checked it out.
- `hook_shard` (`scripts/enforcement/ledger_spool.py:55-59`) sends the row to the untracked spool
  `.claude/state/ledger/<session>.jsonl` only when that branch is `main`, `master` or `HEAD`; otherwise to the
  tracked `docs/dev/ledger/<session>.jsonl`. Nothing in the hook knows which branch is the session's own.
- The only other branch record, the plan gate's stamp, is per **project**, not per session:
  `self.key = project_key(self.project_dir or "unknown")` and `self.stamp = self.plans / f".approved-branch-{self.key}"`
  (`scripts/enforcement/plan_gate.py:112-115`); any main session's edit on another branch moves it (`:423-429`). It
  cannot tell this session's branch from another's.
- Readers of `compacted` rows in `scripts/`: `compaction_count` only (`claude_context_hook.py:159-175`), which reads
  both the tracked shard and the spool (`all_shards`).

### The harness transcript records the checkout on every entry

- Every user, assistant and system entry of a Claude Code transcript carries `gitBranch`. Nothing in `scripts/` reads
  it (`grep -rn gitBranch scripts/`: no match).
- **Item 233's case, read from session `9d6a37fd`'s own transcript** (scratch script printing only timestamp, type,
  subtype and `gitBranch`, never text):

  ```
  ('2026-12-16T04:02:17.382Z', 'assistant', '', 'main', ...)            # its last own turn
  ('2026-12-16T04:02:17.480Z', 'system', 'turn_duration', 'main', ...)
  ('2026-12-16T04:37:41.231Z', 'system', 'away_summary', 'main', ...)    # harness, while idle
  ('2026-12-16T04:56:33.366Z', 'system', 'compact_boundary', 'feat/run-loop-hardening', ...)
  ('2026-12-16T04:56:33.286Z', 'user', '', 'feat/run-loop-hardening', ...)
  ```

  The session's last own turn was on `main`; at the compaction the shared checkout was on
  `feat/run-loop-hardening`. Had the hook routed on the session's own branch (`main`), today's trunk rule would
  already have sent the row to the spool. (The item's "2026-12-15" is the local date; the transcript is UTC.)
- **A session's own switch shows at once.** This session's transcript, around its `git checkout -b
  chore/run-a2-guards` (lines 281-282): the `tool_use` entry reads `main`, its `tool_result` entry,
  `19:52:24.367Z`, reads `chore/run-a2-guards`. `gitBranch` is the checkout when the entry is written. In this
  session's whole transcript the branch changes once, `main` (34 entries) to `chore/run-a2-guards` (555).
- So: if the session's last own entry (type `user` or `assistant`; not harness `system` entries such as
  `away_summary`, which are written while idle) names a branch other than the one checked out at PreCompact, the
  checkout moved after the session's last turn, and not by the session.

## The answer to the brief's question

Yes, the row can be routed by the session's own branch, but only by reading a source the project does not use today:
the harness's transcript (`transcript_path` in the payload, its undocumented `gitBranch` field). Item 234 names the
destination ("writes the row to the untracked spool ... as on `main`"), not how the hook learns the session's own
branch. That is a design the owner has not made, so per the brief and the plan (answer 2) **the unit stops here** and
the options go to the owner. No code changed in this unit.

## The owner's decision (2026-12-22, question dialog, quoted)

Asked which way the hook should go, with four options (transcript check; always spool; our own per-session branch
record; no change now), the owner picked **"Transcript check (Recommended)"**. The option as put: at compaction, read
only the end of the transcript for the session's last own turn; if its branch differs from the one checked out now,
write the row to the untracked spool, as on `main`. A missing field, file or entry falls back to today's behaviour,
pinned by a test; a switch during an active turn is missed; an owner's by-hand switch the session should follow sends
the row to the spool, where it is still counted. Built red-first.

## The fix

- **C-10 first:** `docs/dev/prov/SPEC.md` is gated (`scripts/enforcement/blast_radius.py:99`) and describes this
  routing, so it changes with the code; its consumers are enumerated in `docs/dev/blast-radius/run-a2-guards.md`
  (rows 8-16) before its edit. `claude_context_hook.py` and `ledger_spool.py` are not gated. `hook_shard` is
  unchanged: the plan gate calls it, and the plan gate is not edited.
- **Red:** `tests/test_compaction_routing_item234.py` before the fix: `7 failed, 10 passed`. The five "moved" cases
  and the two-place count failed with the row in the tracked shard; the cap test failed on the missing bound. The ten
  fallback and nothing-moved cases passed, as today's routing.
- **The change** (`scripts/enforcement/adapters/claude_context_hook.py`): `_last_own_branch` reads the transcript
  backwards in 256 KiB steps, at most 16 MiB, to the newest `user`/`assistant` entry that is not a sidechain, and
  returns its `gitBranch` ("" for no file, entry or field; an own entry with no branch gives "", never an older
  one's). `record_compaction` spools the row when that branch is set and differs from the checkout's, and adds
  `session_branch` to the row only then. `SPEC.md`'s field list and routing paragraph and `ledger_spool.py`'s
  docstring say so.
- **After:** 20 passed (two cases added during the work, below, and the instrument's test). Compaction, provenance and
  enforcement suites: `592 passed, 2 skipped`. `ruff`, `mypy` clean.
- **On the real transcripts** (`replay234.py`, scratch; branches only): session `9d6a37fd`'s transcript cut at its
  `compact_boundary` reads `'main'`, so its row would have gone to the spool; the same transcript whole reads
  `'feat/run-loop-hardening'` (it went on working there); this session's live transcript reads
  `'chore/run-a2-guards'` (11.7 MB), so its rows stay tracked. The scratch copy was deleted.
- **Cost, measured:** 0.56 ms per read on this session's 11.7 MB transcript. The worst case, an own entry past the
  cap behind a 20 MB line, first measured **482.6 ms**: my first version re-concatenated a long partial line at every
  step back (quadratic copying). Fixed by keeping the pieces in a list and joining once, and by not JSON-parsing a
  line with no own `type` in it: **14.2 ms**.
- **Mutation check** (`mutate234.py`, detached scratch worktree, removed after): first run 5 of 7 killed. Two
  survivors, both test or design gaps: "system entries counted" was masked because the pre-filter regex repeated the
  type list by hand (now built from `_OWN_ENTRY_TYPES`, one source); "pieces dropped" survived because the long
  test entry was a run of one letter, so a dropped middle still parsed (the test now puts the length in the branch
  value itself). Second run: **7 of 7 killed**.

## Not verified: whether the PreCompact payload carries `transcript_path`

It is observed in UserPromptSubmit payloads (`docs/dev/diagnosis/recurrence-guardrails.md:102`) and PreToolUse
payloads (`docs/dev/diagnosis/witness-subagent-scope.md:40-41`), never in a PreCompact one: no PreCompact payload is
recorded in this repo. Without it the fix falls back to today's routing silently. So the hook now also appends the
PreCompact payload's key names and whether a branch was read (`_trace_precompact`, names only, never values) to the
witness trace beside its state file. This session's next compaction is the check; it is recorded here when it comes.
Until then the fix is tested, not observed live.

### Observed, 2026-12-23: it does

This session's third compaction (ledger row `"ts": "2026-12-23T01:25:54Z"`, `"trigger": "auto"`) left this record in
the witness trace:

```
{"event": "precompact", "at": 1797989154.396, "keys": ["custom_instructions", "cwd", "hook_event_name", "prompt_id", "scratchpad_dir", "session_id", "transcript_path", "trigger"], "own_branch_read": true}
```

The PreCompact payload carries `transcript_path`, and the hook read the session's own branch from it. The row was
routed to `chore/run-a2-guards`, which is also the checkout, so this run shows the read working, not a row routed
away from a different checkout: that case is covered by the tests and the replay of session `9d6a37fd` above, and
has not been seen live.
