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
