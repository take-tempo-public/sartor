```toml
schema = 1
id = 197
kind = "item"
title = "The fabricated-specifics check skips non-bullet lines and false-flags a true derived tenure in a bullet"
status = "watching"
decision_owner = "agent"
epic = 180
branches = ["fix/grounding-judge-date", "fix/specifics-check-nonbullet-lines"]
refs = ["hardening.py", "docs/dev/diagnosis/grounding-judge-date.md"]
summary = "compute_fabricated_specifics reads bullets only, and flags a true years figure derived from dates."
```

Observed on 2026-11-06 by calling `hardening.compute_fabricated_specifics` directly (inputs and outputs in `docs/dev/diagnosis/grounding-judge-date.md`, "Facts verified while planning the report"):

- A claim in a summary line (not a bullet) is not read at all: `total_bullets 0, total_specifics 0, flagged 0`.
- A TRUE "13 years" in a bullet is flagged: the check looks for the number in the source text, and tenure is derived from dates, so the number never appears there.

Item 195 added `compute_claims_report`, which handles years claims properly for the eval judge on golden cases; this check is unchanged and still feeds the eval's deterministic metrics and the product's warning surface (its consumers were not enumerated here).

Candidate fixes, when someone touches it: read non-bullet lines too, and leave years figures to the claims report. Watching, not open: it is warn-only, and no gate depends on it.

## Updates

### 2026-12-08 -- filed on fix/grounding-judge-date

### 2026-12-09 -- fixed on fix/specifics-check-nonbullet-lines (status left `watching`)

Both observations reproduced before the change. First version `3e61777`; reworked after review in `fa74348` (red tests
`0784b89`). Final behaviour: with the run's `as_of`, a years claim is skipped only when the role dates support it (the
claims report's own limit); otherwise checked as before, so an inflated claim still flags. The existing keys stay
bullet-only. Summary, role-intro and cover-letter paragraphs are a separate signal in new `prose_*` keys,
`total_prose_lines` and `per_prose_line`. Correction to line 19 above: no product warning surface reads this check; its
only callers are `evals/runner.py` and `evals/corpus_drafting_probe.py` (enumeration in
`docs/dev/blast-radius/specifics-check-nonbullet-lines.md`). Measured over 132 golden fixtures: bullet keys identical
before and after; 125 years claims (all in summaries, all within the dates) skipped, which without `as_of` would flag in
99 fixtures. Declared limits in the diagnosis. Evidence: `docs/dev/diagnosis/specifics-check-nonbullet-lines.md`;
numbers in `evals/TUNING_LOG.md` (2026-12-09, item 197).

### 2026-12-10 -- the prose signal on 16 kept texts (item 202's A/B)

First measurement on kept generated texts (`evals/TUNING_LOG.md`, entry `2026-12-10.1`). Bullets flagged: 0 in 16 runs.
Prose lines flagged: 2 of 16 runs, 4 samples, all false positives on reading: `CPA`, `BLS` and `ACLS` (abbreviations of
certifications the seed holds under their full names) and `90` in "the first 90 days". So the prose rule flags
abbreviations of held certifications. The calibration run's kept texts give the larger sample.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-197` (round 1, "The owner's picks, 2026-12-18"): "Narrow, apply, check, close" (rec.).
- **Run:** F1/F2, per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-29 -- the browser check done; the rule is unchanged and stays open (run `f1-followups`, unit `ground113`)

The owner's pick of 2026-12-28 was "Browser check only; rule stays open (Recommended)". The Groundedness tab was opened
on a kept calibration record with prose lines. The tile and the "Other lines" table show the record's own figures, and
prose stays out of the score. `tests/ux/regression/test_20261229_groundedness_names_its_run.py` now checks that. Two
things read badly, neither fixed here (detail in `docs/dev/diagnosis/run-f1-followups/ground113.md`):

- A row shows the first 120 characters of its line, so a flagged word is often not in it: in 15 of the 24 flagged
  rows over the 132 kept records.
- The tile counts every other line and the table only those with a specific in them ("4 other lines", then "(2)").
