```toml
schema = 1
id = 5
kind = "item"
title = "Grounding-score persistence gap blocks calibrated L1/L2 metric layers"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-item5-fix"]
refs = ["docs/dev/RELEASE_CHECKLIST.md:1458-1497", "blueprints/diagnostics.py:254", "docs/dev/diagnosis/run-b-evalprep/repro5.md", "docs/dev/diagnosis/run-item5-fix/fix5.md", "evals/README.md"]
summary = "Fixed: scoring no longer locks a saved fixture, and Save keeps the scores a browser draft lacks."
resolution = "Scoring stores the bootstrap's new fingerprint when the old one matched. Save takes the scores and the pin from the server's files and refuses annotations of another bootstrap. A stale pin answers 409 with the reason."
verified_by = [
  "tests/test_annotation_routes.py::TestScoreGrounding::test_fixture_still_loads_after_save_then_score",
  "tests/ux/regression/test_20261226_grounding_score_persistence.py::test_scores_survive_a_save_after_unsaved_edits",
  "tests/test_annotation_routes.py::TestGroundingScorePersistence",
]
```

This is a single bug found twice, three weeks apart — a direct, concrete
illustration of why this tracking system exists. The 2026-07-09 ledger entry
(`docs/diagnostics-round2-capture`) diagnosed it first: "both automated
grounding signals (NLI + MiniCheck) are 100% null, an annotate-flow
persistence gap (the scorer works in the eval result records; the scores
never write back to the fixture)." It was "folded into the v1.0.9
Diagnostics-DX thread" and never updated again.

2026-07-28 (this session), exercising the same `robert-bootstrap` fixture
independently, found the identical symptom: `annotations.json`'s per-bullet
`minicheck_grounding_score`/`nli_entailment_score` fields are null across
all 32 bullets despite `bootstrap.json`'s `grounding_signals` block having
full scores (mean NLI 0.97, mean MiniCheck 0.90). `_patch_annotation_scores`
(`blueprints/diagnostics.py:119-156`) is correctly implemented and should
patch by `cluster_index` — the gap is in call ordering between when
grounding scoring runs and when `annotations.json` gets saved, not the patch
logic itself. Root-causing the exact ordering (does Save-annotations.json
overwrite a patch that already landed, or does Score-grounding run before
`annotations.json` exists?) is the next step, not yet done.

Consequence: `improvement_brief.md`'s "Scorer agreement" section is
vacuously "no disagreements" — there are no scores to compare against, not
zero real disagreements. Independently found at least one real disagreement
by cross-referencing `bootstrap.json` directly: a bullet about mentoring
students whose work won Academy Awards scored MiniCheck 0.03 (near-total
non-entailment) yet was correctly human-verdicted "keep" — a Category-2
(categorization, not invention) false-negative from the lexical scorer,
matching `COMPOSE_REWRITE_DIAL.md`'s predicted metric-conflict.

Blocks the L1/L2 calibrated grounding metric layers (PV-2,
`eval/grounding-calibration`) — no reliable labeled data can accumulate
while scores don't persist.

## Updates

### 2026-07-28 — filed during chore/work-item-tracking (migrated + merged with independently re-found evidence)

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Pull in before the alpha".
- Scope (owner, chat, "The owner's go-ahead on the scope recommendations, 2026-12-18"): "Item 5: reproduce first in run B; fix only if it still fails."
- **Run:** B ("item 5's reproduction"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-26 -- reproduced; it still fails (run `b-evalprep`, unit `repro5`)

The write-back itself works: `_patch_annotation_scores` put the scores in the file in every ordering that reached it. Two
other faults lose them or lock the fixture. The orderings, the evidence and the proposed fix are in
[`run-b-evalprep/repro5.md`](../../diagnosis/run-b-evalprep/repro5.md).

1. **Save, then Score grounding, locks the fixture.** Scoring rewrites the pinned bootstrap, so the
   `bootstrap_fingerprint` stored at Save no longer matches. Load then answers 404 "No bootstrap.json for this fixture".
   The check dates from item 13's fix (`85362595`, 2026-08-01), after this item was filed, so it is a newer fault.
2. **Edit, score, Save writes null scores.** The page restores the browser draft over the scored document, and the draft
   was taken before scoring.

Each is pinned by a strict xfail: `tests/test_annotation_routes.py` and
`tests/ux/regression/test_20261226_grounding_score_persistence.py`. A fix must take the markers off.

**Not established:** what happened to `robert-bootstrap` itself. That fixture is no longer in this clone, and the draft
code (`3848f792`, 2026-07-11) is newer than the first sighting (2026-07-09), so fault 2 cannot explain that one.

Status moved from `blocked` to `open`: the old `blocked_on` text described the fault, not something being waited for. By
the owner's scope answer above ("fix only if it still fails"), the fix is now in scope; no fix was made in this unit.

### 2026-12-27 -- fixed and closed (run `item5-fix`, unit `fix5`)

Both faults are fixed, and the two expected-failure markers are gone. What changed, what was widened and what was not
seen: [`run-item5-fix/fix5.md`](../../diagnosis/run-item5-fix/fix5.md). Item 13's guard still refuses a stale pin.

**Still not established:** what happened to `robert-bootstrap` itself. That fixture is not in this clone, and neither
fault explains the first sighting (2026-07-09), because the code behind both is newer. The closure rests on the two
faults reproduced on 2026-12-26, not on that fixture.
