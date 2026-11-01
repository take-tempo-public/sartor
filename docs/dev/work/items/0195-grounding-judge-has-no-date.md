```toml
schema = 1
id = 195
kind = "item"
title = "The eval judge is given no current date, so it counts tenure to its own sense of now"
status = "open"
decision_owner = "agent"
epic = 180
branches = ["fix/grounding-judge-date"]
refs = ["docs/dev/diagnosis/grounding-judge-date.md", "docs/dev/work/items/0189-eval-judge-calibration.md", "docs/dev/work/items/0194-eval-dataset-v1-finish.md"]
summary = "Judge payload has no date; 4 of 28 correct years claims were scored as inventions. Cause inferred."
```

Found by item 194's scope 3 subset (`feat/eval-calibration-subset`, PR #209). The judge payload built at `evals/runner.py:2276-2288` carries no date, and the judge is shown the corpus rendering of the résumé (dates only, no stated years) beside a generated résumé whose summary states a year count. On four outputs it counted the dates to a point about two years before the run and marked a right count as tenure inflation.

Scope: give the judge a date in the payload (`as_of`: the golden set's own `ASOF`, `"2026-10"`, for a golden-v1 fixture, the run date for any other; owner's decision 2026-10-31) and say in the two rubrics that count years (`grounding.md`, `keyword_coverage.md`) to read it; prove the cause first with a capped judge-only probe (`docs/dev/diagnosis/grounding-judge-date.md`). Item 189 (judge choice and calibration) takes the result as an input. Not in scope: the judge's misreading of `forbidden_inventions` patterns (recorded in the dossier as a separate contributor), `scenario_misaligned`, the full calibration run.

## Updates

### 2026-10-31 -- opened on fix/grounding-judge-date

Dossier written before any spend. The first plan assumed the judge saw `resume.md`'s stated years; it does not (it sees the synthesized corpus markdown, `db/build_context.py:417-487`), which the dossier's Falsified section records.
