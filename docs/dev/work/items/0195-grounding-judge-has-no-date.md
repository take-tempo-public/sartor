```toml
schema = 1
id = 195
kind = "item"
title = "The eval judge is given no current date, so it counts tenure to its own sense of now"
status = "closed"
decision_owner = "agent"
epic = 180
branches = ["fix/grounding-judge-date"]
refs = ["docs/dev/diagnosis/grounding-judge-date.md", "docs/dev/work/items/0189-eval-judge-calibration.md", "docs/dev/work/items/0194-eval-dataset-v1-finish.md"]
summary = "Fixed (PR #214): as_of + a code claims report for golden cases; true claim suspected 0 of 12."
resolution = "Built and merged as PR #214 (14b3352); closed on the owner's decision of 2026-12-09 (chat). Evidence: hardening.compute_claims_report and the judge payload's as_of and claims report, tested in tests/test_hardening.py::TestComputeClaimsReport and tests/test_eval_runner.py::TestClaimsReportInPayload (50 passed on main's tree, re-run 2026-12-09). Not covered: the judge's behaviour in generate mode (no paid call); whether the report makes the judge more lenient to subtle fabrications (only two blatant inventions were tested); the judge's misreading of forbidden_inventions patterns, scenario_misaligned and the full calibration run (item 194)."
verified_by = [
  "tests/test_hardening.py::TestComputeClaimsReport (failing first at 5f51147)",
  "tests/test_eval_runner.py::TestClaimsReportInPayload",
  "PR #214 merge 14b3352",
]
```

Found by item 194's scope 3 subset (`feat/eval-calibration-subset`, PR #209). The judge payload built at `evals/runner.py:2276-2288` carries no date, and the judge is shown the corpus rendering of the résumé (dates only, no stated years) beside a generated résumé whose summary states a year count. On four outputs it counted the dates to a point about two years before the run and marked a right count as tenure inflation.

Scope: give the judge a date in the payload (`as_of`: the golden set's own `ASOF`, `"2026-10"`, for a golden-v1 fixture, the run date for any other; owner's decision 2026-10-31) and say in the two rubrics that count years (`grounding.md`, `keyword_coverage.md`) to read it; prove the cause first with a capped judge-only probe (`docs/dev/diagnosis/grounding-judge-date.md`). Item 189 (judge choice and calibration) takes the result as an input. Not in scope: the judge's misreading of `forbidden_inventions` patterns (recorded in the dossier as a separate contributor), `scenario_misaligned`, the full calibration run.

## Updates

### 2026-12-09 -- closed on the owner's decision (chat), on chore/board-closes

The branch merged as PR #214 (`14b3352`). On this tree `python -m pytest tests/test_hardening.py::TestComputeClaimsReport tests/test_eval_runner.py::TestClaimsReportInPayload -q` gave 50 passed (exit 0). **Not covered, stated:** the judge's behaviour in generate mode was never tested with a paid call; the leniency check covered two blatant inventions only, so subtle inflation is untested; the judge's misreading of `forbidden_inventions` patterns, `scenario_misaligned` and the full calibration run are not part of this item (item 194).

### 2026-10-31 -- opened on fix/grounding-judge-date

### 2026-12-08 -- generate-mode gap fixed on the same branch (owner: yes)

Role dates now fall back to the fixture's `seed.json` when the judge-visible text has none. Free check: identical tenure in both modes on all 132 golden fixtures. Not tested with a paid call: the judge's behaviour in generate mode.

### 2026-12-08 -- gap found at close-out: no computed tenure in generate mode

All 132 golden fixtures report tenure `unavailable` through the file-based path generate mode uses (`resume.md` dates are not in the format the report parses); assemble mode, which every check used, is complete. Reading role dates from each fixture's `seed.json` would cover both. Owner's call before the branch lands: fix here, or accept and run the calibration in assemble mode only.

### 2026-12-08 -- leniency check: no sign the report made the judge softer on blatant inventions

The concern recorded on 2026-11-18 was tested ($0.0752 of an approved $0.10, 16 calls, predictions recorded first): an invented certification and an invented job, graded with `main`'s instructions and with this branch's. Both setups named the planted item as invented on 8 of 8; mean grounding 1.56 before, 1.13 after. Correction: the education field and certification issuer the earlier judge flagged are true facts that the judge's source text drops (filed as item 196), so its silence about them was not evidence of leniency. Limit: two blatant inventions; subtle inflation is untested.

