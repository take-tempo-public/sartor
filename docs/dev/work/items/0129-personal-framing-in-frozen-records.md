```toml
schema = 1
id = 129
kind = "item"
title = "Personal portfolio/interviewer framing survives in two frozen records"
status = "closed"
resolution = "The two phrases were edited on 2026-12-11 by owner direction, as a one-time pre-release exception to the records-are-never-rewritten rule. No wider sweep. A way to correct a record without rewriting it is item 206."
closure_exception = "Owner (amodal1), 2026-12-11, chat: 'we'll edit the lines as we are pre-release. we should note this in the git record that we changed this before release but should have a way of addressing this in the future.' No test pins the absence of the phrase; item 206 holds the mechanism question."
decision_owner = "user"
branches = ["feat/docs-split", "chore/board-picks-2026-12"]
refs = [
  "docs/dev/archive/app-blueprints-design.md",
  "docs/dev/perf/R1_PHASE2_RESULTS.md",
]
summary = "Owner: project docs shouldn't carry personal reviewer/interviewer framing; 2 records still do. Edit records or leave?"
```

**Observed.** On 2026-09-28 the owner directed that the project should not keep references
to "reviewers and interviewers" ("that was meant to be personal ... it is for the project"). D2
removed that framing from the published `docs/dev/perf/PERFORMANCE_HISTORY.md`. A grep for
`portfolio-grade|interviewers` over non-handoff docs also hits
`docs/dev/archive/app-blueprints-design.md` and `docs/dev/perf/R1_PHASE2_RESULTS.md`. Both
are records, which the link policy (design §3.1) freezes. They were therefore left and
surfaced, not edited.

**Decision needed (owner):** does this owner direction override record-freezing for these
two files, and should a wider sweep (handoffs, ledger) be done?

## Updates

### 2026-09-28 — filed on `feat/docs-split` (Epic D D2)

### 2026-12-11 — the two lines edited, by owner direction (`chore/board-picks-2026-12`)

- Commit `b0ad4384` removes "portfolio-grade" from `docs/dev/archive/app-blueprints-design.md:41` and
  `docs/dev/perf/R1_PHASE2_RESULTS.md:3`. Its message quotes the owner's direction and says the edit is a one-time
  pre-release exception to `docs/dev/docs-ia-design.md` §3 rule 1. The original wording is in that commit's parent.
- The owner first asked whether an edit made "just once" is what freezing exists to prevent, and whether a correction
  could be carried without losing the original. Both stand as the reason for item 206.
- Handoffs and the ledger were not swept: editing them would break their recorded fingerprints.
- Checked after the edit: `git grep -n -i "portfolio-grade\|interviewer"` over the two files returns nothing.
