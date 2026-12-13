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
`C:\Users\<acct>\AppData\Local\Temp\claude\s\836646682840\scratchpad\est.txt`):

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

**Fix round 1 observations (review findings, each checked):**

- The first fix (`053ee43`) lost the space after `The "grounding` in the `dashQuality` help body, so it read
  `"groundingsignals" checkbox`. Seen in the failing test of `cc92ada`: `two words run together where the pieces
  join: ...'.55). The "grounding' + 'signals" checkbox ad'...` (the test joins the `'...' + '...'` pieces).
- The Tuning route with a fixture slug runs ONE fixture: `dashboard.html` (the Tuning click handler) sets
  `params.suite = 'real'; params.fixture = slug` when `slug` is non-empty, and `blueprints/diagnostics.py`
  runs `run_suite` with that `fixture_name`. A fixture's plan is fixed by `_call_plan` (`evals/runner.py:1121`):
  `_FIXTURE_CALLS["generate"]` (5 kinds) plus one `judge_grade` per rubric, plus `iterate_clarify` and one more
  `judge_grade` only when the fixture has `iteration_scenarios` and `iteration_quality` is in the subset. So any
  fixture's floor is one of two values. Commands (each exit 0, `--estimate`, synthetic fixtures):

```
data-scientist-junior smoke 6 calls 0.1144   full 11 calls 0.1711
pm-senior             smoke 6 calls 0.1144   full 11 calls 0.1711
sre-mid-level         smoke 6 calls 0.1144   full 13 calls 0.1984   (it has an iteration scenario)
anchor suite (3 fixtures)  smoke 18 calls 0.3431   full 35 calls 0.5406   (the same as synthetic)
```

  One-fixture A/B floors are twice those: smoke 0.2288, full 0.3422 to 0.3968.
- The Annotate "Run this fixture" confirm (`dashboard.html`, `Run the eval for fixture`) posts
  `{ suite: 'real', subset: 'full', fixture: slug, ... }` and `blueprints/diagnostics.py` calls `run_suite`
  without a `mode`, so it is a `generate`-mode, full-subset, one-fixture run: floor 0.1711 to 0.1984. Its copy,
  `~$0.30`, was above that (a 1.5x to 1.75x overstatement of a floor).
- Cost of deriving the figures per page load: `estimate_spend` over the three synthetic fixtures timed at about
  4.5 ms per call, mean of five warm calls in one process (`python -c` with `time.perf_counter`, run once; the
  first, cold call, which imports the runner, was not timed). It reads `costs.json`, one catalog entry per
  planned kind and one small `expected.json` per fixture.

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
- (Round 0 said the Annotate `~$0.30` was "a different plan" and left it alone. That was unsupported: the plan
  is structural, see Observed, fix round 1. Struck.)
