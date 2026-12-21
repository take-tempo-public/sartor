```toml
schema = 1
id = 221
kind = "item"
title = "The session harness stops a background gate for low memory: three unattended runs, no mechanism"
status = "closed"
decision_owner = "user"
branches = ["feat/unattended-run-method", "chore/run-loop-2026-12-19"]
refs = [
  "docs/dev/unattended-runs.md",
  "docs/dev/diagnosis/overnight-run-2026-12-08.md",
  "docs/dev/diagnosis/unattended-run-2026-12-09.md",
  "docs/dev/handoffs/later-run-picks.md",
  "docs/dev/work/items/0108-gate-preflight-resource-check.md",
  "docs/dev/work/items/0052-gate-window-final-tree.md",
  "scripts/gate.py",
]
summary = "The harness stopped a gate for low memory in the runs of 12-08, 12-09 and 12-13. A retry rule is agreed; no guard."
closure_exception = "owner, 2026-12-18 -- accepted as a limit, no fix. Round 2 card for this item: \"Accept as a limit\" (docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md, 'Round 2 picks, 2026-12-18', 'Limits, one by one'; the doc does not print that card's id). Round 1 card `a1-b-limits`: \"Show me each first\". C-11: no mechanism stops the harness's stop; the two proposed limit only what a stop leaves behind, and the owner accepted that."
resolution = "Accepted as a limit: no mechanism stops the harness's low-memory stop. The retry rule in docs/dev/unattended-runs.md is now stated there as unenforced and accepted."
```

Filed on 2026-12-14 from the review of the unattended-run method. It is a recurrence (charter C-11): the same stop is
in three run records, and the response each time was a note.

## Seen (each cited from its record; none reproduced today)

- **2026-12-08:** package 3's gate was in `pytest -m "not ux" -n auto` when the harness stopped it: "stopped because
  the system is running low on memory". Free memory read 1.70 GB afterwards. Branch 3 was committed locally and not
  pushed (`docs/dev/diagnosis/overnight-run-2026-12-08.md:58-62`).
- **2026-12-09:** a gate started with 2.82 GB free by its own preflight and was stopped about a minute later. The
  wrapper shell died; the gate process and its pytest workers kept running and finished red, with failures that did
  not reproduce in a normal shell (`docs/dev/diagnosis/unattended-run-2026-12-09.md:88-102`). A later gate started at
  2.21 GB and was not stopped (`:326-327`).
- **2026-12-13:** the second of three stacked branches. Branches 2 and 3 were committed with no gate and not pushed
  (`docs/dev/handoffs/later-run-picks.md:9`).
- **2026-12-14:** a gate started with 4.69 GB free and passed (the run log of that date).

## What is not known

- What figure the harness acts on. Two readings (stopped at 2.82 GB, not stopped at 2.21 GB) show the free memory at
  a gate's start did not predict the stop in those two cases. Two readings are a small sample. Nobody has read the
  harness's own rule.
- Whether work running beside a gate brings the stop on. On 2026-12-13 the default tier took 379 s alone and 408 to
  428 s with subagents working (the handoff, line 148). Whether anything ran beside the gate that was stopped is not
  recorded.

## What is agreed, and it is prose

The owner's answer of 2026-12-14 (question dialog): "Gate's own check, nothing beside it (Recommended)". Wait 10
minutes, confirm no process the session started is running, retry once, let the gate's preflight decide, record free
memory at both starts. A second stop parks the branch NOT GATED and unpushed. The rule and the build order that goes
with it are in `docs/dev/unattended-runs.md`. **Unenforced:** it is a rule a session follows. No guard checks it.

## Mechanisms proposed, neither built

- **A push guard keyed on `python -m scripts.gate --result`.** It would make "an ungated tree is never pushed" a gate.
  The handoff commit always lands after the gate, so it needs a designed exemption first (item 52).
- **A check that an unattended plan carries the sitting's answers,** this one included. It would live in the plan
  gate, so it is designed and built with the owner present.

## Ruled out by the owner

A mechanism in the repo for this machine's memory. The record is `docs/dev/handoffs/chore-agent-doc-drift.md:25` and
`:190`: "No mechanism, by owner decision (2026-10-04)", the cause being the shared laptop. I read that as covering any
change to the gate made to get round the stop; that reading is mine. Leaving the browser tier to CI has no hatch in
the maintainer lane.

## Why it stays open

C-11 asks for a mechanism that fails closed or a plain statement that none is possible. Neither proposed mechanism
stops the kill; each limits what a kill can leave behind. Whether to build either is the owner's call.

## Updates

### 2026-12-14 -- filed on `feat/unattended-run-method`

Filed with the method reference. The compaction replay built on the same branch is a separate mechanism for a
separate loss and does not close this item.

### 2026-12-15 -- from the frozen declared-not-filed lines (run `loop-2026-12-15`, unit a3-3, `chore/a3-frozen-lines-migration`)

Two earlier gates stopped by the harness's low-memory reaper, before the three runs this item names.
Both were retried and passed. Status unchanged.

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:704 (session `extraction-placement-handle-leak`): **The first gate on this tip was stopped by Claude Code's low-memory reaper** (free memory 2.04 GB just after). The gate's own processes survived and finished red: 104 failed and 24 errors, in tests that launch subprocesses and git (`test_plan_approval_scoping`, `test_enforcement_core`, `test_handoff_pointer`, `test_ledger_spool`, `test_wheel_install` and others), with 4477 passed. That is the signature earlier handoffs record for a gate orphaned by the reaper; it was not treated as evidence about the change, and why those tests fail after the stop was not examined. By the owner's decision 4 the gate was retried once after a 10-minute wait and passed.
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:1113 (session `item194-findings-1-2`): **The first gate attempt was killed by Claude Code's low-memory reaper** at the `pytest -m "not ux" -n auto` step (free RAM 1.70 GB; the log's `GATE_EXIT=1` was the wrapper's exit). It was not restarted until the owner asked; the second ran clean (see the preamble). Memory notes `shared-machine-oom-kills-bg-runs` and `background-bash-kill-ceiling` apply.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-limits` (round 1, "The owner's picks, 2026-12-18"): "Show me each first". Each limit became its own card in round 2. This item is on the card's list ("Accept as documented limits").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Limits, one by one"): "Accept as a limit".
- **Run:** A1, close as an accepted limit (unit `limits`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed as an accepted limit (run `loop-2026-12-19`, unit `limits`)

The owner's pick on this item's round 2 card: "Accept as a limit" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Round 2 picks, 2026-12-18", "Limits, one by one"; the doc does not print the card's id). Round 1 card `a1-b-limits`: "Show me each first". Both recorded on this item by unit `picks`. Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/limits.md`.

- `docs/dev/unattended-runs.md`, "When the harness stops a gate for low memory", now ends with an "Unenforced, and accepted as a limit" paragraph naming this item. The rule itself was already there.
- Charter C-11, stated: this item is a recurrence closed with no mechanism. Nothing in the repo can stop the harness's stop, and the two mechanisms proposed here (both under "Proposed, not adopted") only limit what a stop leaves behind. The owner's pick accepts that.
- `decision_owner` is `user`: closed on the owner's pick quoted above.
