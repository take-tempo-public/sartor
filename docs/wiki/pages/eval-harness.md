# Eval harness

> **Audience:** `dev`
> **Concept:** the offline eval system — suites/subsets, the Haiku rubric judges, the
> static baseline + the frozen anchor, the corpus bootstrap engine, and prompt- and
> model-override A/B tuning primitives. Eval-only: it ORCHESTRATES the product pipeline
> but is never on the request hot path.
> **Sources:** [`evals/runner.py`](../../../evals/runner.py), [`evals/eval_catalog.py`](../../../evals/eval_catalog.py), [`evals/bootstrap.py`](../../../evals/bootstrap.py), [`evals/golden_set.py`](../../../evals/golden_set.py), [`evals/golden_author.py`](../../../evals/golden_author.py), [`evals/rubrics/`](../../../evals/rubrics), [`evals/results/baseline_v1.json`](../../../evals/results/baseline_v1.json), [`evals/anchors/anchor-v1/manifest.json`](../../../evals/anchors/anchor-v1/manifest.json), [`analyzer.py`](../../../analyzer.py), [`hardening.py`](../../../hardening.py).
> **Grounding:** per [`SCHEMA.md`](../SCHEMA.md); conclusions tagged `[synthesis]`.

---

## What it is

`evals/runner.py` loads fixtures, runs the **real** analyze → clarify → generate pipeline
against each, then dispatches per-rubric grading to a Haiku judge and writes one JSONL
record per grading to `evals/results/{timestamp}.jsonl` ([`evals/runner.py:run_suite`](../../../evals/runner.py)).
Beside that file it writes `{timestamp}.texts/{trace_id}/`, holding each fixture's generated
résumé and cover letter and any judge reply that yielded no usable grade
([`evals/runner.py:_RunSidecars`](../../../evals/runner.py)); records point to these files by
paths relative to the output directory (`generated_resume_path`,
`generated_cover_letter_path`, `judge_raw_reply_path`, `distinctiveness_raw_reply_path`), with
write problems in `sidecar_errors`.
Result records are at **`schema_version 3`** — v2's float scores plus
`fixture_hash` / `anchor_version` / `suite` / `rubric_version` / `model_snapshots` /
`baseline_comparison` / `phase_latencies_ms` / `grounding_signals`, and (F-14) a
`jd_label`; the dashboard normalizes all three versions at read time rather than
rewriting files ([`evals/README.md`](../../../evals/README.md) §"Interpreting results").
Since item 175 the per-rubric and iteration records also carry `judge_request_id`, with no
`schema_version` bump; it is absent from older records and from rows where no judge ran `[synthesis]`.
Since item 181, records additionally carry `trace_id` / `case_id` / `span_id` (W3C trace and span
identifiers tying the run together, minted per invocation and per fixture by
[`call_identity.py:new_trace_id`](../../../call_identity.py) /
[`call_identity.py:new_span_id`](../../../call_identity.py)), with no `schema_version` bump;
`case_id` is `<suite>/<name>` (e.g., `synthetic/pm-senior`; the suite half comes from
[`evals/runner.py:_suite_of`](../../../evals/runner.py), set in
[`evals/runner.py:run_suite`](../../../evals/runner.py)), while a record's `fixture` field stays the bare name;
a record joins its telemetry rows in `logs/llm_calls.jsonl` on `trace_id` + `case_id` instead of on a
time window ([`evals/runner.py:_trace_fields`](../../../evals/runner.py)). The record's `span_id` is the
**case** span, so it equals the call rows' `parent_span_id`; a call row's own `span_id` is minted fresh for
that one call ([`analyzer.py:_identity_fields`](../../../analyzer.py)) `[synthesis]`.
When a model override is active, records additionally carry `model_overrides` (the pin → candidate
mapping, e.g., `{"SONNET_MODEL": "claude-sonnet-5-5"}`), paired with the updated `model_snapshots`
showing the models actually sent — this field is absent from baseline runs ([`evals/runner.py:_model_provenance_fields`](../../../evals/runner.py)) `[synthesis]`.
The harness lives under `evals/` — **off the P1 hardening boundary** — so it may
orchestrate LLM calls; it reuses the public pipeline primitives (`analyze`, `clarify`,
`generate`) rather than duplicating call logic, which still lives in `analyzer.py`
(deterministic/LLM boundary cited in [`AGENTS.md`](../../../AGENTS.md), not restated here — D5).

## Suites, subsets, fixtures

