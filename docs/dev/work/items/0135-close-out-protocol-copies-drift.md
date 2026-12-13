```toml
schema = 1
id = 135
kind = "item"
title = "Copies of the close-out protocol drift from docs/dev/maintainer-lane.md: the template's step 1 and charter.md:206's step number"
status = "closed"
resolution = "The template's two gate lines and the charter's step number were corrected (2026-12-11), and a test now fails when a command in the template's close-out block is not in the same step of docs/dev/maintainer-lane.md. Closed on the owner's pick of 2026-12-13."
verified_by = [
  "tests/test_close_out_copies_in_step.py::test_every_command_in_a_template_step_is_in_the_same_lane_step",
  "tests/test_close_out_copies_in_step.py::TestTheParser::test_the_old_drift_is_caught",
]
decision_owner = "user"
branches = ["feat/dev-docs"]
refs = [
  "docs/dev/AGENT_HANDOFF_TEMPLATE.md:320",
  "docs/dev/maintainer-lane.md",
  "docs/governance/charter.md:206",
]
summary = "Closed 2026-12-13: the template and charter lines are corrected and a test holds the template's commands to the lane."
```

**Observed (2026-09-30, `feat/dev-docs`):**
- `docs/dev/AGENT_HANDOFF_TEMPLATE.md:320` (a `<!-- verbatim -->` block) reads "1. Quality
  gate green: `ruff check .` + `mypy .` + `pytest`". The maintainer lane's step 1 is
  `python -m scripts.gate`, and `scripts/gate.py` runs six steps. The template's copy was
  already out of date before this branch; the split only made the two copies easy to compare.
