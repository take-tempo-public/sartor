# Diagnosis — the console's Tuning smoke cost (~$0.20) contradicts its Quality smoke cost (~$0.35-0.40)

> **Status:** which copy is wrong PROVEN from the code and the committed cost catalog (no model call).
> The Tuning smoke figure is the wrong one. The "full" figures in the same four places are also stale
> (a second finding, same cause). Whether a real full run costs the estimate is NOT verified: no full run
> has been measured since the Sonnet 5 upgrade.
> **Branch:** `fix/console-smoke-cost-copy` (item 134)

---

## Symptom

Two pieces of console copy state different costs for the eval smoke run. The Quality tab says a smoke
run costs about $0.35-0.40. The Tuning tab says a smoke run of TWO suite runs costs about $0.20. The
same two places say a Quality full run is about $0.30 (less than smoke) and a Tuning full run is about
$0.60.

---

## Observed

Every place the smoke or full cost is stated, at HEAD `14067de`. Searched: `dashboard/`, `blueprints/`, `static/`, `docs/user/`, `docs/dev/`
(handoffs and dossiers excluded as history), `README.md`, `AGENTS.md`, `CLAUDE.md`, `commands/`,
`evals/README.md`, `docs/wiki/`. Command: `grep -rnE '0\.35|0\.40|\$0\.20|\$0\.30|\$0\.60|smoke'` over those
paths, then read each hit.

Sites that state the cost to a user in the console (the defect):

- `dashboard/templates/dashboard.html:1312-1313` (the `dashQuality` help body): `"smoke" runs the
  grounding rubric only (≈$0.35–0.40 under Sonnet 5); "full" runs every rubric (≈$0.30).`
- `dashboard/templates/dashboard.html:2413-2414` (Quality `updateCost()`): smoke `≈ $0.35–0.40 — 3
  fixtures × grounding, Sonnet 5 (paid Sonnet + Haiku, ~1–2 min).`, full `≈ $0.30 — 3 fixtures × 4
  rubrics (paid Sonnet + Haiku, ~4–6 min).`
- `dashboard/templates/dashboard.html:2419` (Quality `confirm()`): `var estimate = subset === 'smoke' ?
  '~$0.35-0.40' : '~$0.30';`
- `dashboard/templates/dashboard.html:2477-2478` (Tuning `updateCost()`): smoke `≈ $0.20 — two runs
  (baseline + candidate) × 3 fixtures × grounding (paid, ~2–4 min).`, full `≈ $0.60 — two runs (baseline
  + candidate) × 3 fixtures × 4 rubrics (paid, ~8–12 min).`
- `dashboard/templates/dashboard.html:2501` (Tuning `confirm()`): `var est = subsetSel.value === 'smoke'
  ? '~$0.20' : '~$0.60';`
- `blueprints/diagnostics.py:1051` (route docstring, `/api/eval/run`): `PAID (Sonnet + Haiku):
  ~$0.35-0.40 smoke / ~$0.30 full per the runner's cost table;`

Sites outside the console that state the same figures:

- `evals/README.md:44`: `~9 LLM calls, ~$0.35–0.40 under Sonnet 5`; `:955-956`: `A 2×-cost confirm() gate
  (≈$0.70–0.80 smoke / ≈$0.60 full) guards the two paid runs.`; `:1159-1160`: smoke `~$0.35–0.40`, full
  `3 fixtures × 4 rubrics ... ~$0.30*`; `:1162-1164`: the full figure `hasn't been re-measured since the
  Sonnet 5 upgrade`, and the smoke figure is `a live post-upgrade measurement (2026-07-07 UX review ...),
  3 fixtures × ~$0.12 = ~$0.37`.
- `AGENTS.md:273`: `--subset smoke   # ~$0.35-0.40 under Sonnet 5, grounding only`; `:274`: `~$0.30-0.40, all 4
  rubrics × 3 fixtures`. `docs/dev/architecture.md:980`: `~$0.30-0.40 per full run under Sonnet 5`.