- The 10% headroom is a judgment, not a measurement: the one measured smoke run (`~$0.37`, 2026-07-07) is
  about 8% over its floor ($0.3431), and 10% is that rounded up. For full there is no measured run, so
  the full headroom is an extrapolation of the smoke one (the run plan reports 13 of 24 extraction retries in the item 194 calibration; I did not re-read that
  log, and a retry's cost was not computed here). If a measured full run lands above the high end, the band is wrong, not the rule.

Gated surface check: `grep -niE 'dash|templates|blueprints|html' scripts/enforcement/blast_radius.py` returns
only a docstring line (`:46`, noting templates are curation-only) and the registry entry
`blueprints/corpus/_bp.py` (`:228`). `dashboard/templates/dashboard.html` and `blueprints/diagnostics.py` are
not gated surfaces, so no `docs/dev/blast-radius/` dossier is required.

---

## Falsification

A test that must fail on HEAD: `tests/test_dashboard_cost_copy.py` derives the cost bands for four kinds of
run (a suite, a suite A/B, one fixture, a one-fixture A/B) from `evals.runner.estimate_spend` (catalog-priced,
no key) and requires the console to carry exactly that table in one place, to read it at every site, to state no
figure of its own, and to say "from about". A second test joins the help text's pieces and fails where two
words run together.

- If it fails on HEAD: confirmed, build the fix. (Round 0 failed 3 of 5; round 1's red run, `cc92ada`, failed
  every table, site and help-text check.)
- If it passes on HEAD: the copy is not wrong by this measure. Stop.

---

## The fix

**Text, not derived at request time (decision and reason).** Round 0 corrected strings in place. Round 1 puts
every figure in ONE table in the template, `window.SARTOR_EVAL_COST`, read at every site through
`window.sartorEvalCost(kind, subset)`; the test recomputes the table from `estimate_spend`. The page does not
compute the figures per load: the one-fixture figures depend on a slug typed after the page is served, so a
render-time figure cannot be right for them without a new endpoint, and the static table costs nothing per
request (deriving it would cost about 4.5 ms warm per load, see Observed, and import the runner into the
dashboard route). The cost of the choice: re-measuring `costs.json` makes the table stale until someone edits
it; the test fails when that happens, which is the intended signal.

**How a band is chosen.** The estimate is a floor (it leaves out retries and cache misses). Low end = the floor
rounded UP to 5 cents. High end = the floor plus 10%, rounded UP to 5 cents. The 10% is the one measured
overhead (smoke, ~$0.37 against a $0.3431 floor, about 8%) rounded up; it is a judgment, and for full there
is no measured run (see Inferred). Wording at every site: "from about $A to $B", with "Estimated cost" in
captions and, in the help text, "estimates from the call plan, and retries add a little".

| Kind (site) | Floor | Band shown | Before |
|---|---|---|---|
| `run` smoke (Quality caption, confirm, help body, `/api/eval/run` docstring) | $0.3431 | $0.35 to $0.40 | $0.35-0.40 |
| `run` full (same sites) | $0.5406 | $0.55 to $0.60 | $0.30, "4 rubrics" |
| `tune` smoke (Tuning caption, confirm) | $0.6862 | $0.70 to $0.80 | $0.20 |
| `tune` full (same) | $1.0812 | $1.10 to $1.20 | $0.60, "4 rubrics" |
| `tuneOne` smoke (Tuning caption and confirm with a slug typed) | $0.2288 | $0.25 to $0.30 | $0.20 / $0.70-0.80 as shown |
| `tuneOne` full (same) | $0.3422 to $0.3968 | $0.35 to $0.45 | $0.60 / $1.10 as shown |
| `runOne` full (Annotate "Run this fixture" confirm) | $0.1711 to $0.1984 | $0.20 to $0.25 | ~$0.30 |

(`runOne` smoke, $0.15, is in the table for symmetry and is read by no site.) Round 0's "4 rubrics" and "3
fixtures" counts are gone: captions say "every fixture in the suite" and "every rubric that applies", since
`iteration_quality` grades only a fixture with an iteration scenario (1 of 3 now) and the counts go stale.

Also in round 1: the lost space after `The "grounding` in the help body is restored (`signals" checkbox`), and
the Tuning caption now follows the slug field (an `input` listener).

`evals/README.md` (Quick start line 44, the 2x gate sentence, the Cost table and footnote, and the "2 pipeline
calls" sentence) is corrected to the same bands and to the plan's real call counts (smoke 18, full 35).

**Owed by the owner (not edited: the instruction forbids `AGENTS.md` and `CLAUDE.md`; `architecture.md` was
held with them):**

- `AGENTS.md:274`: replace `# ~$0.30-0.40, all 4 rubrics × 3 fixtures (down from ~$1.50 pre-Sonnet-5; see
  evals/TUNING_LOG.md)` with `# from about $0.55 to $0.60, every rubric × 3 fixtures (down from ~$1.50
  pre-Sonnet-5; see evals/TUNING_LOG.md)`. `AGENTS.md:273` (`~$0.35-0.40`) is correct; "from about $0.35 to $0.40"
  would match the console's wording.
- `docs/dev/architecture.md:980`: replace `~$0.30-0.40 per full run under Sonnet 5` with `from about $0.55 to
  $0.60 per full run under Sonnet 5`.

No wiki page cites these figures (grep, no hit).

---

## Acceptance bar

The new test fails before the fix and passes after, shown in the commit log (red commits `441afe3` and
`cc92ada`, fix commits `053ee43` and the round 1 fix); `tests/test_dashboard_copy.py` and
`tests/test_dashboard_routes.py` still pass; every console cost string says "from about" and none states a
figure of its own. The full-run bands are estimates, not a measured run: not verified, and the one place a
real run would settle it is a measured full run costing more than $0.60 (or one-fixture more than $0.25).
