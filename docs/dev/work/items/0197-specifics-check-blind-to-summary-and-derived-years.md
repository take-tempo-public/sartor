```toml
schema = 1
id = 197
kind = "item"
title = "The fabricated-specifics check skips non-bullet lines and false-flags a true derived tenure in a bullet"
status = "watching"
decision_owner = "agent"
epic = 180
branches = ["fix/grounding-judge-date"]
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