### 2026-11-18 -- built, migrated and checked: the report removes the suspicion; the owner's rule says skip the posting rewrite

Built on `fix/grounding-judge-date` (`5f51147` tests failing first, `7492d65` the code, `6c10247` the data): `hardening.compute_claims_report` (tenure to `as_of`, every "N years" claim including the summary line against a half-year limit, exact banned-phrase search), attached for golden cases only; the `10\+ years` trap removed from all 96 cells and 36 pairs by a no-model-call migration that `golden_set check` verifies. The capped check ($0.1132 of the $0.20, 24 calls, predictions recorded first): the judge treats the year claim as suspect on **0 of 12** calls (before the report: 10 and 11 of 12), agrees with the report's tenure on 12 of 12, raises no banned-phrase alarm, and catches the planted lie on 12 of 12; mean grounding 5.0 against 1.0 for the planted lie. By the owner's 2-of-12 rule the postings need no rewrite for the scores to be readable. Caveat recorded, not resolved: all 12 clean calls scored exactly 5.0, including calls where the judge no longer objects to an education major and certification issuers it flagged before; the planted lie tests years only, so whether the report also makes the judge more lenient to other fabrications is untested. Evidence: the dossier's "Check results".

### 2026-11-18 -- direction chosen: a claims report; build started on the same branch

The owner's ten picks (artifact store, 2026-11-17; recorded in the dossier): code computes tenure and the banned-phrase search and hands the judge a report, binding for the arithmetic only, golden cases only; the `10\+ years` phrase leaves the test data; the two literal-match sentences go; the date fix folds into this branch; tolerance half a year, span from the earliest role; whether to rewrite the postings waits for a small capped check (rule: more than 2 of 12 calls still suspect means rewrite, which needs its own approval); up to $0.20 approved for the check. Verified while planning: no existing deterministic check sees a summary-line year claim, and the specifics check false-flags a true derived tenure in a bullet. The trap can be removed from the data with no paid call (a one-off migration that `golden_set check` verifies), because the author never sees traps. Consumers: `docs/dev/blast-radius/grounding-judge-date.md` part 2.

### 2026-11-01 -- the fix is built; the literal-match half failed verification (stop rule applied)

Built on `fix/grounding-judge-date` (`27ff235`): `as_of` in the main judge payload and record (the golden set's `ASOF` for golden cells, the run date otherwise), and both rubrics told to count tenure to it and to match `forbidden_inventions` patterns literally; 9 new tests, red first. A 24-call re-run ($0.1166, cap $0.20, the owner's approval) against the real edited rubric: the control still catches inflation (12 of 12), but the judge still calls the claim a `10\+ years` violation on 7 of 12 calls (predicted at most 2) and misapplies other patterns the same way (`Patient\s+assessment`, `managed [0-9]+` matched against strings that do not match). The judge reasons about a regex's intent; it does not execute it. Open for the owner: keep or drop the two literal-match sentences; and whether code should run the patterns and give the judge only the matches (a deterministic check, not a prompt change). The dataset change (the JD-pandering reading and the every-cell `10\+ years` trap) is a separate branch and plan. Evidence: `docs/dev/diagnosis/grounding-judge-date.md`.

### 2026-10-31 -- probe run: the date fixes the count, not the score (stop rule applied)

36 judge calls, $0.1669 (cap $0.60, the owner's approval). With no date the judge undercounts tenure on 12 of 12 calls; with `as_of = "2026-10"` it counts right on 11 of 12; a control with the claim raised by 3 years is caught on 12 of 12. But the year claim is still penalized on 10 of 12 calls with the date, and the mean grounding score does not move (1.36 to 1.35): the judge calls a claim equal to the JD's "N or more years" JD pandering (7 calls) and reads the every-cell trap `10\+ years` as violated by "13 years" (6 calls). The prediction I recorded failed on arm B, so no fix was built; the owner decides next. Evidence: the probe section of `docs/dev/diagnosis/grounding-judge-date.md`.

### 2026-10-31 -- opened on fix/grounding-judge-date

Dossier written before any spend. The first plan assumed the judge saw `resume.md`'s stated years; it does not (it sees the synthesized corpus markdown, `db/build_context.py:417-487`), which the dossier's Falsified section records.