- `docs/governance/charter.md:206` says "`AGENTS.md`'s close-out step 4 instruct every
  consuming session to run `verify_doc_template.py --event consumed`". That rule is step 5,
  now in `docs/dev/maintainer-lane.md` (reachable through AGENTS.md's pointer section).

**Why the owner decides:**
- Editing a verbatim template block changes what every in-flight handoff is validated
  against (`scripts/enforcement/blast_radius.py`, template entry).
- Editing the charter goes through its amendment ceremony (`charter.md` §"Amendment
  ceremony").

`feat/dev-docs` deferred both on purpose (`docs/dev/blast-radius/dev-docs.md` §Deferred).

**Candidate mechanism, not built:** a test asserting the template's verbatim close-out
block and `maintainer-lane.md` agree on each step's command. The two are hand-synced today
(`docs/dev/diagnosis/ci-wait-required-from-protection.md:98`).

## Updates

### 2026-09-30 — filed on `feat/dev-docs` (Epic D D3)

### 2026-10-02 — re-parented out of epic 39 (`chore/release-v1.1.0`)

Epic 39 merged as PR #150 and closed. The owner directed its open children to stand on their own under Open, rather than hold the epic open.

### 2026-12-09 - template edit probed and withheld (`chore/handoff-template-drift`, unattended run S4)

The edit was NOT made. Probe, dossier `docs/dev/blast-radius/handoff-template-drift.md`: with step 1
(`:320`) changed to `python -m scripts.gate` in a scratch copy of the template, `verify_doc_template.py
--event consumed` BLOCKED all four handoffs tried (`board-closes`, `judge-source-field-issuer`,
`seed-import-unknown-keys`, `repo-defects-sweep`), exit 1, on the two verbatim sections; the same
four pass (exit 0) against the unedited template. The check compares the handoff's verbatim
sections to whatever template path the consumer passes (the live working-tree file) and records
no template version, so any edit to a verbatim line blocks every handoff written before it.

**For the owner to decide:** (A) edit and re-stamp the handoffs still to be consumed; (B) edit last,
after the stack's pointers are consumed, with the final handoff from the new text; (C) have the
lane's consume step check each handoff against the template at its own commit (`git show
<commit>:docs/dev/AGENT_HANDOFF_TEMPLATE.md`), which ends the class; (D) leave it. Also decide
whether `:273` (the Hard constraints block, same stale gate text) goes with `:320`. Details and
costs in the dossier's Deferred section.

**Still owed to the owner:** `docs/governance/charter.md:206` is not edited (the charter has its
own ceremony); the same sentence is now at `charter.md:239-241`. Item status unchanged.

### 2026-12-11 - option C built on `feat/handoff-template-at-own-commit`

The owner chose option C. `scripts/verify_doc_template.py --event consumed` now checks a handoff
against the template at the handoff's own stamped commit (`git show <commit>:<template>`), and
blocks when it cannot find that template. So an edit to a verbatim section no longer blocks a
handoff written before the edit. Tests: `tests/test_verify_doc_template.py`,
`TestConsumeChecksTheTemplateAtTheHandoffsOwnCommit`. Spec: `docs/dev/prov/SPEC.md` section 4.
`docs/dev/maintainer-lane.md`'s session-start step 2 now gives the full template path.

**Not done, still this item's:** the template text itself (`:273`, `:320`) and the charter line
are not edited. One order rule comes with option C and nothing enforces it: on a branch that
edits the template, commit that edit before stamping the branch's handoff, or the handoff passes
`generated` and is blocked on `consumed`. Item status unchanged.

### 2026-12-11 - the template's two gate lines edited (`docs/handoff-template-text`)

The owner's pick of 2026-12-11: "Fix all three plus charter". `:273` and `:320` of
`docs/dev/AGENT_HANDOFF_TEMPLATE.md` now say `python -m scripts.gate`, as
`docs/dev/maintainer-lane.md` step 1 does. The reviewed exception in `scripts/doc_lints.py` that
excused the old partial list is removed. Consumer list, written before the edit:
`docs/dev/blast-radius/handoff-template-text.md`. The order rule above was followed: the template
edit is its own commit, made before this branch's handoff is stamped.

**Still open, so the item stays open:** the charter sentence (clause C-9's step number) is on
`docs/charter-c9-step-cite` and waits for the owner's sign-off at merge. The test this item
proposed (the template's close-out block against `maintainer-lane.md`) is not built; nothing but
this hand edit keeps the two in step.

### 2026-12-13 -- the owner's pick on the decisions page (`feat/first-run-account-name`)

Owner, decisions page, saved 2026-12-13 07:14 UTC: "Build the test in a later run, then close". Recorded only: owner, question dialog, 2026-12-12, on picks that ask for work outside this run's four branches, "Record only (Recommended)". Nothing was done on this item in this run.

### 2026-12-13 -- the test built; closed on the owner's pick (`test/close-out-copies-in-step`)

Owner, decisions page, saved 2026-12-13 07:14 UTC: "Build the test in a later run, then close"; in this session's scope by the owner's choice "Sweep of the work picks".

- **The test:** `tests/test_close_out_copies_in_step.py`. Both documents must number steps 0 to 5, and every command the template's step N gives (a code span whose first word is a tool name) must be in the lane's step N. `13 passed in 4.71s`.
- **Shown to catch the drift this item recorded.** On the real template text, changed in memory only: step 1 as it read before 2026-12-11 (`ruff check .` + `mypy .` + `pytest`) leaves those three commands missing from the lane's step 1; `gh pr merge <n> --merge` changed to `--squash` in step 4 is reported missing. The same two cases are committed tests on built text.
- **What the real comparison covers today:** the template gives 0, 1, 1, 0, 7 and 3 commands in steps 0 to 5, and the lane 1, 2, 1, 0, 8 and 4.
- **The charter sentence has landed:** `docs/governance/charter.md:240` cites `docs/dev/maintainer-lane.md`'s close-out step 5 (commit `6619325b`, an ancestor of `main`).

**Limits, stated:** the test compares commands, not prose, and one way only. A template step that words a rule differently from the lane with no command changed still passes, and so does a lane command the template leaves out. Steps 0 and 3 of the template hold no command, so nothing in them is compared. The charter's step number is not checked by any test.