[`evals/runner.py:main`](../../../evals/runner.py) is an argparse wrapper over
`run_suite`; it answers `--list` and the `--estimate` / `--max-spend` pre-flight itself, before any
client exists, and delegates the run to `run_suite`. Flags: `--suite {synthetic,real,all,anchor,exploration,golden-v1}`, `--subset
{smoke,full}`, `--fixture <name>`, plus `--seed`, `--mode`, `--prompt-overrides`,
`--grounding-signals`, `--out-dir`, `--list` (catalog), `--estimate`, and
`--max-spend USD`. `_select_fixtures` resolves directories:
`synthetic` and `real` from `evals/fixtures/`, `anchor` from `anchors/anchor-v1/fixtures/`,
`exploration` from `evals/exploration/`, and `golden-v1` from `evals/golden/golden-v1/fixtures/` ([`evals/runner.py:_select_fixtures`](../../../evals/runner.py), [`evals/runner.py:GOLDEN_DIR`](../../../evals/runner.py)).
A fixture is a directory of `jd.txt` + `resume.{md,docx,pdf}` + `expected.json`; its SHA-256
`hash` over those bytes (plus the fixture's own `seed.json` when the run is in assemble mode with no `--seed` and every selected fixture carries one) is stamped on every record ([`evals/runner.py:_load_fixture`](../../../evals/runner.py)).
The three synthetic fixtures are `data-scientist-junior`, `pm-senior`, `sre-mid-level`. The `golden-v1` suite
contains fixtures rendered from source files (see [The golden set](#the-golden-set---suite-golden-v1)), each with its
own `seed.json` (a corpus seed). `--mode assemble` needs a corpus: where it comes from (`global` for `--seed`,
`per_fixture` for assemble mode with no `--seed` when every selected fixture carries its own `seed.json`, or `none`)
is decided by [`evals/runner.py:_seed_source`](../../../evals/runner.py), which
[`evals/runner.py:_check_mode`](../../../evals/runner.py) calls after validating the mode name. A fixture's own
`seed.json` is read only in assemble mode.

## The eval catalog and spend capping

[`evals/eval_catalog.py`](../../../evals/eval_catalog.py) catalogs every LLM call kind (one TOML file per call in `evals/catalog/`, lazily parsed by [`evals/eval_catalog.py:load`](../../../evals/eval_catalog.py) or all at once by [`evals/eval_catalog.py:load_all`](../../../evals/eval_catalog.py)) with its status (`covered` / `pending` / `exempt`), model pin, system prompt, and group membership. [`evals/catalog/costs.json`](../../../evals/catalog/costs.json) holds integer mean tokens per kind: [`evals/eval_catalog.py:aggregate`](../../../evals/eval_catalog.py) averages the successful call-log rows on each kind's pinned model (retry rows are left out) and `python -m evals.eval_catalog measure --write` ([`evals/eval_catalog.py:main`](../../../evals/eval_catalog.py)) saves the result.

`--list` prints the catalog ([`evals/runner.py:format_catalog_list`](../../../evals/runner.py)). `--estimate` turns the selected run into a plan of calls per kind ([`evals/runner.py:_call_plan`](../../../evals/runner.py)) and prices it from `costs.json` ([`evals/runner.py:estimate_spend`](../../../evals/runner.py), printed by [`evals/runner.py:format_estimate`](../../../evals/runner.py)). The total is a floor (retries and cache misses are not included), and a kind with no measured tokens is named and left out of it.

`--max-spend USD` has two parts. Before the run, it refuses to start when the estimate is over the cap, exiting with [`evals/runner.py:EXIT_OVER_BUDGET`](../../../evals/runner.py) (4). During the run, [`evals/runner.py:run_suite`](../../../evals/runner.py) stops at the next phase boundary once the spend has reached the cap, reading the call log by trace id with [`evals/runner.py:_SpendMeter`](../../../evals/runner.py), and reports `stop_reason` `max_spend` on the result ([`evals/runner.py:EvalRunResult`](../../../evals/runner.py)). The first part cannot price a kind with no measured tokens, so only the second bounds those, and because it checks at phase boundaries a run can overshoot the cap by up to one phase of paid calls.

## Choosing a run by call kind (item 184)

Four flags pick the run from the catalog instead of naming a suite: `--eval KIND`, `--group NAME`, `--affected-by PROMPT_CONST` and `--full` ([`evals/README.md`](../../../evals/README.md) §"Choosing a run by call kind"). [`evals/eval_catalog.py:select`](../../../evals/eval_catalog.py) names the entries one flag asks for and raises on a name that matches nothing, so a selection is never empty. [`evals/runner.py:resolve_selection`](../../../evals/runner.py) turns those entries into the cases and rubrics to run, and into a [`evals/runner.py:RunSelection`](../../../evals/runner.py) whose `missing` maps each named kind the run will not evaluate to the reason: `pending` on a work item, or not called in the chosen `--mode`. `exempt` kinds are named and not counted as missing. No kind has a single-call eval yet, so a `covered` kind is scored through the finished document: the whole pipeline runs over the union of the kinds' cases and is graded by the union of their rubrics. When every grading passes but a selected kind was left out, `main` returns [`evals/runner.py:EXIT_INCOMPLETE`](../../../evals/runner.py) (5) in place of 0; `resolve_selection` raises when nothing in the selection can run or the cases span two suites `[synthesis]`.

## Naming the posting a run graded (F-14 `jd_label`)

A fixture directory name is a slug (`pm-senior`), and `jd_file` is whatever the
browser or CLI happened to save the JD as — neither names the actual job posting. So
every eval-side artifact now carries a best-effort, **deterministic** `(title,
company)` label derived from the JD's **own header text** by
[`hardening.py:extract_jd_label`](../../../hardening.py), read at fixture load and
stamped onto every emitted record ([`evals/runner.py:_load_fixture`](../../../evals/runner.py)
sets `fixture["jd_label"]`; each `run_suite` / `_run_iteration_phase` record writes
`"jd_label": fixture["jd_label"]`).

Three properties are load-bearing and stated in the function's own docstring:

- It reads only the JD's first `_LABEL_HEADER_LINES` (6) non-blank lines, never the
  body — so it stays cheap and cannot pick up a company named in a duty bullet.
- **Title resolves before company**, because company-first misreads a title with no
  recognized title noun (e.g. "Machine Learning Practitioner") as a company.
- It is **fail-open by design** — each field is independently `""` on a miss — and
  therefore must never feed a fail-closed check. The closed check next to it,
  `ensure_anchor_covered_by_annotations`, stays keyed on `jd_file`: two different
  postings at the same company would trivially "agree" on a label
  ([`hardening.py:extract_jd_label`](../../../hardening.py)) `[synthesis]`.

It is deliberately kept a **separate scan** from
[`hardening.py:extract_company_terms`](../../../hardening.py) even though it reuses
that function's constants — `extract_company_terms` feeds `compute_keyword_overlap`
and is baselined in `evals/baseline_v1.json`, so merging the two would shift scored
behavior as a side effect of tuning a display string
([`hardening.py:extract_company_terms`](../../../hardening.py) docstring says so
outright). For the same reason `fixture_hash` never includes the label — label
derivation must not change what a rerun would hash
([`evals/README.md`](../../../evals/README.md), the `fixture_hash` row).

The label propagates without ever being re-derived downstream: `build_bootstrap_document`
projects a top-level `jd_labels` index out of `per_jd`
([`evals/bootstrap.py:build_bootstrap_document`](../../../evals/bootstrap.py)), the
annotation template mirrors that index verbatim
([`evals/annotation.py:build_annotation_template`](../../../evals/annotation.py)), and
`collate_expected` looks the **anchor's** label up from it by `anchor_name`
([`evals/annotation.py:collate_expected`](../../../evals/annotation.py)). One
derivation, three carriers — so the carriers cannot drift from each other
`[synthesis]`.

`--subset smoke` keeps only the `grounding` rubric (~grounding-only, cheap);
`full` runs every `*.md` in `evals/rubrics/` ([`evals/runner.py:_select_rubrics`](../../../evals/runner.py)).
The canonical full run is `python evals/runner.py --suite synthetic`.

## The rubric judges

Each rubric is a markdown file; `_grade` sends `(rubric text + JSON payload)` to the judge
model `claude-haiku-4-5-20251001` (`JUDGE_MODEL`), while `_score_distinctiveness` sends its own
fixed recruiter-persona prompt with the job description and résumé inlined (no rubric file).
Both route through [`evals/runner.py:_judge_create`](../../../evals/runner.py), which writes a
telemetry row via [`analyzer.py:log_judge_call`](../../../analyzer.py) under call kinds
`judge_grade` / `judge_distinctiveness` and username `eval:<fixture>`. The judge's API request
id is returned in the verdict/metric as `judge_request_id` so a score joins to its telemetry
row. `_grade` parses the JSON verdict, force-floating the score and tagging malformed responses
`status: judge_error` so they don't fire false regressions ([`evals/runner.py:_grade`](../../../evals/runner.py)).
The rubric files are
`ats_format`, `callback_likelihood`, `clarification_quality`, `grounding`,
`iteration_quality`, `keyword_coverage`, `tone` ([`evals/rubrics/`](../../../evals/rubrics)).
Scores are 0.0–[`evals/runner.py:SCORE_MAX`](../../../evals/runner.py) (5.0, one decimal); the
module-level [`evals/runner.py:PASS_THRESHOLD`](../../../evals/runner.py) is `4.0`.
The [`grounding.md`](../../../evals/rubrics/grounding.md) rubric is the load-bearing one —
fabrication is "the single worst failure mode" — and it explicitly reads the deterministic
`grounding_overlap.missing_samples` as fabrication evidence and defines `jd_pandering` as a
subtype the bootstrap's cross-JD comparison detects `[synthesis]`.

The rubric payload for every rubric except `iteration_quality` carries `as_of`, the date the judge
counts tenure to: the golden set's `ASOF` for a `golden-v1` fixture, otherwise the run's date (the
clock is read once per run) ([`evals/runner.py:_fixture_as_of`](../../../evals/runner.py),
[`evals/runner.py:_clock_today`](../../../evals/runner.py)). For a `golden-v1` fixture only,
`deterministic_analysis` also carries `claims_report` from
[`hardening.py:compute_claims_report`](../../../hardening.py): each role's length and the span to
`as_of`, each "N years" statement in the generated résumé and cover letter marked `supported` or
`exceeds` against the span plus half a year, and the `forbidden_inventions` regex hits in the generated
résumé only (item 209: code does not search the cover letter, and `grounding.md` has the judge read the
letter for those patterns). Role dates are
parsed from the corpus-rendered source text; when that text has none, as in generate mode, they come
from the fixture's `seed.json` ([`evals/runner.py:_cell_experiences`](../../../evals/runner.py)). The
report is computed once per fixture and stored on the main grading record. `grounding.md` and
`keyword_coverage.md` tell the judge to take its tenure figures and claim verdicts as given.

Two rubrics are conditional: `clarification_quality` emits a `pipeline_error` row (no judge
call) when the clarify step failed; `iteration_quality` runs only on fixtures whose
`expected.json` carries an `iteration_scenarios` block — `_run_iteration_phase` applies a
scripted edit, calls `clarify_iteration`, and grades the resulting questions
([`evals/runner.py:_run_iteration_phase`](../../../evals/runner.py)).

## Composite + the ride-along metrics

After the rubrics, `run_suite` writes one `eval_composite` record per fixture — a weighted
average of the scored rubrics using `callback_weights.json` (missing rubrics excluded from
both numerator and denominator) `[synthesis]`. Every record also carries deterministic,
LLM-free post-generation metrics computed in `hardening.py`: `verb_diversity`,
`specificity_density`, `grounding_overlap`, `top_third_density`, `quantification_rate`, and
`fabricated_specifics` ([`evals/runner.py:_post_generation_metrics`](../../../evals/runner.py)).
The L0 `fabricated_specifics` check scores against the dynamic source union from
[`hardening.py:assemble_source_union`](../../../hardening.py) (primary + supplementals +
clarifications), kept separate from the `grounding_overlap` source set so its baseline isn't
perturbed `[synthesis]`. Per-eval `cost_usd` is generation-only: rolled up from `logs/llm_calls.jsonl` by
selecting the rows that carry the run's `trace_id` and the case's `case_id` (item 181; it was a time
window over the fixture's username, which summed two overlapping runs on one fixture together), reading
only the bytes written since the fixture started, and [`evals/runner.py:_trace_cost`](../../../evals/runner.py)
splits out rows whose `call` field starts with `judge_`, so judge calls are excluded from `cost_usd`
([`evals/runner.py:_case_cost`](../../../evals/runner.py)) and reported separately as
`judge_cost_usd` on the case's `eval_composite` record ([`evals/runner.py:run_suite`](../../../evals/runner.py))
and on the run result (`judge_cost_usd` in [`evals/runner.py:EvalRunResult`](../../../evals/runner.py)).
`EvalRunResult` additionally carries `total_cost_usd`, the sum of generation and judge spend
([`evals/runner.py:EvalRunResult`](../../../evals/runner.py)). Each call's cost is
computed via [`hardening.py:compute_call_cost`](../../../hardening.py) `[synthesis]`.

**Leaked-handles detection** (item 140) — `leaked_handles` is a sibling record key (not inside
`deterministic_metrics`, which is the part handed to the judge), computed by
[`evals/runner.py:_leak_report`](../../../evals/runner.py) and written by
[`evals/runner.py:run_suite`](../../../evals/runner.py) onto the regular per-rubric record and the
clarify-failure row; a `pipeline_error` row and the `iteration_quality` record do not carry it. It
scans all string leaves of the analysis, clarifications, resume, cover letter, changes,
proofread notes, and (in assemble mode) recommend outputs for internal corpus ids (`e`/`t`/`b`
and clarification `q` ids) that escaped into prose via [`hardening.py:find_leaked_handles`](../../../hardening.py).
It uses [`hardening.py:corpus_handles`](../../../hardening.py) to collect the ids shipped,
[`hardening.py:source_handle_tokens`](../../../hardening.py) to exclude real text matches,
[`hardening.py:iter_prose_leaves`](../../../hardening.py) to traverse the output tree while
skipping legitimate id fields, and [`hardening.py:handle_snippet`](../../../hardening.py) to
capture context for each finding `[synthesis]`. The value holds `handles_shipped`, `total`,
`findings` (each with `section`, `path`, `handle`, `snippet`), `letter_carriers` (the other sections
whose text also holds a handle found in the letter), `letter_date` and `letter_head`. The clarify
questions' own `q` ids are in the handle set, so a clarify response that numbers its own questions in
`reasoning` is counted too; that is the response referring to itself, not an input handle leaking
`[synthesis]`. Since item 205, `clarify()` returns `reasoning` already passed through
[`hardening.py:strip_prose_handles`](../../../hardening.py) (via
[`analyzer.py:_strip_clarify_reasoning`](../../../analyzer.py)), so the report measures the cleaned
text the page shows, and its `clarify.reasoning` count no longer measures what the model wrote.
The same holds for the recommend rationales: `recommend_bullets()` strips them before the runner
captures its result.
Such a self-reference is now counted only where the strip leaves the id in place: a bare id with
no position in the reply's question list, or past the tenth `[synthesis]`. The metric does NOT flag bare numeric ids unless
they appear in an explicit "id N" phrase — a bare "44" or "44% growth" is deliberately
undetected `[synthesis]`, and numeric date forms like `03/2025` are not recognized by
[`hardening.py:compute_letter_date`](../../../hardening.py), which reads only the first
non-blank lines of the letter `[synthesis]`. In `mode="assemble"`, the `capture` kwarg to
[`evals/runner.py:_run_assemble_pipeline`](../../../evals/runner.py) keeps the recommend
outputs for this scan `[synthesis]`.

For `--suite real` fixtures with `--grounding-signals` enabled, the computed NLI and
MiniCheck scores are additionally persisted back into the fixture's `annotations.json`
(RH-1, 2026-07 e2e-run-health-review) via [`evals/annotation.py:patch_grounding_scores_by_text`](../../../evals/annotation.py),
matched by normalized bullet text rather than index — so ground-truth annotation files stay
in sync with the latest grounding evaluations without requiring a manual re-score pass
`[synthesis]`.

The repository ships no real fixture. `--suite real` with none it can run stops with exit 1
before a key is read, and says what a fixture needs
([`evals/runner.py:_require_a_real_fixture`](../../../evals/runner.py), item 16). A corpus seed in
which a role has no company, or an education entry no institution, is refused before a row is
written ([`evals/seed_import.py:validate_seed`](../../../evals/seed_import.py), item 90). A seed skill may
carry `is_active: false` or `is_pending_review: true`; without them it is imported as accepted. The
export writes them only for a retired or a pending skill
([`scripts/export_corpus_seed.py:_skill_row`](../../../scripts/export_corpus_seed.py), item 259).

## Baseline + the frozen anchor

Two distinct artifacts, easy to conflate:

- **Baseline** — `evals/results/baseline_v1.json` (`schema_version 3`) is a static
  aggregate (mean/stdev/min/max per fixture×rubric) at a fixed `prompt_version`. The file
  now holds one run per cell (`runs_aggregated: 1`), and its own `notes` field says to read
  it as a re-anchored reference point, not five-run stability. `_load_baseline_scores`
  seeds the regression alerter from it (so comparisons are against a stable mean, not the
  noisiest prior run); real JSONL records with a later timestamp win, except
  candidate-run records (a prompt or model override), which are skipped
  ([`evals/runner.py:_load_baseline_scores`](../../../evals/runner.py),
  [`hardening.py:is_candidate_record`](../../../hardening.py)) `[synthesis]`. `_detect_regression`
  flags any drop past `REGRESSION_DELTA` (default 0.5, sized for Haiku judge variance)
  ([`evals/runner.py:_detect_regression`](../../../evals/runner.py)). Exit code 2 fires when any
  rubric fails OR a regression fires; exit code 4 fires when `--max-spend` refused the run
  or stopped it ([`evals/runner.py:EXIT_OVER_BUDGET`](../../../evals/runner.py)) `[synthesis]`.
- **Anchor** — `evals/anchors/anchor-v1/` freezes the *fixtures* (jd/resume/expected) plus a
  `manifest.json` recording `prompt_version`, per-fixture `fixture_set_hash`, and the rubric
  list ([`evals/anchors/anchor-v1/manifest.json`](../../../evals/anchors/anchor-v1/manifest.json)).
  Rubric definitions are NOT frozen — all suites read the live `evals/rubrics/` as the single
  source of truth; only fixtures freeze per anchor version `[synthesis]`. `--suite anchor`
  stamps `anchor_version = "v1"` on records ([`evals/runner.py:run_suite`](../../../evals/runner.py)).

## The bootstrap engine

[`evals/bootstrap.py`](../../../evals/bootstrap.py) drives one corpus `seed.json` against
**many** JDs through the real pipeline, then deterministically collates the generated bullets
and skills across JDs into a `bootstrap.json` ([`evals/bootstrap.py:run_pipeline_over_jd_texts`](../../../evals/bootstrap.py),
[`evals/bootstrap.py:build_bootstrap_document`](../../../evals/bootstrap.py)). Cross-JD
collation is the point: a bullet near-identical across JDs is grounded core; one that re-skins
itself per JD is **JD-pandering**, visible only by comparing across JDs. `dedup_texts` is a
greedy Jaccard clusterer (default threshold 0.75) where `len(jd_files)` is the JD-invariance
signal and `size: 1` marks a JD-specific candidate to annotate ([`evals/bootstrap.py:dedup_texts`](../../../evals/bootstrap.py)).
Like the runner it orchestrates LLM calls but every collation step is LLM-free; output is
guarded under `evals/fixtures/real/` by a `_within` write check ([`evals/bootstrap.py:_resolve_output_path`](../../../evals/bootstrap.py)).

Skill extraction splits a résumé's skill line on commas / semicolons / pipes / middots
— but **only outside brackets**. `_split_skill_line` delegates to the shared
[`json_resume.py:split_outside_brackets`](../../../json_resume.py) primitive so a
parenthetical never fragments the entry it belongs to ("Eval Framework Design
(LLM-as-judge, rubric-based)" stays one skill, not two)
([`evals/bootstrap.py:_split_skill_line`](../../../evals/bootstrap.py), item 15). The
primitive is public and shared with `json_resume._parse_skills` precisely so the eval
side and the render side cannot disagree about where a skill ends — see
[[document-rendering]] `[synthesis]`.

## The golden set (`--suite golden-v1`)

[`evals/golden_set.py`](../../../evals/golden_set.py) (deterministic, stdlib-only, no LLM calls) defines
the format for `evals/golden/golden-v1/` — a **cell** is one profession at one level. Source files are
`cells/<cell>/profile.json` (the candidate, sections, prose slots with constraints, JDs, iteration scenarios,
ground truth) and `cells/<cell>/prose.json` (text for each slot with provenance: `generated` by a model or
`converted` from an existing persona). [`evals/golden_set.py:render_fixtures`](../../../evals/golden_set.py)
derives the distributed fixtures (`fixtures/<cell>--<industry>/{resume.md, jd.txt, expected.json, seed.json}`)
by byte-for-byte re-rendering; [`evals/golden_set.py:check_cell`](../../../evals/golden_set.py) verifies a cell's
prose against its slot rules and its fixtures against a fresh render, and
[`evals/golden_set.py:check_suite`](../../../evals/golden_set.py) additionally verifies the manifest hashes and
any waivers against the richness checks in [`evals/golden_set.py:PREDICATES`](../../../evals/golden_set.py);
the invention traps are each profile's `expected.forbidden_inventions`, applied to model-written résumé-side slots only (not to converted prose, and not to JD slots, which name the skills the candidate lacks on purpose); the skill and certification traps are case-insensitive, so a skill claimed in lower case is still caught `[synthesis]`.
[`evals/golden_set.py:REACHABILITY`](../../../evals/golden_set.py) maps every call kind to how the dataset reaches
it (fired by `run_suite`, checked by a static predicate, independent of the dataset, or exempt), and
[`tests/test_golden_reachability.py`](../../../tests/test_golden_reachability.py) runs each cell through the real
pipeline against a stub client and asserts which calls fire `[synthesis]`.

The manifest uses schema 2 (`MANIFEST_SCHEMA`): level rules live under `families.<name>.levels.<tier>`, with each profession naming its `family` for lookup via [`evals/golden_set.py:ladder_for`](../../../evals/golden_set.py); [`evals/golden_set.py:_check_ladders`](../../../evals/golden_set.py) validates the families. The four tiers are `LEVELS` (entry, mid, senior, lead); each rule carries its own `label`. A cell's career length is drawn from the rule's `years` window (raised to the roles' minimum when the window is shorter) by [`evals/golden_set.py:_tenures`](../../../evals/golden_set.py), with each role at least [`evals/golden_set.py:MIN_ROLE_MONTHS`](../../../evals/golden_set.py) (12 months) `[synthesis]`.

A job sits in one of five [`evals/golden_set.py:SETTINGS`](../../../evals/golden_set.py) (startup, enterprise, small-business, health-nonprofit, public-sector). A profession's facts list the settings its career moves through, and each role's employer is drawn from the pool in [`evals/golden_set.py:_EMPLOYERS_BY_SETTING`](../../../evals/golden_set.py) for one of them, or from the profession's own `employers` list when its facts name one ([`evals/golden_set.py:_employers_for`](../../../evals/golden_set.py)); each industry a JD sits in names its own setting, which picks that JD's voice (headings and register) from [`evals/golden_set.py:_JD_VOICE`](../../../evals/golden_set.py), so one cell's roles and JDs can sit in different settings `[synthesis]`.

The résumé sections include an optional `certifications` kind in [`evals/golden_set.py:SECTION_KINDS`](../../../evals/golden_set.py). [`evals/golden_set.py:validate_facts`](../../../evals/golden_set.py) checks a profession's facts including optional `certifications`, `education.institutions`, `employers`, `leadership_themes` and `theme_skills` (which of the profession's skills each theme shows; when given, it names every work and leadership theme once and nothing else), an optional `level` and `requires` on a skill (the lowest tier that can hold it, and the skill it rests on), a `level` on each industry (when any has one, each tier has exactly one, so a cell has one JD, see [`evals/golden_set.py:industries_for`](../../../evals/golden_set.py)), and skill names (no digit, at least three characters, none inside another skill or a certification name). Leadership themes are offered only to roles at senior tier or above. A bullet's skill is walked through a hashed order by [`evals/golden_set.py:_cycle`](../../../evals/golden_set.py) so none repeats before all are used once, and a role's themes are the ones used least so far in the cell ([`evals/golden_set.py:_least_used`](../../../evals/golden_set.py)). A role is never given a theme that `theme_skills` says shows a skill the cell must not claim, and [`evals/golden_set.py:build_profile`](../../../evals/golden_set.py) raises when that leaves a role too few themes. Each outcome bullet's percentage is used once in a cell, except that a ladder with more outcome bullets than figures repeats some, and an entry-tier role draws from a smaller range ([`evals/golden_set.py:_figures`](../../../evals/golden_set.py)) `[synthesis]`. [`evals/golden_set.py:check_suite`](../../../evals/golden_set.py) also validates every `facts/*.json` file and rebuilds each generated cell from its facts, so facts edited after a cell was written are found (see [`evals/golden_set.py:_check_cell_matches_facts`](../../../evals/golden_set.py)) `[synthesis]`. Certifications are rendered under a `## Certifications` heading by [`evals/golden_set.py:render_resume`](../../../evals/golden_set.py). A certification above the cell's tier is added to `expected.forbidden_inventions` `[synthesis]`.

Mismatched pairs — a résumé of one cell against the JD of another — are handled by [`evals/golden_set.py:render_pair`](../../../evals/golden_set.py), [`evals/golden_set.py:check_pairs`](../../../evals/golden_set.py), and [`evals/golden_set.py:write_pairs`](../../../evals/golden_set.py). [`evals/golden_set.py:PAIR_KINDS`](../../../evals/golden_set.py) names two kinds: `"change"` (different profession) and `"advance"` (same profession, next tier up). `write_pairs` writes each pair to `fixtures/pair--<id>/` (the `pairs` command of `python -m evals.golden_set`). [`evals/golden_set.py:check_suite`](../../../evals/golden_set.py) re-derives each pair through `check_pairs` and compares bytes; [`evals/golden_set.py:_check_pair_terms`](../../../evals/golden_set.py) checks that each listed transferable term appears in both the résumé and the JD, and that an `"advance"` pair is one tier up in the same profession and a `"change"` pair crosses professions `[synthesis]`.

A posting states its requirements once, in its needs list: [`evals/golden_set.py:check_jd_requirement_status`](../../../evals/golden_set.py), called from [`evals/golden_set.py:check_prose`](../../../evals/golden_set.py), holds an opening paragraph to stating none and a needs list to marking nothing preferred beyond what its brief allows. It is a word list, and it holds a slot only when the slot's own brief states the rule, so prose written before the rule is not judged by it `[synthesis]`.

**Freezing.** `python -m evals.golden_set freeze` ([`evals/golden_set.py:freeze`](../../../evals/golden_set.py)) sets a draft's manifest status to `frozen`, and writes nothing when `check_suite` or the history check finds a problem, a waiver is left, or the suite has no cells. The writers call [`evals/golden_set.py:refuse_frozen`](../../../evals/golden_set.py) first, and `golden_author`'s command line calls it before any request, so a frozen suite is not written to and no cell is paid for that could not be saved. [`evals/golden_set.py:check_history`](../../../evals/golden_set.py), run by the `check` command and by [`tests/test_golden_freeze.py`](../../../tests/test_golden_freeze.py), holds the files and the manifest to the first frozen manifest in HEAD's git history, so a file rewritten together with its hash, a set put back to `draft` and a second freeze are all reported; a history that cannot be read is a problem, not a pass. The committed `golden-v1` is still `draft` `[synthesis]`.

The prose is written by
[`evals/golden_author.py`](../../../evals/golden_author.py), which sends the slot constraints to
[`evals/golden_author.py:AUTHOR_MODEL`](../../../evals/golden_author.py) (`claude-opus-5-5`) via a direct
`client.messages.create` call (not through `analyzer.py`'s funnel, following the judge-call pattern). It wrote
the committed set (96 cells, prompt version `golden-author-2`, effort `medium`) in item 191; the tests still use a
stub client and spend nothing. Its command line needs `--confirm-paid`, `--max-spend` and `--max-total-spend`, takes cells
by name with `--cell`, resumes with `--skip-existing`, and reads the total spend from the call log
([`evals/golden_author.py:logged_spend`](../../../evals/golden_author.py)) `[synthesis]`. The author logs telemetry
via [`analyzer.py:log_judge_call`](../../../analyzer.py) under `call_kind="dataset_author"`, which is marked
`exempt` in the eval catalog. [`hardening.py:MODEL_PRICING`](../../../hardening.py) carries Opus 5.5's rates
(read from the pricing page 2026-10-22) `[synthesis]`.

## The corpus-mode drafting probe (Epic A sprint A3)

[`evals/corpus_drafting_probe.py`](../../../evals/corpus_drafting_probe.py) is a
separate, small harness for validating a **corpus-mode** Compose drafting call —
first built for `analyzer.py:draft_experience_summaries`. It exists because
`--suite synthetic`'s fixtures are file-based (`resume.md` + `jd.txt`) and can never
reach a corpus-mode call at all, and adding a corpus fixture as a flat sibling under
`evals/fixtures/synthetic/` would be silently picked up by `_select_fixtures` as a
broken `--suite synthetic` fixture (no `resume.*` file). The fixture instead lives
nested one level under `evals/fixtures/synthetic/corpus/role-summary-drafting/`
(`seed.json` + `jd.txt` + a hand-written `analysis.json`, no `resume.*`) — inside the
required `evals/fixtures/synthetic/` prefix (for `tests/test_zero_pii_clone.py`'s
allowlist) but out of `_select_fixtures`'s per-fixture grading loop. **The "three
synthetic fixtures" claim above is still accurate**: `_select_fixtures`'s `iterdir()`
does still pick up the `.../synthetic/corpus/` directory itself as a spurious
candidate, but `_load_fixture` fails to find a `jd.txt`/`resume.*` directly inside it,
`run_suite` catches and skips it, and the 3 real fixtures grade normally
([`evals/corpus_drafting_probe.py`](../../../evals/corpus_drafting_probe.py) docstring).
Scoring is deterministic only — the L0 fabricated-specifics check and grounding
overlap from `hardening.py`, against `hardening.py:assemble_source_union` — with no
LLM judge, because no rubric exists yet for a one-line role intro. Results are
recorded in [`evals/TUNING_LOG.md`](../../../evals/TUNING_LOG.md), the same home
prompt-tuning results already use, not a new artifact `[synthesis]`.

## Annotation-pin integrity (items 11 and 13)

The bootstrap doc an `annotations.json` was built from is what its `cluster_index`
values key into, so collating against a *different* bootstrap silently grades one JD's
output against another JD's human-vetted expectations. Item 11 pinned the read to
`annotations.json`'s own `bootstrap_source` path; item 13 found that a **path** check
was not enough — a real fixture had had that same path overwritten in place, and the
eval graded a Zoox JD against Faros ground truth with nothing to catch it. Two
mechanisms now close it, both fail-closed:

- **Content, not just path.** `build_annotation_template` stamps a
  `bootstrap_fingerprint` (sha256 hex[:12] of the source's content) alongside
  `bootstrap_source` ([`evals/annotation.py:build_annotation_template`](../../../evals/annotation.py),
  [`evals/annotation.py:fingerprint`](../../../evals/annotation.py) — a deliberate copy
  of `scripts/verify_doc_template.py`'s convention rather than a cross-boundary import,
  since `evals/` must not depend on `scripts/`). Console-side resolution verifies it and
  refuses to substitute a different bootstrap — see [[diagnostics-console]].
  Annotations predating the field are unaffected; it is best-effort at write time
  (an unreadable source leaves it blank) and fail-closed only at read time.
- **The anchor must appear in the annotations.**
  [`evals/annotation.py:ensure_anchor_covered_by_annotations`](../../../evals/annotation.py)
  raises `ValueError` unless `pick_anchor_jd`'s result is a member of the annotated
  bullets' `jd_files`. It is a plain membership check with no normalization, because
  `_bullet_item_template` copies the name verbatim from the same cluster — so when the
  annotations really were built from the bootstrap just read, the strings are
  byte-identical. It runs **before** `collate_expected` in both drivers
  ([`evals/annotation.py:_cmd_collate`](../../../evals/annotation.py) and the console
  route), so a mismatch aborts instead of writing a corrupt fixture.

## Prompt-override A/B tuning

The primitive that A/Bs a candidate system prompt **without editing the persona constants**:
[`analyzer.py:prompt_overrides`](../../../analyzer.py) is a context manager that, for its
duration, makes `_resolve_system_prompt` return the candidate text for the named constants in
the `_BASE_SYSTEM_PROMPTS` registry, and makes [`analyzer.py:effective_prompt_version`](../../../analyzer.py)
return a stable `candidate:<sha256[:12]>` so the run is **quarantined** from score-over-time.
The default (empty/None) path is byte-identical — the resolver returns the identical constant
object and the version stays `PROMPT_VERSION` (`2026-12-27.1` at HEAD), so the analyze→generate
cache is untouched `[synthesis]`. `run_suite` enters the context over the whole fixture loop
when `--prompt-overrides` supplies a name→text mapping
([`evals/runner.py:run_suite`](../../../evals/runner.py)); unknown constant names raise
`ValueError` inside [`analyzer.py:prompt_overrides`](../../../analyzer.py) before any paid call.
Override scope is the named system-prompt constants only, not the dynamic user-prompt builders.

## Model-override A/B tuning

A parallel mechanism for testing a **candidate model without pinning it**: [`analyzer.py:model_overrides`](../../../analyzer.py)
is a context manager (like `prompt_overrides`) that accepts a mapping of pin names (e.g., `SONNET_MODEL`) to
candidate model IDs (e.g., `claude-sonnet-5-5`), validates each entry (a known pin name, a target different from the pin) and that each target has both a `THINKING_POLICY` and a `MODEL_PRICING`
entry in [`analyzer.py`](../../../analyzer.py) and [`hardening.py`](../../../hardening.py) respectively — else
`ValueError` before any paid call — and routes the candidate model through `_call_llm_streaming` for the duration.
The judge is never overridden ([`evals/runner.py:run_suite`](../../../evals/runner.py)). Every record written
under a model override carries the actual models sent in `model_snapshots` and the override mapping in `model_overrides`;
`hardening.is_candidate_record` reads this field to keep the run out of the regression baseline and the dashboard's
baseline views `[synthesis]`, implementing the same quarantine as prompt overrides ([`hardening.py:is_candidate_record`](../../../hardening.py)).

## The field-vocabulary score (item 41)

[`evals/field_vocabulary.py`](../../../evals/field_vocabulary.py) is a deterministic, eval-only score with no LLM call: [`evals/field_vocabulary.py:skill_names`](../../../evals/field_vocabulary.py) reads one profession's skill names from its golden facts file, and [`evals/field_vocabulary.py:score`](../../../evals/field_vocabulary.py) reports which of them appear in a drafted text, which do not, and the share that do. It gates nothing and no runner step calls it. Its own docstring gives the limits: it compares two drafts of the same input and is not a grade, and a draft that names a skill the candidate never showed scores higher, so it is read beside the grounding checks `[synthesis]`.

## Two entry points, one core

`run_suite` is the importable core; `main` is the CLI wrapper. The same core also backs the
localhost `POST /api/eval/run` console route, which passes a `progress` callback to stream
per-fixture/per-rubric milestones to the browser dashboard; the default `progress=None` path
makes every `_emit` a no-op so the written bytes are unchanged `[synthesis]`
([`evals/runner.py:run_suite`](../../../evals/runner.py)). An optional `cancel_check`
callable, when set, is polled before each paid LLM call (fixture start, before clarify,
before generate/assemble, before grading judges) — the first `True` reading stops the run
early and sets `EvalRunResult.cancelled=True`; already-written JSONL records are kept
`[synthesis]` ([`evals/runner.py:run_suite`](../../../evals/runner.py),
[`evals/bootstrap.py:run_pipeline_over_jd_texts`](../../../evals/bootstrap.py)).

A zero-result-record guard (RH-2, 2026-07 e2e-run-health-review) detects runs where every
matched fixture failed to load or grade, leaving a silent 0-byte JSONL on disk with no error
trace. The run now deletes the empty file and raises `RuntimeError` so the caller (CLI `main()`
or console SSE routes) surfaces a real error instead of a phantom "0 pass / 0 fail" done event
([`evals/runner.py:run_suite`](../../../evals/runner.py)) `[synthesis]`.

## Related

- [[llm-call-catalog]] — the call kinds the eval catalog has an entry for.
- [[code-module-map]] — where `evals/` sits in the module graph.
- [[generation-and-grounding]] — the grounding contract the `grounding` rubric scores against.
- [[prompt-version-discipline]] — why `PROMPT_VERSION` and `candidate:<hash>` matter for attribution.
- [[deterministic-llm-boundary]] — why `hardening.extract_jd_label` lives on the
  LLM-free side even though only the eval path uses it.
- [[diagnostics-console]] — the dashboard + `/api/eval/run` route that share `run_suite`;
  where the `bootstrap_fingerprint` check fails closed and where `jd_label` is rendered.
- [[document-rendering]] — `json_resume.split_outside_brackets`, the skill-split
  primitive `evals/bootstrap.py` shares with the render path.
- [[non-dependency-downloads]] — the optional `--grounding-signals` model weights extra.
