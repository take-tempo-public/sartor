```toml
schema = 1
id = 50
kind = "item"
status = "closed"
decision_owner = "user"
branches = ["chore/run-a3-commit-gate", "chore/run-a4-leftovers"]
title = "C-7 and C-10 are enforced by Claude Code hooks only - the clauses do not travel to other agents or an extracted governance package"
refs = [
  "docs/governance/enforcement.md",
  "tests/test_enforcement_coverage.py",
  "scripts/enforcement/adapters/git_hook.py",
  "scripts/enforcement/path_rules.py",
  "tests/test_commit_time_dossier_rules.py",
  "scripts/enforcement/ci_backstop.py",
  "tests/test_ci_backstop_pull_request.py",
]
summary = "C-7 and C-10's guards run at git pre-commit and over a pull request's changed files in CI."
resolution = "Both guards run at git pre-commit (unit commit50, run A3) and, in ci_backstop, over every file a pull request changes, against its head branch's dossier, with no exemption (unit prcheck, run A4). The limits are in docs/governance/enforcement.md, Enforcement reach."
verified_by = [
  "tests/test_ci_backstop_pull_request.py::TestAFixBranch::test_no_dossier_is_refused",
  "tests/test_ci_backstop_pull_request.py::TestAGatedSurface::test_no_dossier_is_refused",
  "tests/test_enforcement_coverage.py::TestThePullRequestCheckIsPinned::test_the_quality_job_runs_it",
]
```

Found 2026-08-05 on `feat/enforcement-first-governance`, by reading the adapters rather than
by inference. **Owner-directed to be filed** so the planned governance extraction cannot
inherit it silently.

## Observed

`scripts/enforcement/adapters/git_hook.py` — the opt-in `.githooks/` adapter, the only
tool-agnostic path — imports and routes exactly six guards:

```
block_merge_to_main · block_secrets · require_feature_branch
route_security_lint · ruff_changed · validate_context
```

**`require_evidence_before_fix` and `require_consumer_enumeration` are not among them.**
Both are wired only through `adapters/claude_dispatcher.py` (Claude Code PreToolUse). The
same is true of C-8's `restore-evidence`/`capture-before-compact` and C-12's compaction
disclosure, which are SessionStart/PreCompact hooks with no non-Claude equivalent.

Derived, not asserted: `tests/test_enforcement_coverage.py::_guards_routed_by_git_hook`
introspects the adapter module at runtime.

## Why it matters

- **Today:** a Codex, Cursor or Aider session — or a human on the CLI — can edit production
  code on a `fix/*` branch with no diagnosis dossier, and can change a gated surface with no
  blast-radius enumeration. `AGENTS.md` states both rules in prose (those agents read it
  raw), but nothing blocks them.
- **At extraction:** a governance package whose clauses depend on one vendor's harness is not
  portable. Of the C-11/C-12 mechanisms added the same day, **only the closure bar
  (`scripts/work_items.py`, via `gate.py` + CI) binds every agent.**

## Guardrail already in place (charter C-11)

This item is **not** the mechanism — the mechanism landed with it:

- [`docs/governance/enforcement.md`](../../../governance/enforcement.md) §"Enforcement reach"
  is the canonical statement, written where an extraction would look.
- [`tests/test_enforcement_coverage.py`](../../../../tests/test_enforcement_coverage.py) makes
  it unmissable: it **derives** routing from `git_hook.py`, and fails if a guard is added
  without declaring its reach, if the declared table drifts from the adapter, or if
  `enforcement.md` stops naming the gapped guards. Proven RED-then-GREEN with a throwaway
  probe guard.

So the gap is now **pinned and self-checking**. What remains open is the decision below.

## The open decision (owner-gated, not an agent call)

Should C-7 and C-10 get a `git_hook.py` path?

**Not obvious, and deliberately not decided here.** Both guards key off the file being
edited and the current branch. A git `pre-commit` hook sees a *different slice* of that than
a PreToolUse hook: it sees the staged set after the fact, not the edit before it. A
pre-commit C-7 check would block the *commit* rather than the *edit* — weaker in ordering
(the fix is already written) but still a real gate, and arguably the right trade for
portability.

