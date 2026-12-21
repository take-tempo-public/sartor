```toml
schema = 1
id = 220
kind = "item"
title = "The eval judge sends no cache marker: the graded material is paid for in full on every rubric"
status = "deferred"
decision_owner = "user"
blocked_on = "the owner's call: it changes the judge request, so it needs a calibration check and a paid run"
branches = ["chore/later-run-picks"]
refs = [
  "docs/dev/diagnosis/extraction-retry-rate.md",
  "docs/dev/work/items/0212-extraction-retries-report-no-cached-tokens-pair-prompts-may-carry-no-handles.md",
  "evals/runner.py",
]
summary = "judge_grade was 84% of Haiku input tokens since 2026-12-10 and caches none of it. Restructuring needs calibration."
```

Filed on 2026-12-13 on the owner's pick for item 212 (decisions page: "Fix comments, file the judge idea, close").
Nothing is built and nothing here was measured again when it was filed.

## Seen (2026-12-12, cited from item 212 and `docs/dev/diagnosis/extraction-retry-rate.md`, not re-read today)

- The eval judge sends no cache marker.
- `judge_grade` is 84% of the Haiku input tokens in the call log since 2026-12-10: 984 rows, 9,674,752 tokens, each
  request over Haiku 4.5's 4,096-token minimum.
- As built, the rubric comes first in the judge request and the graded material second, so nothing shared sits at the
  front of the request.

## The idea, not designed

Put the graded material first with a cache marker, so the second and later rubrics of one case read it from the cache.

## Not known

- Whether the material is byte-identical across the rubrics of one case. The dossier marks this "Not checked".
- What the reorder does to the judge's scores. The judge is calibrated against the present request; a change to it
  needs a calibration check before any saved score is compared with a new one.
- The saving. It was not estimated.

## Why it is deferred

It is a change to how every eval result is produced, it needs paid runs to check, and it sits behind the eval
redesign (epic 180) and the open questions on item 194. The owner decides whether and when.

## Updates

### 2026-12-13 -- filed on `chore/later-run-picks`

Filed `deferred`. The status is my choice, on the reasons above; the pick said "file", not what status.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-order-prompt` (round 1, "The owner's picks, 2026-12-18"): "All three before calibration" (rec.). The doc's handoff-line table routes lines 5, 13, 19 and 42 to this card; line 19 and 42 names this item.
- **Run:** C ("207 and 235 checks and prompt changes; 220"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