- `CHANGELOG.md:5544`: `measured ~$0.37 total / ~$0.12 per fixture in the 2026-07-07 UX review`; the F-20
  entry (`CHANGELOG.md:5545-5549`) lists `evals/README.md`'s Tuning-tab 2×-cost gate estimate and the
  dashboard Quality-tab copy (`dashboard.html`: "help text, `updateCost()`, the `confirm()` estimate
  string"); it does not name the dashboard's Tuning strings.
- No hit in `docs/wiki/`, `docs/user/`, `README.md`, `CLAUDE.md`, `commands/` (`commands/eval.md:8` names
  the smoke command with no figure).
- `dashboard/templates/dashboard.html:2858` states a different thing: `(~$0.30) against this fixture's
  corpus` for the Annotate "Run this fixture" button (one real fixture, full subset). Not part of this
  defect; see Inferred.

How the Tuning run is built: `blueprints/diagnostics.py:1209` docstring `drives run_suite TWICE`, and the
worker at `blueprints/diagnostics.py:1322-1327` calls `_run("baseline", None)` then `_run("candidate",
overrides)`, each a full `run_suite(suite=suite, subset=subset, ...)`. So a Tuning smoke run is two Quality
smoke runs.

What a smoke and a full run call: `evals/runner.py:1010-1026` (`_select_rubrics`): `Smoke = grounding only;
full = every rubric`, `return all_rubrics` for full. `ls evals/rubrics` lists seven rubrics: `ats_format,
callback_likelihood, clarification_quality, grounding, iteration_quality, keyword_coverage, tone`. The copy
says "4 rubrics".

The runner's free estimate makes no model call: `evals/runner.py:3049-3069` prices the plan with
`estimate_spend`, prints it, and `return 0` at `:3068-3069` before `run_suite` is reached; `--estimate` is
defined at `evals/runner.py:2963-2972` ("exit 0 without a key or a client"). `estimate_spend`
(`evals/runner.py:1195`) reads `evals/catalog/costs.json` and the catalog entries and calls
`hardening.compute_call_cost`; `_call_plan` (`:1121`) counts calls from `_FIXTURE_CALLS` (`:1034`),
and `_FIXTURE_CALLS` is tied to a stubbed run by `tests/test_eval_spend.py` (its module docstring). The
`costs.json` token means are measured: `evals/catalog/costs.json` carries `"measured_on": "2026-10-31"` and a
`rows` count per kind.

Computed figures, commands run on this branch (scratch copy of the output at
`C:\Users\iam\AppData\Local\Temp\claude\s\836646682840\scratchpad\est.txt`):

```
$ PYTHONUTF8=1 python evals/runner.py --suite synthetic --subset smoke --estimate     (exit 0)
call kind                          calls  $ (floor)
analyze_extraction                     3     0.0276
analyze_synthesis                      3     0.1310
clarify                                3     0.0214
generate                               3     0.1256
judge_distinctiveness                  3     0.0035
judge_grade                            3     0.0340
total                                 18     0.3431
Will not load, no calls planned: corpus.

$ PYTHONUTF8=1 python evals/runner.py --suite synthetic --subset full --estimate      (exit 0)
analyze_extraction                     3     0.0276
analyze_synthesis                      3     0.1310
clarify                                3     0.0214
generate                               3     0.1256
iterate_clarify                        1     0.0160
judge_distinctiveness                  3     0.0035
judge_grade                           19     0.2155
total                                 35     0.5406
```

Arithmetic from those two outputs (not a separate measurement): a Tuning run is two runs of the same plan,
so Tuning smoke floor = 2 × 0.3431 = 0.6862 and Tuning full floor = 2 × 0.5406 = 1.0812.

Measured smoke cost on record: `evals/README.md:1164` and `CHANGELOG.md:5544` quote ~$0.37 total (about $0.12
a fixture) from the 2026-07-07 UX review; I did not re-measure it, and the review's raw rows are not
re-read here.

---

## Falsified

- "The Quality smoke figure ($0.35-0.40) is the stale one." The free estimate for exactly that plan is
  $0.3431 as a floor (retries and cache misses are not included, per `format_estimate`), and the one
  recorded measurement is ~$0.37. Both sit inside, or just under, the stated band.
- "Both smoke figures can be right." The Tuning run is two `run_suite` calls over the same subset
  (`blueprints/diagnostics.py:1322-1327`), so its cost cannot be below the one-run floor, $0.3431. $0.20 is
  below that.
- "The full-subset figures are consistent" (item 134 as filed): they are consistent with each other (about
  2×) and both stale. The copy's `$0.30` for full is below the smoke figure and below the full floor
  $0.5406.

---

## Inferred

- The Tuning smoke `$0.20` and the full figures predate the Sonnet 5 upgrade. Support: `CHANGELOG.md:8795`
  records the Tuning gate at `~$0.20 smoke / ~$0.60 full`, and `CHANGELOG.md:8829` records the Quality gate
  at `~$0.10 smoke / ~$0.30 full` (the Tuning figures are exactly twice those). The current Quality full
  `$0.30` is that pre-upgrade figure. The F-20 restatement (`CHANGELOG.md:5544-5549`) moved the Quality
  smoke figure to $0.35-0.40 and `evals/README.md:955` to $0.70-0.80 but did not reach the Tuning strings in
  `dashboard.html` or any full figure. This is a reading of the changelog, not a measurement; the git history of
  `dashboard.html` was not walked.
- The `$0.30` full figure and "4 rubrics" were last true when four rubrics existed; the three newer rubrics
  were added without the copy being restated. Not verified against the rubric files' history.
- The `~$0.30` at `dashboard.html:2858` (one real fixture, full subset) is probably also stale: the same
  estimate for the synthetic fixture `pm-senior` at full is $0.1711 (`python evals/runner.py --suite
  synthetic --fixture pm-senior --subset full --estimate`, exit 0). A real fixture in seed mode is not the
  same plan, so this is NOT verified and is left alone.

Gated surface check: `grep -niE 'dash|templates|blueprints|html' scripts/enforcement/blast_radius.py` returns
only a docstring line (`:46`, noting templates are curation-only) and the registry entry
`blueprints/corpus/_bp.py` (`:228`). `dashboard/templates/dashboard.html` and `blueprints/diagnostics.py` are
not gated surfaces, so no `docs/dev/blast-radius/` dossier is required.

---

## Falsification

A test that must fail on HEAD: `tests/test_dashboard_cost_copy.py` derives the Quality and Tuning smoke and
full floors from `evals.runner.estimate_spend` (catalog-priced, no key) and requires every figure the console
and the `/api/eval/run` docstring state to be at or above that floor, within 25% of it, with the Tuning
figure at least twice the Quality floor and full at least smoke.

- If it fails on HEAD for the Tuning smoke and the full figures: confirmed, build the fix.
- If it passes on HEAD: the copy is not wrong by this measure. Stop.

---

## The fix

Correct the wrong copy; no catalog derivation (the template is static HTML and has no catalog loaded, so a
derivation would be a new route plumbing change, not a one-line change).

| Site | Before | After |
|---|---|---|
| Quality smoke (`dashboard.html:1313`, `:2413`, `:2419`; `diagnostics.py:1051`) | $0.35-0.40 | unchanged |
| Quality full (`:1313`, `:2414`, `:2419`; `diagnostics.py:1051`) | $0.30, "4 rubrics" | ≈ $0.55, "every rubric" |
| Tuning smoke (`:2477`, `:2501`) | $0.20 | ≈ $0.70-0.80 |
| Tuning full (`:2478`, `:2501`) | $0.60, "4 rubrics" | ≈ $1.10, "every rubric" |

Left alone, and why: `AGENTS.md`, `CLAUDE.md` (the instruction forbids editing them; `AGENTS.md:274` has the
stale full figure `~$0.30-0.40 ... all 4 rubrics`: a finding for the owner); `docs/dev/architecture.md:980`
and `evals/README.md:1160` (outside the console copy; the same stale full figure, listed for the owner);
`dashboard.html:2858` (a different plan, see Inferred); no wiki page cites these figures.

---

## Acceptance bar

The new test fails before the fix and passes after, shown in the commit log (red commit, then fix commit);
`tests/test_dashboard_copy.py` and `tests/test_dashboard_routes.py` still pass; the full-subset figures are an
estimate floor, not a measured run, and the copy says so ("estimated"). A real full run has not been
measured: not verified.
