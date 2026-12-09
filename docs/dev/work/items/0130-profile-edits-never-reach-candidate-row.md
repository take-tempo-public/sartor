```toml
schema = 1
id = 130
kind = "item"
title = "Profile edits (Notes, identity fields) likely never reach the AI after the candidate row exists"
status = "closed"
decision_owner = "agent"
branches = ["feat/user-docs", "fix/profile-edits-reach-ai"]
refs = [
  "onboarding/corpus_import.py:175-196",
  "web_infra/provisioning.py:35-47",
  "db/build_context.py:205-220",
  "blueprints/users.py:183-194",
  "analyzer.py:661",
  "docs/dev/diagnosis/profile-edits-reach-ai.md",
  "docs/dev/work/items/0201-repair-profile-rows-stale-before-item-130.md",
]
summary = "Fixed (PR #217): a Settings save now reaches the candidate row the AI reads. Stale rows: item 201."
resolution = "Built and merged as PR #217 (a9b1921); closed on the owner's decision of 2026-12-09 (chat). Evidence: tests/test_profile_edits_reach_context.py failed 7 of 9 at its first commit (ad3cfbb) and all 9 pass on main's tree (re-run 2026-12-09). Not covered: no repair for profile rows already stale before the fix (filed as item 201); the held Notes user doc was not written; no live analyze or generate was run (a paid call)."
verified_by = [
  "tests/test_profile_edits_reach_context.py (committed failing first at ad3cfbb, 7 of 9 red; 9 passed on 2026-12-09 on chore/board-closes cut from main 7f9fc66)",
  "PR #217 merge a9b1921",
]
```

**Status of the evidence: code-read, NOT observed live.** Treat the mechanism below as a
hypothesis (charter C-7) until a reproduction shows it. The first commit on a fix branch is
that reproduction.

**What the code shows.**
- **Save path.** "Save config" (Settings drawer → Profile) writes only
  `configs/<user>.config` (`blueprints/users.py:183-194`).
- **Read path.** Analyze and generate build the prompt's `<candidate_profile>` from the DB row:
  `"notes": candidate.notes` (`db/build_context.py:214`).
- **The one sync.** The config is copied into `Candidate` once, when the row is created, and
  afterwards only into fields that are still empty: "Fill empty fields only — never overwrite
  real data on re-import" (`onboarding/corpus_import.py:193-196`). Row provisioning calls this
  only when the row is missing (`web_infra/provisioning.py:41-46`).
- **Negative result.** `git grep -n "\.notes\s*=" -- '*.py'` finds no other writer of
  `Candidate.notes`. The three hits are `Application`, `Education` and `Title` rows.

**Consequence (if confirmed).** Once a user has onboarded, editing **Notes** has no effect on
AI output. Notes is the field `analyzer.py:661` tells the model to treat as explicit
candidate directives. Name, email, phone, LinkedIn and website likely behave the same.

**Why it matters for docs.** RELEASE_ARC's D3 bullet asks for the Notes directive field to be
documented. The owner held that documentation on `feat/user-docs` (2026-09-29) until this is
verified or fixed, so the user docs don't describe a control that may do nothing.

## Updates

### 2026-12-09 — closed on the owner's decision (chat), on `chore/board-closes`

The fix merged as PR #217 (`a9b1921`). On this tree `python -m pytest tests/test_profile_edits_reach_context.py -q -p no:randomly` gave 9 passed (exit 0). **Not covered, stated:** (1) a profile row that went stale before the fix is repaired only when the user saves Settings again; the one-time repair is not built and is filed as item 201 (decision owner: user), not designed here; (2) the Notes user documentation the owner held on `feat/user-docs` was not written; (3) no live analyze or generate was run, so that the AI's output reflects an edited Notes box is shown at the context-builder level only.

### 2026-12-08 — reproduced, then fixed on `fix/profile-edits-reach-ai` (not merged)

**The filed mechanism is now observed, not code-read.** `tests/test_profile_edits_reach_context.py`
failed 7 of 9 at its first commit (`ad3cfbb`): after a 200 from `PUT /api/users/<user>/config`, the
context built by `db/build_context.py` still carried the old name, email, phone, LinkedIn, website
and Notes, and an emptied Notes box left the old directive in place. Dossier:
`docs/dev/diagnosis/profile-edits-reach-ai.md`.

**Fix:** `web_infra/provisioning.py:sync_candidate_profile`, called from
`blueprints/users.py:update_config`, copies the six Settings-owned fields to the row in the same
request. One query; no row is created for a config-only user. All 9 tests pass.

**Still open, and why this item is not closed here:**
- The branch is pushed as a PR and not merged.
- A row that went stale before the fix is repaired only when the user saves Settings again. Whether
  to add a one-time repair is undecided.
- The Notes documentation the owner held on `feat/user-docs` can now be written; it was not written
  on this branch.
- No live analyze or generate was run (it would be a paid call).

### 2026-09-29 — filed on `feat/user-docs` (Epic D D3), found while exploring the Settings copy
