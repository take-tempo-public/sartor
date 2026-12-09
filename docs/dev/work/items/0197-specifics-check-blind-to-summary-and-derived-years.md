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

Both observations reproduced before the change, red tests committed first (`2ff8211`), fix in `3e61777`. The check now
reads prose lines (not a heading, ends in `.`, `!` or `?`, at least four words) and skips the number in an "N years"
claim as `compute_claims_report`'s `_YEARS_CLAIM_RE` reads one. `total_bullets` keeps its meaning; new keys
`total_prose_lines`, `per_prose_line`, `years_claims_skipped`. Correction to line 19 above: no product warning surface
reads this check; its only callers are `evals/runner.py` and `evals/corpus_drafting_probe.py` (enumeration in
`docs/dev/blast-radius/specifics-check-nonbullet-lines.md`). Measured over 132 golden fixtures: no flag changes (0 before,
0 after); 264 prose lines now read, 125 years claims skipped. Open for the owner: an inflated years claim is no longer
flagged by this check, and the claims report runs only on `golden-v1` fixtures. Evidence:
`docs/dev/diagnosis/specifics-check-nonbullet-lines.md`; numbers in `evals/TUNING_LOG.md` (2026-12-09, item 197).