This overlaps the README's still-pending **tool-agnostic-enforcement decision**, which is
why `.claude/settings.json` wires the hooks directly rather than through the plugin manifest.
Resolve them together.

## Updates

### 2026-08-05 — filed during feat/enforcement-first-governance, owner-directed

Filed at the owner's explicit request: *"make sure that we document that so that when
governance is extracted that is flagged as a gap that won't be missed."* Documented in the
canonical enforcement home **and** pinned by a test, rather than recorded only here — a note
alone would be the exact non-compliance C-11 was adopted the same day to forbid.

### 2026-12-13 -- the owner's pick on the decisions page (`feat/first-run-account-name`)

Owner, decisions page, saved 2026-12-13 07:14 UTC: "Keep open". Recorded only: owner, question dialog, 2026-12-12, on picks that ask for work outside this run's four branches, "Record only (Recommended)". Nothing was done on this item in this run.

### 2026-12-17 -- set to `deferred` on `chore/run-loop-2026-12-17` (unattended run, unit `picks`)

Owner, scope sitting of 2026-12-16 (session `dba396da`), question dialog: "19 watching, 50 deferred". This reverses
the 2026-12-13 pick "Keep open". The row is `docs/dev/diagnosis/board-reduction-options-2026-12-16.md:49`: the harm
this item names lands at extraction, and extraction waits on item 97, whose status is `blocked` (checked on this
branch). The two guards are still not routed by `scripts/enforcement/adapters/git_hook.py`; nothing changed in the
code.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Pull in before the alpha".
- Scope (owner, chat, "The owner's go-ahead on the scope recommendations, 2026-12-18"): "Item 50 and handoff line 45: one commit-time check for both. Its shape is the owner's, asked in round 3."
- `a3-50-where` (round 3, "Round 3 picks, 2026-12-18"): "Both: local hook and pull-request check".
- `a3-50-who` (round 3, "Round 3 picks, 2026-12-18"): "Required for everyone".
- `a3-45` (round 3, "Round 3 picks, 2026-12-18", handoff line 45, the same check): "Commit-time check, plan-gate gap stated as a limit".
- **Run:** A3 ("Items 50 and line 45: the two rules at `pre-commit` and in the pull-request check, required for everyone, with the limits stated"), per the revised run sequence ("The program as revised, 2026-12-18 (current)"). The doc's "The commit-time check as proposed" is a reading of code, not a build.

### 2026-12-23 -- the local half is built (run `a3-commit-gate`, unit `commit50`, `chore/run-a3-commit-gate`)

`require-evidence-before-fix` and `require-consumer-enumeration` now also run at git `pre-commit`: each guard's own
`decide` judges every path the commit adds, changes or deletes (`scripts/enforcement/path_rules.py`). This also answers
handoff line 45: a shell write to a tracked file is judged when it is staged. The limits are in
`docs/governance/enforcement.md` §"Enforcement reach".

The item stays `deferred`, now on the pull-request half (`a3-50-where`: "Both: local hook and pull-request check").
That is the run's next unit, `pr50`, and the item closes there. The status was not moved to `open` in between: both
halves are in one run and nothing would have read it.

### 2026-12-23 -- the pull-request half is written and parked (run `a3-commit-gate`, unit `pr50`)

The unit stopped on a hook refusal of a proof command, before its gate, so the check did not land and the item is back
to `deferred`. The code and its tests are commit `12830462` on the local branch `chore/run-a3-pr50-parked`. None of the
23 open Dependabot branches would be refused by it. What was checked, and the owner's question, are in
`docs/dev/diagnosis/run-a3-commit-gate/pr50.md`.

### 2026-12-24 -- closed: the pull-request half landed (run `a4-leftovers`, unit `prcheck`)

Owner, question dialog, 2026-12-24, on the leftovers, this commit among them: "All in one short run first
(Recommended)". Commit `12830462` was applied to the run branch and its conflicts with item 250's change resolved.
None of the 24 `origin/dependabot/*` branches would be refused. **Not seen:** the check running in GitHub's CI; the
run's own pull request is its first live run. C-8's and C-12's context hooks are still Claude Code only, a limit
`docs/governance/enforcement.md` states; this item was about C-7 and C-10.
