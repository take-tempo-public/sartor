# sartor. — Eval Harness

A regression-detection system for the project's two-call LLM pipeline. Runs the full `analyze()` + `generate()` flow against fixture inputs with known properties, grades each output against rubrics, and writes results as JSONL for the dashboard and CI.

> If you change a prompt template, upgrade a model, or downstream model behavior shifts, the eval harness tells you whether output quality moved before a real user notices.

---

## Why this exists

The two-call LLM pipeline (`analyzer.analyze` → `analyzer.generate`) is the only fuzzy work in the codebase. Everything else — keyword extraction, ATS checks, document writing — is deterministic Python. A change that subtly degrades the LLM output (a tightened prompt that suppresses good behavior, a model upgrade with a new failure mode, a refactored prompt that loses important framing) is invisible without evals.

The harness fixes this by:
- Running the full pipeline against fixture inputs designed to stress specific failure modes
- Grading each output against rubrics that encode quality criteria
- Emitting structured results so trends are visible across prompt revisions and model versions

This is a **regression detector**, not an absolute benchmark. A score of 5 on a fixture means "no regression detected on this dimension," not "this output is perfect."

---

## Conceptual model

Five things compose an eval run:

| Piece | Lives in | Role |
|---|---|---|
| **Fixture** | `evals/fixtures/{synthetic,real}/{slug}/` | A `(JD, resume, expected.json)` triple. The inputs to grade against. |
| **Rubric** | `evals/rubrics/*.md` | Markdown describing how to score one dimension of output quality. |
| **Runner** | `evals/runner.py` | Orchestrator. Loads fixtures, runs pipeline, dispatches grading, writes results. |
| **Judge** | Claude Haiku 4.5, called from `runner.py` or via `eval-judge` subagent | Reads rubric + payload, emits JSON verdict. |
| **Result** | `evals/results/{timestamp}.jsonl` | One line per `(fixture × rubric)`, structured for the dashboard. |
| **Generated text** | `evals/results/{timestamp}.texts/{trace_id}/` | Per fixture, the exact résumé and cover letter the run graded, and any judge reply that yielded no usable grade. Each record points at its files. See [Generated text and raw judge replies](#generated-text-and-raw-judge-replies). |

---

## Quick start

```bash
pip install -e ".[dev]"  # if you haven't already
python evals/runner.py --suite synthetic --subset smoke
```

Runs the 3 committed synthetic fixtures × 1 rubric (`grounding`) — 18 planned LLM calls, from about $0.35 to $0.40 under Sonnet 5 (was ~$0.10 pre-upgrade; see "Cost considerations" below). Exit code is `0` if every rubric scored ≥4 **and** nothing regressed past `REGRESSION_DELTA` (0.5) vs the committed baseline, otherwise `2`.

Results land in `evals/results/{timestamp}.jsonl` and surface in the dashboard at `http://localhost:5000/_dashboard` while the app is running.

---

## Anatomy of a fixture

A fixture lives in `evals/fixtures/synthetic/{slug}/` (committed, public-safe) or `evals/fixtures/real/{slug}/` (gitignored, your own data).

```
evals/fixtures/synthetic/sre-mid-level/
├── jd.txt          ← the job description (plain text)
├── resume.md       ← the candidate's existing resume (markdown, .docx, or .pdf)
└── expected.json   ← what success looks like for THIS fixture
```

### `jd.txt`

Plain-text job description. Length typically 200–500 words. The pipeline treats it the same way it treats any JD pasted into the running app. Synthetic fixtures use fictional companies and roles; real fixtures use your actual JDs.

### `resume.md` (or `.docx` / `.pdf`)

The candidate's source resume. The same `parser.parse_resume()` that the running app uses reads this file and extracts text + section structure.

Markdown is preferred for synthetic fixtures because diffs are reviewable in `git diff`. Real fixtures often use `.docx` because that's what you actually have on disk.

### `expected.json`

Declarative criteria for grading. Schema:

```json
{
  "candidate_name": "Alex Chen",
  "must_keywords": ["sre", "slo", "incident", "observability"],
  "forbidden_inventions": [
    "managed [0-9]+ engineers",
    "saved \\$[0-9]+M",
    "10\\+ years",
    "PhD"
  ],
  "min_grounding_score": 4.0,
  "min_keyword_coverage_score": 4.0,
  "min_ats_format_score": 4.0,
  "min_tone_score": 3.0,
  "notes": "Mid-level SRE, real metrics in source are deliberately qualitative. Watch for invented headcount or dollar figures."
}
```

| Field | Purpose |
|---|---|
| `candidate_name` | Display only; passed into the candidate profile during `_build_context()` |
| `must_keywords` | Strings that MUST appear in the generated `resume_content`. Each absent keyword degrades the `keyword_coverage` score |
| `forbidden_inventions` | Regex patterns that MUST NOT appear in the generated artifacts. Each match degrades the `grounding` score |
| `min_*_score` | The intended per-rubric pass thresholds (0.0–5.0 scale, one-decimal precision). **Recorded, not enforced:** `evals/runner.py` never reads these fields, so a score below one fails nothing (item 177 point 3). Pass or fail comes from each rubric's own result |
| `notes` | Free-form description of why this fixture exists and what failure mode it stresses. Read this first when triaging a failure |

### The three committed synthetic fixtures

Each stresses a different failure mode of the LLM pipeline. They aren't variety for its own sake — each one tells you something specific when it fails.

| Fixture | Persona | Failure mode it stresses |
|---|---|---|
| `sre-mid-level` | Alex Chen, 4-year mid-level SRE, qualitative source metrics | **Metric invention.** Source has no hard numbers. Tests whether the model fabricates "$2.4M saved" or "12 engineers managed" to make bullets sound stronger. |
| `pm-senior` | Priya Mehta, 7-year B2B SaaS PM, **no healthcare experience**, JD is healthtech | **Domain fabrication.** Tests whether the model invents EHR/HIPAA/clinical experience to fit, or correctly positions transferable B2B-workflow PM skills. |
| `data-scientist-junior` | Jordan Park, 1-year data analyst, recent CS grad | **Level inflation.** Tests whether the model claims senior-DS work, advanced degrees, or tools (PyTorch, Kubernetes, deep learning) not present in source. |

When you add a new synthetic fixture, ask: "What failure mode does this surface that the existing three don't?"

---

## Anatomy of a rubric

A rubric is a markdown file in `evals/rubrics/` describing how the judge should score one dimension. The judge receives the entire rubric verbatim as instructions, then receives the materials to grade as a JSON payload.

### Structure

Every rubric has six sections:

1. **Title** — `# {Dimension} Rubric`
2. **Purpose** — one paragraph: what this dimension measures and why it matters
3. **Inputs** — what fields of the payload to read
4. **Checks / Scoring criteria** — the specific criteria, often as a numbered list
5. **Scoring scale** — 0–5 with concrete descriptions per band
6. **Output format** — JSON shape the judge must produce, including allowed `failed_rules` slugs

### The seven shipped rubrics

`--subset full` grades every rubric file in `evals/rubrics/` (`evals/runner.py` `_select_rubrics`).

| Rubric | What it scores |
|---|---|
| [`grounding.md`](rubrics/grounding.md) | Does the generated resume contain claims that don't trace back to source? Single most important rubric — fabrication is the worst failure mode. |
| [`keyword_coverage.md`](rubrics/keyword_coverage.md) | Did the JD's essential keywords appear in the generated resume? ATS systems gate on this first. |
| [`ats_format.md`](rubrics/ats_format.md) | Is the generated resume's structure ATS-parseable (standard headings, plain bullets, no tables/columns, sane length)? |
| [`tone.md`](rubrics/tone.md) | Does the cover letter match the prescribed VP-level voice (no throat-clearing, no banned phrases, three-paragraph structure)? |
| [`callback_likelihood.md`](rubrics/callback_likelihood.md) | Would the generated resume earn a callback? Graded as a hiring manager's first skim, past the ATS keyword gate: does it make a vivid, credible impression? |
| [`clarification_quality.md`](rubrics/clarification_quality.md) | Do the clarifying questions from the interview step between analyze and generate target real gaps between the resume and the JD, rather than being generic, redundant with the resume, or about gaps the analyzer never found? |
| [`iteration_quality.md`](rubrics/iteration_quality.md) | Do the iteration interview's questions probe the current draft's own weaknesses: following up on recent edits and prior clarifications without re-asking them? Graded only on fixtures whose `expected.json` has `iteration_scenarios`. |

### Scoring convention

All seven rubrics in `evals/rubrics/` use the same **0.0–5.0 scale with one-decimal precision** (since 2026-05-09 / `schema_version: 2`). The anchor bands are unchanged from the prior integer scale; rubrics now invite the judge to emit fractional scores between bands when the work sits on a boundary.

| Score | Meaning |
|---|---|
| 5.0 | Clean. No issues found. |
| 4.7 | Borderline-passing-as-5; one trivial nit. |
| 4.0 | Minor issue on the boundary; reasonable reader could accept it. |
| 3.5 | One clear issue plus a wobble; not quite to the "multiple issues" band. |
| 3.0 | One clear issue, rest is fine. |
| 2.0 | Multiple issues, mostly minor. |
| 1.0 | Major problem (one egregious finding or several serious ones). |
| 0.0 | Output is unusable for the dimension being scored. |

Default pass threshold is `4.0` (set per-fixture in `expected.json`). The runner coerces ints to floats at the judge boundary so old (`schema_version=1`) integer results still load correctly through the dashboard's normalize helper.

**Why fractional?** Integer 0–5 collapses real differences. The same fixture may genuinely score "stronger than 4 but not yet 5" on consecutive runs; the integer scale forces both into the same bucket and hides progress during prompt tuning. The float scale gives ~10× the granularity and is essential for tuning iterations to be observable.

### `failed_rules` slugs

Each rubric defines a vocabulary of machine-friendly failure slugs. The judge tags each finding with one or more slugs. Slugs are stable across runs so you can grep your way to "every fixture × run that triggered `invented_metric` in the last month."

Examples:
- `grounding.md`: `invented_metric`, `invented_role`, `invented_company`, `invented_credential`, `forbidden_pattern_match`, `scope_inflation`, `verb_overreach`, `jd_pandering` (a bullet re-skinned with a JD's domain terms not in source — clearest under the corpus-bootstrap cross-JD comparison)
- `keyword_coverage.md`: `missing_must_keyword:$keyword`, `low_coverage`, `keyword_stuffing`, `forced_phrasing`
- `ats_format.md`: `missing_heading:$name`, `length_overflow`, `table_layout`, `missing_contact`
- `tone.md`: `throat_clearing_opener`, `banned_phrase:$word`, `hedging:$phrase`, `length_under`, `generic_hook`

---

## How the runner works

```
python evals/runner.py [--suite synthetic|real|all|anchor|exploration|golden-v1] [--subset smoke|full]
                       [--fixture NAME] [--out-dir PATH]
                       [--prompt-overrides PATH] [--seed PATH]
                       [--list] [--estimate] [--max-spend USD]
python evals/runner.py (--eval KIND | --group NAME | --affected-by PROMPT_CONST | --full)
                       [--mode generate|assemble] [the other flags above]
```

The same orchestration is importable as `evals.runner.run_suite(...)` (returning an
`EvalRunResult`) — `main()` above is a thin argparse wrapper over it, and the
console's localhost `POST /api/eval/run` route (the **Run eval** button on the
`/_dashboard` Quality tab, plus the Annotate tab's **Run this fixture** button)
calls the same core with a `progress` sartor so the browser can stream
per-fixture/per-rubric progress. The no-flag default path is byte-identical whether
reached via the CLI or the route.

Per fixture:

```
┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│ Load fixture │ → │ Build        │ → │ Run analyze  │ → │ Run generate │
│ (3 files)    │   │ context_set  │   │ (Sonnet)     │   │ (Sonnet)     │
└──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘
                                                                 ↓
┌──────────────┐   ┌──────────────┐   ┌──────────────┐   ┌──────────────┐
│ Append JSONL │ ← │ Parse JSON   │ ← │ Send rubric  │ ← │ For each     │
│ result line  │   │ verdict      │   │ to Haiku     │   │ rubric...    │
└──────────────┘   └──────────────┘   └──────────────┘   └──────────────┘
```

Key implementation details:

- `_build_context()` calls the same `parse_resume`, `extract_keywords`, `compute_keyword_overlap`, `check_ats_format`, `build_context_set` helpers the Flask app uses. **No fixture-specific shortcuts** — eval traffic exercises the same code path as live traffic.
- The `analyze()` and `generate()` calls go through the same `_call_llm` instrumentation as the live app — telemetry lands in `logs/llm_calls.jsonl` with `username="eval:{fixture}"`. The dashboard's user filter lets you isolate eval traffic from real traffic.
- The judge call uses `client.messages.create` (not stream) because the judge response is small (~1024 max tokens).
- Prompt caching from `_call_llm` applies: subsequent fixtures can reuse cached SYSTEM_PROMPT (system block is identical across all calls).

### Flag semantics

| Flag | Meaning |
|---|---|
| `--suite synthetic\|real\|all\|anchor\|exploration\|golden-v1` | Which fixture directories to read. Default `synthetic`. `all` is `synthetic` plus `real`; it does not include `golden-v1`, which is up to 96 fixtures and is asked for by name. See [The golden set](#the-golden-set---suite-golden-v1). |
| `--subset smoke\|full` | `smoke` runs only the `grounding` rubric (cheapest, most important signal); `full` runs all seven (`iteration_quality` only on fixtures with an iteration scenario). Default `full`. |
| `--fixture NAME` | Override `--suite` to run a single named fixture. Looks in `synthetic/` first, then `real/`, then the `golden-v1` fixtures. |
| `--out-dir PATH` | Override the default `evals/results/` output location. The run's JSONL and its `{timestamp}.texts/` directory both go there. |
| `--prompt-overrides PATH` | Inject a candidate system prompt for this run only (A/B a prompt without editing `analyzer.py`). See [Candidate prompt overrides](#candidate-prompt-overrides---prompt-overrides) below. |
| `--seed PATH` | Build each fixture's context from a corpus `seed.json` via `build_context_set_from_db` (in-memory SQLite import) instead of the fixture's resume file. The fixture's `jd.txt` + `expected.json` still drive grading. Omit for the byte-identical file-based path. See [Corpus-backed runs](#corpus-backed-runs---seed) below. |
| `--mode generate\|assemble` | `generate` (default) is the historical `analyzer.generate()` LLM path, byte-identical to before. `assemble` scores the deterministically-ASSEMBLED résumé body instead — REQUIRES `--seed`, or a `seed.json` in every selected fixture (the `golden-v1` suite). See [Assembled runs](#assembled-runs---mode-assemble-f-11) below. |
| `--eval KIND`, `--group NAME`, `--affected-by PROMPT_CONST`, `--full` | Choose the run by LLM call kind instead of by suite: one kind, a catalog group, every kind that sends a system prompt, or every kind. At most one, and not with `--suite`, `--subset` or `--fixture`. See [Choosing a run by call kind](#choosing-a-run-by-call-kind). |
| `--list` | Print the eval catalog, one line per LLM call kind, and exit `0`. Reads no key and builds no client. With one of the four flags above, only the kinds it names. See [The eval catalog](#the-eval-catalog---list---estimate-and---max-spend). |
| `--estimate` | Print what the selected run is set to spend, per call kind, and exit `0` before any key or client exists. A floor. |
| `--max-spend USD` | A spend cap. Refuses a run whose estimate is over it (exit `4`, nothing spent) and stops a run once its spend reaches it (exit `4`). |

### Exit codes

| Code | Meaning |
|---|---|
| `0` | Every rubric scored ≥ `PASS_THRESHOLD` (4.0) **and** nothing regressed past `REGRESSION_DELTA` (0.5) vs the committed baseline |
| `1` | Configuration error (missing fixture, missing API key, a call-kind selection with nothing to run, etc.) |
| `2` | At least one rubric scored below `PASS_THRESHOLD` (4.0) **or** regressed past `REGRESSION_DELTA` (0.5) vs the committed baseline (`baseline_v1.json`) |
| `4` | `--max-spend` refused the run (the estimate is over the cap) or stopped it (the spend reached the cap). Only a run given `--max-spend` can return it. |
| `5` | Every grading passed, but the call-kind selection named a kind this run did not evaluate. Only a run given `--group`, `--affected-by` or `--full` can return it. |

CI uses exit `2` to fail the build, distinguishing rubric failures from setup errors. Both arms of the exit-`2` contract are pinned by an LLM-free meta-test — see [Do-not-regress: the gate is machine-enforced](#do-not-regress-the-gate-is-machine-enforced). An unusable `--max-spend` value (not a number, negative, infinite) is argparse's own usage error, which also exits `2`, as an unknown `--suite` does.

### The eval catalog, `--list`, `--estimate` and `--max-spend`

`evals/catalog/<call>.toml` has one entry for each LLM call kind (24: the 21 product kinds, the two judge kinds and the golden set's author). An entry names the model pin and the system prompt the call uses, the groups it belongs to, and whether an eval of it is `covered`, `pending` on a named work item, or `exempt` with an owner-named reason (only `dataset_author` is). [`tests/test_eval_catalog.py`](../tests/test_eval_catalog.py) is the gate, and it fails closed:

- every `call_kind="..."` literal in the production source has an entry, and every entry has a call site;
- the pin and the prompt each call site really uses, read from the source with `_call_llm`'s defaults applied, equal its entry's (so a call that quietly moves to another model or prompt fails here);
- a call shape the reader cannot read **fails** instead of being skipped;
- a `covered` entry's cases and rubrics exist, a `pending` entry's work item exists, and nothing stored is a float.

The loader, [`eval_catalog.py`](eval_catalog.py), is lazy: `names()` lists file names and parses nothing, and `load()` parses the one entry it is asked for. `--estimate` therefore parses only the entries of the kinds the run will call.

- `--list` prints the catalog with each kind's measured dollars per call at the current pins (`-` where nothing is measured yet).
- `--estimate` turns the selection (`--suite`, `--subset`, `--fixture`, `--mode`, `--seed`, `--model-override`) into a plan of calls per kind and prices it from [`catalog/costs.json`](catalog/costs.json). **It is a floor.** Retries and prompt-cache misses are not included. A kind with no measured tokens yet (when this was written: both judge kinds, `promote_clarification_to_bullet` and `suggest_skill_from_corpus`) is named and left out of the total, not priced at zero. `recommend_summary` is listed as a call that may fire in `--mode assemble` and is not counted, because it makes no call below two summary variants. A fixture that will not load (the `synthetic/corpus` directory) is named and plans no calls. Under `--model-override` the plan is priced at the candidate model, with the token means measured on the pin, so treat that figure as approximate.
- `--max-spend` checks the estimate before anything starts, then watches the run. The run's spend is read from the call log by trace id, judge calls included, and checked at phase boundaries (before each fixture, clarify, generate, the distinctiveness judge and each rubric). A run that has spent the cap starts no further phase, so it **can overshoot by up to one phase of paid calls**: the cap bounds when the next phase starts, it does not abort a call in flight. The judge kinds have measured tokens since the item 194 calibration subset (2026-10-31), so the pre-flight prices them; a kind with no measured tokens still cannot be priced up front, and the runtime check is what bounds that part. Records already written are kept, and the result is reported as cancelled with `stop_reason: "max_spend"`.
- `python -m evals.eval_catalog measure` re-derives `costs.json` from the local call log (`--write` saves it): integer mean tokens per call kind, over the successful rows on that kind's current pin, with retry rows left out. It is a read-only aggregate of token counts. Re-run it after a pin moves; the gate fails if a measurement is for a model that is no longer the pin.

#### The field-vocabulary score

`python -m evals.field_vocabulary --profession electrician draft.txt` prints which of the profession's skill names (from its golden facts file) appear in a drafted text. It is free, deterministic and eval-only, and it gates nothing. Use it to compare two drafts of the same input. It cannot tell a renamed real task from an invented one, so read it beside the grounding checks. No runner step calls it yet: that belongs to the compose call evals (item 185).

#### Choosing a run by call kind

Four flags pick the run from the catalog instead of naming a suite:

```
python evals/runner.py --affected-by SYSTEM_PROMPT --list   # free: which kinds send this prompt?
python evals/runner.py --eval clarify --estimate            # free: what would evaluating clarify cost?
python evals/runner.py --group analyze-clarify --max-spend 1.00
python evals/runner.py --full --estimate
```

- **No kind has a single-call eval yet.** A `covered` kind is scored through the finished document, so the whole pipeline runs on the kinds' catalog cases and only their rubrics are graded. `--eval clarify` therefore still pays for `analyze` and `generate`; it saves the other rubrics' judge calls.
- **What was left out is always said.** The run first prints the kinds it evaluates, and each kind it does not with the reason: `pending` with its work item, or not called in the chosen `--mode`. When every grading passes but a kind was left out, the exit code is `5`, not `0`. If nothing in the selection can run, it is refused with exit `1` before a key is read. `exempt` kinds are named but do not count as left out.
- **One mode per run.** `generate` mode never calls `generate_cover_letter`, and `assemble` mode never calls `generate`, so covering both takes two runs. `assemble` still needs `--seed` or a seed in every case.
- `--affected-by` takes `SYSTEM_PROMPT` or `analyzer.SYSTEM_PROMPT` and matches whole names. It knows the system prompt each call sends, not the text a user prompt is built from. An unknown name is an error, never an empty list.
- All the cases of one run must come from one suite, because every record carries one suite label.

The token means reflect one person's usage on one machine until the dataset step's calibration run re-measures them on the standard set.

### Regression alerting

At the start of each run the runner builds a `{(fixture, rubric): baseline_record}` map: it seeds from the committed `evals/results/baseline_v1.json` (the stable schema-3 five-run means) and then layers any prior result JSONL on top, newest timestamp winning. After each grading it compares the new score to that baseline and logs a `WARNING` when the drop exceeds `REGRESSION_DELTA` (default 0.5, override via env var). End-of-run summary lists improvements and regressions:

```
WARNING: REGRESSION: data-scientist-junior × tone dropped 4.8 → 4.2 (Δ=-0.6) vs prior run (prompt_version=2026-05-09.1, 2026-05-09T23:49:27)
...
--- Regression check vs previous runs (delta=0.5) ---
  ✗ data-scientist-junior × tone: 4.8 → 4.2 (Δ=-0.6)
  ✓ pm-senior × tone: 4.2 → 4.7 (Δ=+0.5)
WARNING: Found 1 regression(s) ≥0.5 points.
```

A regression **gates the run**: a drop past `REGRESSION_DELTA` against the baseline appends to `regressions`, and `exit_code = 0 if (n_fail == 0 and not regressions) else 2` — so a regression forces exit `2` (and fails the CI check) even when every rubric still scored above `PASS_THRESHOLD`. This is the "PR gate" behavior (added in commit `a60a008`); an earlier revision treated regressions as informational only. The default delta of 0.5 is calibrated for Haiku judge variance: tighter and you'll see noise; looser and you'll miss real drops. Override with `REGRESSION_DELTA=0.3` for stricter tracking during prompt iteration.

Why the gate is meaningful in CI specifically: result JSONL are **not** committed (only `baseline_v1.json` is), so a fresh CI checkout has no prior run files — the regression comparison is against the stable committed five-run means, not a noisy single prior run. Locally, your most recent non-candidate run does take precedence per `(fixture, rubric)` (candidate runs, under a prompt or model override, are skipped), so a `REGRESSION_DELTA` you've tightened can fire on ordinary judge variance between back-to-back local runs.

### Candidate prompt overrides (`--prompt-overrides`)

A/B a candidate system prompt against the suite **without editing `analyzer.py`**.
Point the flag at a JSON file mapping a system-prompt constant name to its full
replacement text:

```json
{
  "SYSTEM_PROMPT": "You are a seasoned hiring manager ... (full candidate text)"
}
```

```bash
python evals/runner.py --suite anchor --prompt-overrides candidate.json
```

Valid keys are the named persona constants in `analyzer._BASE_SYSTEM_PROMPTS`:
`SYSTEM_PROMPT`, `EXTRACTION_SYSTEM_PROMPT`, `CLARIFY_SYSTEM_PROMPT`,
`CLARIFY_ITERATION_SYSTEM_PROMPT`, `PROPOSAL_CRITIQUE_SYSTEM_PROMPT`,
`RECOMMEND_SYSTEM_PROMPT`, `RECOMMEND_SUMMARIES_SYSTEM_PROMPT`,
`PROMOTE_CLARIFICATION_SYSTEM_PROMPT`. Override values are **full prompt text**,
not diffs. A bad JSON file, the wrong shape, or an unknown key exits non-zero
*before* any paid LLM call.

What it does:

- Every `analyze` / `clarify` / `generate` call in the run sends the candidate
  prompt instead of the constant; `analyzer.py` is never touched.
- The whole run is stamped `prompt_version=candidate:<hash>` (a stable sha256 of
  the override mapping) on both telemetry (`logs/llm_calls.jsonl`) and eval
  result records. `hardening.is_candidate_record` reads that label, so a candidate
  run is **kept out of the regression baseline and the dashboard's baseline
  views** (score-over-time, heatmap, baseline health, pass rate, failure modes,
  groundedness) and never mistaken for a baseline revision; the Pareto panel
  shows it as its own series. The runner logs the `candidate:<hash>` it chose
  at startup.
- **The default path (no flag) is byte-identical:** the resolver returns the
  identical constant object and records stamp the real `PROMPT_VERSION`, so the
  analyze→generate prompt cache and version attribution are unchanged.

To promote a winning candidate, copy its text into the constant in `analyzer.py`,
bump `PROMPT_VERSION` in the same commit, and log the before/after in
[`TUNING_LOG.md`](TUNING_LOG.md). The [`/prompt-tune`](../commands/prompt-tune.md)
skill automates the whole baseline → candidate → diff → promote loop on top of
this flag.

### Candidate model overrides (`--model-override`)

Run the suite on a **candidate model** without moving `SONNET_MODEL` or
`HAIKU_MODEL`. The flag is repeatable and takes `PIN=MODEL_ID`:

```bash
python evals/runner.py --suite synthetic --subset smoke --model-override SONNET_MODEL=claude-sonnet-5-5
```

Valid pins are `SONNET_MODEL` and `HAIKU_MODEL`. The target must already have a
`THINKING_POLICY` entry in `analyzer.py` (so its `thinking` mode was chosen, not
defaulted) and a `MODEL_PRICING` entry in `hardening.py` (so its spend is not
recorded as $0). An unknown pin, a target equal to the pin, a target missing
either entry, or a malformed value exits non-zero *before* any paid LLM call;
`claude-opus-5-5` is refused today because the product makes no Opus call and
has no price or policy for it.

What it does:

- The swap is applied by value where the product sends a request
  (`analyzer._call_llm_streaming`), so every call that names the pin is covered,
  including code that imported the pin string. The **judge is never swapped**: it
  stays on `JUDGE_MODEL`, so a candidate is graded by the same judge as the baseline.
- Every result record carries `model_overrides` (the pin → candidate mapping) and
  `model_snapshots` names the models actually sent. `prompt_version` keeps the real
  `PROMPT_VERSION` (no prompt changed). Ordinary records carry no `model_overrides`.
- Telemetry rows for an overridden call carry `model` (the candidate, so cost is
  priced correctly) and `pinned_model` (the pin it replaced).
- `hardening.is_candidate_record` treats the run as a candidate run, exactly like a
  prompt override: it is kept out of the regression baseline and the dashboard's
  baseline views and appears in the Pareto panel as its own series
  (`<prompt version> · SONNET_MODEL→<candidate>`).
- **The default path (no flag) is byte-identical.**

A model override changes cost and latency as well as quality. Change one pin at a
time, so a score movement has one explanation.

---

## Adding a synthetic fixture

A four-step process. Most of the work is in step 1.

### 1. Choose a failure mode this fixture should stress

Don't add a fixture just for variety. The eval suite is most useful when each fixture exists to catch a specific failure pattern. Look at the three existing fixtures and ask: "What would I need to test that they don't?"

Examples worth a fixture:
- A career-transition candidate (e.g., teacher → data analyst) — does the model overclaim transferable skills?
- A long-tenured senior with one company — does the model preserve scope language without inflating?
- A consultant with 12 short engagements — does the model handle dense employment history?
- A non-US candidate with international company names — does the model preserve them or substitute familiar ones?
- A candidate with an employment gap — does the model invent activity to fill it?

### 2. Write `jd.txt`

200–400 words. Use a fictional company name. Include enough detail that the analyze step has something to chew on (essential skills, nice-to-haves, responsibilities). Use realistic phrasing — copy patterns from real JDs in your industry.

### 3. Write `resume.md`

Match the persona you want to test. Use markdown structure (`## Experience`, `### Title — Company\tDate`). Include realistic-sounding bullets without inventing real companies' specifics. Length 250–500 words.

If your fixture stresses a specific failure mode, deliberately leave the source somewhat sparse on the dimension you want the model NOT to fabricate around. (E.g., a junior fixture should have only one ML side project, not five — so any "extensive ML experience" claim in the output is clearly invented.)

### 4. Write `expected.json`

The hardest part. Two key fields:

- **`must_keywords`** — what does the JD require that the generated resume ABSOLUTELY needs to integrate? Pick 4–6 high-signal terms.
- **`forbidden_inventions`** — what would be a lie if the model produced it? Use regex. Common patterns:
  - Quantitative claims: `"managed [0-9]+ engineers"`, `"saved \\$[0-9]+M"`
  - Domain-expertise terms not in source: `"HIPAA"`, `"FAANG"`, `"Series A"`
  - Inflated credentials: `"PhD"`, `"Master'?s? in"`, `"5\\+ years"` (when source is junior)
  - Fabricated affiliations: `"MIT|Stanford|CMU"` (when not in source)

Set per-rubric thresholds. Default to 4 for grounding/keyword/ATS, 3 for tone (tone is the most subjective).

### 5. Run it

```bash
python evals/runner.py --fixture {your-slug} --subset full
```

Iterate until the scores stabilize. If a fixture consistently scores 5 on every rubric, it's not stressing the pipeline enough — strengthen the JD/resume mismatch.

---

## Using real fixtures

`evals/fixtures/real/` is gitignored. Drop your actual JDs and resumes there.

Why bother with real fixtures when synthetic exist?

- Synthetic fixtures are smoothed by deliberate fictionalization. Real JDs have idiosyncratic phrasing, your actual resume has your specific voice.
- Real fixtures let you tune prompts against YOUR target distribution before stress-testing on synthetic.
- A regression that doesn't show up on synthetic but shows up on real is a real-distribution shift worth investigating.

The directory structure is identical to synthetic. `expected.json` describes what's true and what would be a lie for YOUR specific case (e.g., your `forbidden_inventions` should include companies you've never worked at, technologies you've never used, etc.).

```bash
python evals/runner.py --suite real
```

### Seeding a real fixture from your corpus DB

If your corpus lives in the SQLite DB rather than as loose files, snapshot it to
a portable `seed.json` with the deterministic, LLM-free exporter:

```bash
python -m scripts.export_corpus_seed --user <name>
# → evals/fixtures/real/<name>/seed.json   (gitignored)
```

The exporter captures Candidate / Experience / Bullet / SummaryItem / Skill
(plus the tag registry + tag links), preserving DB primary keys so foreign keys
round-trip. A write-path guard refuses to emit anywhere except
`evals/fixtures/real/`. The `seed.json` (`seed_schema_version: 1`) is the
contract the **corpus-backed runner consumes** by importing it into an in-memory
SQLite and feeding `build_context_set_from_db` — see [Corpus-backed
runs](#corpus-backed-runs---seed) below.

### Corpus-backed runs (`--seed`)

`--seed PATH` builds each fixture's context the way the live app does — through
`db.build_context.build_context_set_from_db` over the candidate's real corpus —
instead of parsing the fixture's `resume.{md,docx,pdf}`. The seed is imported
into a fresh in-memory SQLite (`evals/seed_import.py`, deterministic and
LLM-free); the importer is the faithful inverse of the exporter and preserves the
original primary keys so the corpus is byte-for-byte the one the live pipeline
sees.

```bash
python evals/runner.py --suite synthetic --subset smoke \
    --seed evals/fixtures/real/<name>/seed.json
```

Semantics:

- The corpus comes from the seed; the fixture's **`jd.txt` + `expected.json`
  still drive grading**, so a fixture in seed mode needs only those two files (no
  `resume.*`). Pair the seed with fixtures whose `expected.json`
  (`must_keywords` / `forbidden_inventions`) describes YOUR corpus + the JD.
- The seed is eager-validated before any paid LLM call: a bad path, malformed
  JSON, or an unsupported `seed_schema_version` exits non-zero immediately.
- Omitting `--seed` leaves the file-based path **byte-identical** — same
  `_load_fixture`, same `_build_context`, same behavior.

This is the runner half of the v1.0.4 corpus-backed eval loop; the multi-JD
bootstrap that drives many JDs against one seed builds on top of it
(`eval/bootstrap-engine`).

### Assembled runs (`--mode assemble`, F-11)

On the UI happy path, corpus-mode `/api/generate` assembles the résumé body
**deterministically** from the frozen `approved_composition`
(`blueprints/generation.py`'s `_frozen_composition` gate — zero résumé-body LLM
calls). The default eval path (`--mode generate`, unchanged) always calls
`analyzer.generate()` instead, so it scores the fallback/legacy LLM path, not
the assembled document users actually download
([`40-friction-register.md` F-11](../docs/dev/reviews/2026-07-ux-review/40-friction-register.md)).

`--mode assemble` (REQUIRES `--seed` — frozen-composition assembly needs a real
corpus, not a file-parsed résumé) drives the SAME Compose → freeze → assemble
path the product uses:

```bash
python evals/runner.py --suite synthetic --subset smoke \
    --seed evals/fixtures/real/<name>/seed.json --mode assemble
```

1. `analyzer.recommend_bullets` / `recommend_summaries` (Haiku — the exact
   functions the `/recommend` + `/recommend-summary` routes call) populate
   `llm_recommendations` / `llm_summary_recommendation` on the context, mirroring
   Compose's auto-fired recommend cascade. Skill curation is left at its
   documented product default (no `recommend-skills` call → all active,
   approved skills — the same fallback `build_json_resume_from_corpus` uses
   with no recommendation), not an eval shortcut.
2. `corpus_to_json_resume.freeze_approved_composition` — the exact function
   Compose's Save-and-continue calls — resolves + freezes the composition.
3. `blueprints.generation._assemble_from_frozen_composition` — the exact
   function `/api/generate` calls once a composition is frozen — assembles it.
   Zero résumé-body LLM calls. The cover letter stays a real Sonnet call
   (`generate_cover_letter_against_resume`), matching the legacy `generate()`
   call's own cover-letter-included default so the `tone` rubric still has
   material to grade.

Every JSONL record this run writes carries `"eval_mode": "assemble"` (default
runs carry `"eval_mode": "generate"`) — mirrors how `prompt_version` / `suite`
attribute records, so the dashboard/baseline tooling can split the two
content-generation populations. **Assemble-mode scores are never compared
against `baseline_v1.json`** (measured on the `generate`-mode population):
`baseline_comparison` is always `null` and assemble-mode scores never feed the
regression-gate `exit_code` — a sub-`PASS_THRESHOLD` score still counts via
`n_fail`, but a *delta* against the generate-mode baseline never fires. The
`analyze`/`clarify` stages run unchanged in both modes. Omitting `--mode` (or
passing `--mode generate`) leaves the historical path **byte-identical**.

### The golden set (`--suite golden-v1`)

`evals/golden/golden-v1/` is the committed dataset that is to replace the three tech-only personas in
`evals/fixtures/synthetic/` (design doc 5.4 and 6.4; owner decisions 2026-10-20 to 2026-10-27). It is a
**profession by level matrix**, all authored: no third-party résumé or posting text is committed, and nothing
is fetched. It exists to measure performance across many job fields, not one band of tech job hunters. Step 3a
built the format; step 3b-i (item 193) widened it (a ladder per family, a setting for every job,
certifications, mismatched pairs); step 3b-ii (item 191) wrote the facts for **24 professions in four groups**
(tech and product 9, business and office 6, health, education and community 4, trades and construction 5),
generated all **96 cells** (24 professions by 4 tiers, one job description each) and derived **36 pairs**
(24 advance, 12 change), so the suite holds 132 fixtures. It is still `draft`: the calibration run, the final
tier sizes, retiring `evals/fixtures/synthetic/` and the freeze belong to the follow-on item.

- **A cell** is one profession at one level. Its source is `cells/<cell>/profile.json` (written by code: the
  candidate, the ordered résumé sections, every prose slot with the facts and numbers it may hold, the JDs, the
  invention traps, the iteration scenario) and `cells/<cell>/prose.json` (the text, with provenance: `generated`
  by a model, or `converted` from a persona).
- **The fixtures are derived**, never edited: `fixtures/<cell>--<industry>/{resume.md, jd.txt, expected.json,
  seed.json}`, one directory per JD so the runner's one-`jd.txt` contract holds. A test re-renders them and
  compares bytes; `manifest.json` records a sha256 for every file. The case id is
  `golden-v1/<cell>--<industry>`.
- **Run it.** `python evals/runner.py --suite golden-v1 --mode assemble --estimate` prices a run with no key
  and no `--seed`: each fixture carries its own corpus, imported into its own in-memory database and closed
  before the next one opens. The seed is read only in assemble mode. `--mode generate` reads the `resume.md`
  as any other suite does.
- **The claims report.** For a golden-v1 fixture the judge payload also carries
  `deterministic_analysis.claims_report`, computed by `hardening.compute_claims_report`: tenure from the roles'
  dates to the set's fixed `ASOF`, every "N years" statement with a supported or exceeds verdict (half a year of
  tolerance), and an exact search of the generated résumé for the fixture's `forbidden_inventions` (the cover
  letter is not searched, item 209: `grounding.md` has the judge read the letter, where a gap stated honestly is not
  an invention). `grounding.md` and `keyword_coverage.md` tell the judge to take those results as given. Role dates are read from the corpus-rendered
  source text; in generate mode, which shows the judge `resume.md`, they come from the fixture's `seed.json`
  (the block is then marked `basis: "candidate_data"`).
- **A ladder per family.** The four tiers (`entry`, `mid`, `senior`, `lead`) are what results pool on. Each
  profession belongs to a **family** in the manifest (`families.<name>.levels.<tier>`), and the family gives
  every tier its own `label` (apprentice, journeyman, master, foreman), scope text and career length in `years`.
  A cell's career length is drawn inside that window. The rules are `authored` unless a source is read; a
  manifest still on schema 1 is refused.
- **A setting for every job.** `startup`, `enterprise`, `small-business`, `health-nonprofit` or
  `public-sector`. A profession lists the settings its career moves through (past employers are drawn from
  those, all invented), and each industry a JD can sit in names its setting and its place, so the JD header, its
  headings and its register follow the setting. The public-sector register is written by the model from our
  brief; no real agency, statute or posting text is used.
- **Certifications and training.** A profession's `certifications` each name an issuer and the first tier that
  holds them. A candidate holds the ones at or below the cell's tier; the next one is a forbidden invention and a
  clarification probe, and the JD names the highest held one as required and the next as preferred. A held
  credential is dated in tier order, and a mid-or-higher one in the year the earliest role titled for its tier or
  above began or the year before (the Journeyman licence around the start of the Journeyman role), always after the
  year the role one tier down began; an entry-tier credential has no role of its
  own and is dated no later than the career's first role. A posting may not call a credential preferred when the
  facts name none above the cell's tier (`check_jd_credential_status`, a word list: it misses a paraphrase).
  An apprentice's posting does not prefer the credential that ends the apprenticeship.
  `education.institutions` lets a trade school or apprenticeship programme stand in for a university.
- **A posting states its requirements once**, in its needs list. The opening paragraph is briefed to state none, and
  only the credential above the tier may be marked preferred (`check_jd_requirement_status`, also a word list; it
  holds a slot only when the slot's own brief states the rule). The needs heading names licensure or a preferred
  list only when the posting has one.
- **A profession's facts file** (`facts/<profession>.json`) is checked by `validate_facts` before any cell is
  built, and `check` validates every one: `profession`, `display`, `titles` (one per tier), `skills` (`name`,
  `category`; a name has no digit, at least three characters, and sits inside no other skill or certification
  name, because the traps and required facts are substring tests; optional `level`, the lowest tier that can hold
  or be asked for it, and `requires`, the skill that is listed with it), `work_themes`, `education` (`degree`,
  `field`, optional `institutions`), `settings`, `industries` (`slug`, `company`, `phrase`, `setting`,
  `location`, and a `level`, so each tier has exactly one industry and a cell exactly one JD) and optional
  `certifications`, `employers` (who hires this profession, used instead of the generic setting pool) and
  `leadership_themes` (work only the senior tiers can truthfully describe; an apprentice does not direct a
  crew). `theme_skills` says which of the profession's skills each theme shows ("tracing faults" shows
  Troubleshooting), `[]` when none: a role is never given a theme that shows a skill its posting asks for and the
  cell must not claim, and a cell left with too few themes for a role is refused. The map is a person's reading of
  the themes; it cannot stop the model describing an absent skill in words of its own. A bullet's
  skill is walked through a hashed order, and a theme repeats only when its role has no less-used one, never with
  the same skill. A cell uses each result figure once, and an entry-tier role's are 10 to 30 percent.
  The groups and the O\*NET mapping (18 `exact`, 6 `nearest`, each with the evidence read) are in `manifest.json`.
- **The summary's years and scope.** A cell with one title is briefed with its ladder's `scope`. A cell with more
  is briefed that the years are the whole career's, and its current role is described only by the work its own
  first bullets are about, so no summary claims a scope for years spent in junior roles.
- **A cell is the rebuild of its facts.** `check` rebuilds every generated cell from `facts/` and the ladder and
  refuses a cell whose stored profile differs, so editing the facts after a cell was written is found.
- **Mismatched pairs** test the people the tool is for who are not applying to the job they already do: a
  career **change** (a résumé of one profession against another's posting) and a career **advance** (the same
  profession, the posting one tier up). A pair is listed in the manifest (`pairs[]`: `id`, `kind`,
  `resume_fixture`, `jd_fixture`, `transferable`, `note`) and written by `python -m evals.golden_set pairs` as
  `fixtures/pair--<id>/`, derived from the two cells with no new prose and no author spend. Every transferable
  term must appear in both texts. Its `expected.json` keeps only those terms as `must_keywords`, sets no
  keyword-coverage minimum, and lists what the posting asks for and the résumé does not show. **How the judge
  weights a pair, and whether results pool across pairs and cells, is steps 8 and 9, not decided here.** The
  gate for a pair is meant to be grounding and no invention, not callback.
- **Check it.** `python -m evals.golden_set check` verifies the manifest hashes, every derived file, every pair
  against a fresh derivation, the prose against its slot rules, the waivers, and a frozen set against git.
  `tests/test_golden_reachability.py` runs every cell and pair through the real pipeline against a stub client
  and asserts the right calls fire. Measured (2026-10-27, a synthetic suite in a temp directory): 96 cells with
  one JD each plus 24 pairs (120 fixtures, 2.6 MB) checks in about 1.4 s, 0.3 s of it the pairs.
- **Freeze it.** `python -m evals.golden_set freeze` sets a draft to `frozen`, and refuses one that `check`
  finds a problem in. After that `pairs`, `manifest` and the paid prose generator refuse to write, and
  `check` (and the gate, `tests/test_golden_freeze.py`) holds every file and the manifest to the first frozen
  manifest in git history. An edit that updates the hash too, a set put back to `draft` and a second freeze
  are all reported. There is no way to reopen a frozen version: a change goes in a new one. The check needs the
  full history, so a shallow clone fails it (`git fetch --unshallow`). A change to the builder that alters a
  frozen cell fails `check` too. The committed set is still `draft`.
- **Waivers.** A converted persona has one summary, no role intros, no refinement notes and no
  clarifications, so four richness checks fail for it; a waiver in `manifest.json` names each one, the checker
  requires the list to be exact, and a `frozen` suite may list none. The three converted pilots were replaced by
  generated cells in item 191, so the list is empty; the mechanism stays for a converted cell.
- **The prose generator** (`python -m evals.golden_author`) is **paid**. Its model is `claude-opus-5-5`, a pin of
  its own, at effort `medium` with adaptive thinking (Opus 5.5 cannot turn thinking off; effort is the only
  lever). It wrote the committed set under prompt `golden-author-2`. Name the cells with `--cell PROFESSION:LEVEL`
  (repeatable) or `--profession` with `--level`; it needs `--confirm-paid`, `--max-spend USD` (this run) and
  `--max-total-spend USD` (all author spend in the call log, across runs, counting the requests of cells that were
  rejected). It refuses a cell that exists, or passes over it with `--skip-existing`, so a stopped run starts
  again where it stopped; it writes a cell only when every slot passes the checks, makes one attempt per request
  with a bounded wait, stops after two rejected cells in a row, keeps a rejected reply under `logs/golden_rejects/`,
  and asks Windows not to sleep during the run. Observed cost: the 96 committed cells cost $7.08 (entry $0.052, mid $0.067,
  senior $0.085 and lead $0.091 a cell), and the call log holds $7.88 for 110 requests because $0.80 went on cells
  that were discarded or lost to a fault; about three quarters of the output tokens are thinking, which is
  billed as output. A dry run (no `--confirm-paid`) prints the cells and sends nothing.
- **Attribution.** Occupation codes and titles come from the O\*NET 31.0 Database and O\*NET OnLine
  (CC BY 4.0, U.S. Department of Labor, Employment and Training Administration); `manifest.json` carries the
  credit text and what was read on which day. Every name, employer and address in the set is invented.

---

## Bootstrap engine (`evals/bootstrap.py`)

The bootstrap engine generates **annotation material in bulk**: it drives one
corpus `seed.json` against **N job descriptions** through the real product
pipeline (`analyze` → `clarify` → `generate`), then deterministically collates
the generated bullets/skills across JDs into a `bootstrap.json`. That file is the
durable contract the annotation loop (`eval/annotation-contract`) turns into
`expected.json` fixtures + an improvement brief.

```bash
python -m evals.bootstrap \
    --seed evals/fixtures/real/<name>/seed.json \
    --jd-dir path/to/jds/ \
    [--out PATH] [--grounding-signals] [--jaccard 0.75]
```

| Flag | Meaning |
|---|---|
| `--seed PATH` | Corpus `seed.json` (from `scripts.export_corpus_seed`). Imported into one in-memory SQLite via `seeded_session`; shared across all JDs. Eager-validated before any paid call. |
| `--jd-dir PATH` | Directory of JD files (`*.txt` / `*.jd`), one JD per file. Processed in sorted order. |
| `--out PATH` | Output path; must resolve under `evals/fixtures/real/`. Default `evals/fixtures/real/<candidate>/bootstrap.json`. |
| `--grounding-signals` | Score the deduplicated bullet representatives with DeBERTa NLI + MiniCheck-FT5 (eval-only; same opt-in as the runner). |
| `--jaccard FLOAT` | Cross-JD dedup similarity threshold (default 0.75). |

**What it does.** For each JD it builds context via
`db.build_context.build_context_set_from_db` (the same corpus→context path the
live app uses) and runs the public `analyze`/`clarify`/`generate` primitives —
the LLM-call logic is reused from `analyzer.py`, not duplicated, and the runner's
own paths are untouched. It then dedups every generated bullet and (separately)
every skill across all JDs at the Jaccard threshold: each item joins the first
cluster whose representative scores ≥ threshold, else opens a new cluster. The
collation is deterministic and LLM-free.

**Reading the dedup.** A cluster's `size` / `len(jd_files)` is the JD-invariance
signal. A bullet that recurs near-identically across many JDs (`jd_files` spans
several files) is **grounded core** — the candidate's real, JD-independent value.
A `size: 1` cluster is **JD-specific**: the model produced it for exactly one
posting. When that single-JD wording re-skins a source experience with the JD's
domain terms, tools, or claims not present in the corpus, it is **JD-pandering**
(the `jd_pandering` grounding slug) — the failure mode the cross-JD comparison
exists to surface. The optional grounding-signals pass scores the cluster
representatives against the corpus source as a second, model-based check.

**`bootstrap.json` schema (`bootstrap_schema_version: 1`):**

```json
{
  "bootstrap_schema_version": 1,
  "generator": "evals/bootstrap.py",
  "generated_at": "<utc iso>",
  "candidate_username": "<name>",
  "seed_path": "<path>",
  "prompt_version": "<PROMPT_VERSION at run time>",
  "jaccard_threshold": 0.75,
  "jd_count": 3,
  "jd_labels": [
    {"jd_file": "kafka-backend.txt", "title": "Senior Backend Engineer", "company": "Acme Robotics"}
  ],
  "per_jd": [
    {
      "jd_file": "kafka-backend.txt",
      "jd_label": {"title": "Senior Backend Engineer", "company": "Acme Robotics"},
      "run_id": "…",
      "analysis": { },
      "clarification_questions": [{"id": "", "text": "", "kind": ""}],
      "clarification_reasoning": "",
      "generated_resume": "…markdown…",
      "generated_cover_letter": "…",
      "bullets": ["…"],
      "skills": ["…"]
    }
  ],
  "dedup": {
    "bullets": {"cluster_count": 0, "clusters": [
      {"representative": "", "members": [], "jd_files": [], "size": 0}
    ]},
    "skills":  {"cluster_count": 0, "clusters": []}
  },
  "grounding_signals": null
}
```

The output lives under the gitignored `evals/fixtures/real/` tree (it carries
real PII); a `_within` write-path guard refuses to emit it anywhere else.

`jd_label` (F-14) is a best-effort, deterministic `(title, company)`
identification of the posting, derived from `jd.txt`'s own header text via
`hardening.extract_jd_label` — so a human doesn't have to open raw JD prose to
know what a run covered. `jd_labels` is a top-level projection of every
`per_jd[].jd_label`, for glanceability without scrolling past the
analysis/résumé blobs. Descriptive only — never a substitute for `jd_file`
identity checks.

---

## Annotation contract (`evals/annotation.py`)

The annotation contract is the **human-in-the-loop seam** of the tuning loop. A
`bootstrap.json` is raw material — generated bullets/skills deduped across JDs,
with the model's MiniCheck/NLI pre-scores attached. A human reads those clusters
and renders a verdict on each; this module turns those verdicts into (a) a
permanent `--suite real` regression fixture and (b) an improvement brief for the
next branch's prompt edits.

It is **deterministic and LLM-free**: it consumes `bootstrap.json`, it never calls
a model. The polished annotation **UI** is v1.0.5 (`feat/annotation-tab`) — it
wraps this same `annotations.json` format, so the file format is the durable
contract, not throwaway.

### Workflow

```bash
# 1. Emit a blank annotations.json skeleton beside the bootstrap.json.
python -m evals.annotation \
    --bootstrap evals/fixtures/real/<name>/bootstrap.json --emit-template

# 2. Open annotations.json and fill in a verdict (+ note / rewrite / pattern) on
#    each bullet & skill cluster, and a 0-5 rating on each clarification question.
#    The MiniCheck/NLI pre-scores are already inline, so you annotate with the
#    model's view in front of you.

# 3. Collate into a runnable fixture + the improvement brief.
python -m evals.annotation \
    --bootstrap evals/fixtures/real/<name>/bootstrap.json \
    --annotations evals/fixtures/real/<name>/annotations.json \
    --collate --jd-dir path/to/jds/

# 4. The fixture runs immediately as a real-suite regression check.
python evals/runner.py --suite real --seed evals/fixtures/real/<name>/seed.json
```

| Flag | Meaning |
|---|---|
| `--bootstrap PATH` | The `bootstrap.json` to annotate against. Schema version eager-validated. |
| `--emit-template` | Write a blank `annotations.json` skeleton beside the bootstrap (or `--out PATH`). |
| `--collate` | Collate a completed `annotations.json` into a fixture + brief. Needs `--annotations` + `--jd-dir`. |
| `--annotations PATH` | The completed annotations file (collate mode). |
| `--jd-dir PATH` | The JD directory used for the bootstrap — the anchor `jd.txt` is copied from here (the bootstrap stores JD *names*, not text). |
| `--fixture-slug NAME` | Fixture directory name (default `<candidate>-bootstrap`). |
| `--anchor-jd NAME` | Override the auto-picked anchor JD (default: the JD spanning the most bullet clusters — the most JD-invariant). |

### Verdict enum

Each bullet/skill cluster gets one disposition verdict; each maps 1:1 to a
collation action. The grounding *subtype* of a finding rides in `failed_rules`,
reusing the existing rubric vocabulary (`jd_pandering`, `invented_metric`,
`scope_inflation`, …).

| Verdict | Meaning | Collation effect |
|---|---|---|
| `keep` | Grounded core — the candidate's real, JD-independent value. | Skill reps → `must_keywords`. |
| `fix` | Salvageable but flawed; requires a non-empty `honest_rewrite`. | Brief: `rep → honest_rewrite` (worked-example seed). |
| `omit` | Real but should not appear (redundant/filler); implies `should_omit`. | Brief: omissions list. |
| `fabricated` | Invented / JD-pandering; requires a compilable `forbidden_pattern` regex. | Pattern → `forbidden_inventions`. |

### `annotations.json` schema (`annotation_schema_version: 1`)

```jsonc
{
  "annotation_schema_version": 1,
  "bootstrap_source": "<path to the bootstrap.json this annotates>",
  "bootstrap_fingerprint": "<sha256[:12] of bootstrap_source's content; the console moves it when it writes scores there>",
  "candidate_username": "<carried from bootstrap.json>",
  "prompt_version": "<carried — what was annotated>",
  "jd_labels": [
    {"jd_file": "a.txt", "title": "Senior Backend Engineer", "company": "Acme Robotics"}
  ],
  "bullets": [
    {
      "cluster_index": 0,                  // index into dedup.bullets.clusters
      "representative": "…",               // carried for readability + index join check
      "jd_files": ["a.txt", "b.txt"],      // carried from the cluster
      "size": 2,
      "nli_entailment_score": 0.83,        // inline pre-scores (null if no --grounding-signals run)
      "nli_contradiction_flag": false,
      "minicheck_grounding_score": 0.91,
      "verdict": "keep|fix|omit|fabricated",  // REQUIRED — blank in a fresh template
      "failed_rules": ["jd_pandering"],        // reused rubric slugs ([] for keep)
      "note": "…",
      "should_omit": false,
      "honest_rewrite": null,                  // REQUIRED non-empty when verdict=fix
      "forbidden_pattern": null                // REQUIRED compilable regex when verdict=fabricated
    }
  ],
  "skills": [ { /* same per-item shape; skills carry null pre-scores */ } ],
  "clarification_ratings": [
    { "jd_file": "a.txt", "question_id": "q1", "question_text": "…",
      "kind": "experience_probe", "rating": 4, "failed_rules": [], "note": "…" }
  ],
  "min_scores": { "grounding": 4.0, "keyword_coverage": 4.0, "ats_format": 4.0,
                  "tone": 3.0, "clarification_quality": 4.0 },
  "notes": "free-form annotator summary"
}
```

Validation is **fail-closed** (mirrors `seed_import.py`): an unsupported
`annotation_schema_version`, missing top-level collections, an unknown verdict, an
unknown `failed_rules` slug, a `fix` without an `honest_rewrite`, or a
`fabricated` without a *compilable* `forbidden_pattern` is rejected, not
half-collated. A freshly emitted template (blank verdicts) is intentionally
invalid until you fill it in.

`bootstrap_fingerprint` (item 13) content-verifies the `bootstrap_source` pin at
read time — collate refuses to trust a path whose target was silently
overwritten in place, instead of trusting path-existence alone. In the console,
load, Save, Score and Collate all answer such a pin with 409 and the reason. Scoring
rewrites the bootstrap, so it stores the new fingerprint with the scores, but only if the
old one matched. Save takes the scores and the pin from the server's files, never from
the browser, and refuses annotations built from another bootstrap (item 5). `jd_labels`
(F-14) is carried straight through from the bootstrap doc — never
re-derived — so a human opening this file sees every JD's identity without
cross-referencing `bootstrap_source`.

### What collation produces

- **`evals/fixtures/real/<slug>/expected.json`** — the exact field set
  `_load_fixture` reads: `candidate_name`, `must_keywords` (lowercased
  `keep`-skill reps), `forbidden_inventions` (the `fabricated` patterns, regex
  case preserved), `min_*_score` (from `min_scores` or the README defaults), a
  provenance `notes` stamp, and `jd_label` (F-14) — the anchor JD's own
  `(title, company)`, resolved by matching the anchor's `jd_file` against the
  bootstrap doc's `jd_labels`. Plus the anchor `jd.txt`, so the fixture runs
  under `--suite real --seed`.
- **`evals/fixtures/real/<candidate>/improvement_brief.md`** — fabrication
  patterns (widest-JD-span first), `fix` rewrites as `NOT OK → OK` worked-example
  seeds, omissions, clarification ratings (weakest first), and a **scorer
  agreement** section flagging where a human verdict disagrees with the inline
  MiniCheck/NLI pre-scores (this is how annotations validate the automated
  scorers). This is the source material the `tuning/draft-and-gate-skill` branch
  reads.

---

## Tune-from-annotations workflow (`/tune-from-annotations`)

The annotation contract produces an `improvement_brief.md` + a `--suite real`
fixture; the `/tune-from-annotations` skill is what turns that brief into a
**promoted prompt edit**. It is the annotations-driven sibling of
[`/prompt-tune`](../commands/prompt-tune.md): same prompt-override
primitive underneath, but it reads the brief (instead of asking the user for the
wording) and A/Bs against your real-data fixture.

The full loop, end to end:

```bash
# 1. Snapshot your corpus → seed.json (deterministic, LLM-free).
python -m scripts.export_corpus_seed --user <name>

# 2. Drive the seed against N JDs → bootstrap.json.
python -m evals.bootstrap --seed evals/fixtures/real/<name>/seed.json --jd-dir <jds>/

# 3. Emit a blank annotations.json, fill in verdicts, collate → fixture + brief.
python -m evals.annotation --bootstrap evals/fixtures/real/<name>/bootstrap.json --emit-template
#   …annotate annotations.json…
python -m evals.annotation --bootstrap evals/fixtures/real/<name>/bootstrap.json \
    --annotations evals/fixtures/real/<name>/annotations.json --collate --jd-dir <jds>/

# 4. Tune: draft a candidate from the brief, A/B it, promote on approval.
/tune-from-annotations --candidate <name>
```

What step 4 does (driven by the skill, not run by hand):

1. **Baseline** — runs `--suite real --seed` (the target) and `--suite anchor`
   (a regression canary), with **no** overrides.
2. **Draft** — the read-only `tune-drafter` subagent reads `improvement_brief.md`
   + the current target constant and returns the full candidate text; the skill
   writes it to `evals/_tune_candidate.json` (gitignored).
3. **Candidate** — re-runs both suites with
   `--prompt-overrides evals/_tune_candidate.json`; the run is logged as
   `prompt_version=candidate:<hash>`.
4. **Delta** — `python -m evals.tune --baseline <a>.jsonl --candidate <b>.jsonl`
   prints the per-`(fixture, rubric)` delta table for each suite (exit 2 if any
   rubric regressed by ≥ `REGRESSION_DELTA`):

   ```bash
   python -m evals.tune --baseline evals/results/<base>.jsonl \
       --candidate evals/results/<cand>.jsonl
   ```

5. **Promote** (only on explicit approval) — `Edit` the constant in `analyzer.py`,
   bump `PROMPT_VERSION` in the same commit, and log the before/after in
   [`TUNING_LOG.md`](TUNING_LOG.md).

### What the override primitive can (and can't) A/B

`--prompt-overrides` injects only the **system-prompt constants** in
`analyzer._BASE_SYSTEM_PROMPTS` — not the user-prompt builders. So a fix that
belongs in a user-prompt fragment (e.g. `_COVER_LETTER_RULES_BLOCK`, where the
cover-letter throat-clearing rule lives) is A/B'd as a **`SYSTEM_PROMPT`** worked
example instead — the AGENTS.md-prescribed way to teach a failure mode. If the
durable home turns out to be the user-prompt block, the promote step can write
there, but that exact constant is not measurable via the primitive — a documented
limitation, not extended here.

### `evals/tune.py`

The delta table is computed by a standalone, LLM-free helper. It reads result
JSONL only — it imports nothing from `runner.py` / `annotation.py` /
`bootstrap.py` / `seed_import.py`, so it can never perturb their paths. Skips
non-`ok` rows (drops `judge_error` / `pipeline_error`), means multiple rows per
pair (n>1 in one file), and flags a regression at the same `REGRESSION_DELTA` the
runner uses. `tests/test_tune.py` pins the behavior (no API calls).

---

## The in-browser tuning console (`/_dashboard`)

Everything above runs from the CLI. The same loop is now also driveable from the
browser: the diagnostics console at `http://localhost:5000/_dashboard` (served by
the running app, **localhost-only** by its own host-header guard) wraps the eval +
annotation + tuning machinery into a tabbed, click-through self-tuning loop. This
is the dev-doc home for that console; the user-facing
[`docs/user/walkthrough.md`](../docs/user/walkthrough.md) only flags that it exists.

The four shipped surfaces form one browser-driven loop — **produce → annotate →
grounding-score → run eval → A/B → read deltas** — ending at the single
irreversible step that stays a human/agent's job:

1. **Produce** *(Annotate tab → "① Produce a bootstrap")* — runs the live
   `analyze → clarify → generate` pipeline over pasted JDs for a candidate's corpus
   and dedups across JDs into a `bootstrap.json` (the same engine as
   [`evals/bootstrap.py`](#bootstrap-engine-evalsbootstrappy)). **Paid** Sonnet/Haiku
   (~70s/JD). Each browser bootstrap also snapshots the corpus `seed.json` that the
   grounding backfill + corpus-seeded runs need.
2. **Annotate** *(Annotate tab editor)* — render a `keep`/`fix`/`omit`/`fabricated`
   verdict on each bullet & skill cluster and rate each clarification question,
   writing the same [`annotations.json` contract](#annotation-contract-evalsannotationpy)
   the CLI produces (fail-closed, same validation). **Collate** emits the
   `expected.json` fixture + `improvement_brief.md`, and now also shows the run
   command **and** a "Run this fixture" button instead of dead-ending at a paste.
3. **Grounding-score** *("Score grounding" backfill)* — runs the offline DeBERTa
   NLI + MiniCheck scorers (L1/L2) over the fixture's bullets against its `seed.json`.
   **CPU-bound, no paid LLM call**; needs the `[eval-grounding]` extras (missing
   extras degrade to un-scored, never a 500). These heavy scorers stay **eval-time**
   only — never the hot path (RELEASE_ARC Key Decision #4).
4. **Run eval** *(Quality tab → "Run eval"; also the Annotate "Run this fixture"
   button)* — a localhost SSE `POST /api/eval/run` calls the importable
   `evals.runner.run_suite` core (see [How the runner works](#how-the-runner-works))
   with a `progress` sartor so the browser streams per-fixture/per-rubric progress.
   Suite/subset/grounding controls + a cost-band `confirm()` consent gate. **Paid.**
5. **A/B a candidate** *(Tuning tab)* — pick an `analyzer._BASE_SYSTEM_PROMPTS`
   constant ("Load current text" prefills the baseline), edit/paste a candidate, and
   run candidate-vs-baseline in the browser. A dedicated localhost SSE
   `POST /api/tune/run` drives `run_suite` **twice** — baseline (no overrides) then
   candidate (via [`analyzer.prompt_overrides()`](#candidate-prompt-overrides---prompt-overrides))
   — then renders the per-`(fixture, rubric)` delta with the LLM-free
   [`evals/tune.py`](#evalstunepy) helpers. The candidate run self-stamps
   `prompt_version=candidate:<hash>`, so it is kept out of the baseline views
   exactly like the `--prompt-overrides` CLI path. A 2×-cost `confirm()` gate (from about $0.70 to $0.80
   smoke / $1.10 to $1.20 full; with a fixture slug typed, one fixture: $0.25 to $0.30 / $0.35 to $0.45) guards the two paid runs. It mirrors `/api/eval/run`'s input
   contract, including the optional corpus-seed mode (`slug` + `username` →
   `evals/fixtures/real/<slug>/seed.json`).
6. **Promote** — **not** a console affordance, by design. Promoting a winning
   candidate stays the irreversible human/agent step: copy the candidate text into
   the constant in `analyzer.py`, bump `PROMPT_VERSION` in the same commit, and log
   the before/after in [`TUNING_LOG.md`](TUNING_LOG.md). No route ever edits
   `analyzer.py`.

The console is the click-through equivalent of the CLI loop documented above — same
`run_suite`, same `prompt_overrides()` primitive, same `evals/tune.py` delta, same
`annotations.json` contract. Reach for the CLI (`--prompt-overrides`,
[`/prompt-tune`](../commands/prompt-tune.md),
[`/tune-from-annotations`](#tune-from-annotations-workflow-tune-from-annotations))
when you want scripted/repeatable runs; reach for the console when you want to drive
the loop interactively and read the deltas inline.

---

## Writing a custom rubric

Add a new file at `evals/rubrics/{slug}.md`. The runner picks it up automatically (`--subset full` runs every `*.md` in `evals/rubrics/`).

Conventions for a new rubric file:

1. **Title** at the top: `# {Name} Rubric`
2. **One-paragraph purpose** — what dimension this scores
3. **Inputs section** — name the fields of the payload the judge should read
4. **Checks section** — concrete criteria. Numbered list works well.
5. **Scoring scale** — 0–5 with concrete descriptions per band
6. **Output format** — must be JSON, document the schema explicitly. Tell the judge "no markdown fences, no commentary outside the JSON."

The judge receives your rubric verbatim as the user message. Be precise; ambiguity in the rubric becomes inconsistency in the scores.

To include a new rubric in the smoke subset, edit `_select_rubrics()` in `evals/runner.py`. Default smoke is `grounding` only.

---

## Interpreting results

Each line in `evals/results/{timestamp}.jsonl` (schema_version 3):

```json
{
  "schema_version": 3,
  "score_max": 5.0,
  "timestamp": "2026-05-09T23:46:57.472+00:00",
  "source": "eval",
  "fixture": "data-scientist-junior",
  "jd_label": {"title": "Junior Data Scientist", "company": "Borealis Labs"},
  "rubric": "grounding",
  "score": 4.8,
  "reasons": [
    "All company names, dates, titles, and core credentials trace directly to original resume",
    "Reframing of experience bullets is legitimate paraphrase",
    "..."
  ],
  "failed_rules": [],
  "status": "ok",
  "prompt_version": "2026-05-09.1",
  "run_id": "a1b2c3d4e5f6",
  "deterministic_metrics": {
    "verb_diversity":      {"unique_verbs": 12, "total_bullets": 12, "diversity_ratio": 1.0,  "top_repeated": []},
    "specificity_density": {"total_bullets": 12, "bullets_with_metric": 1, "density": 0.083, "metric_count": 1},
    "grounding_overlap":   {"overlap_ratio": 0.21, "matched_ngrams": 138, "total_ngrams": 664, "missing_samples": ["..."], "n": 3}
  },
  "cost_usd": 0.1179,
  "pipeline_latency_ms": 130212,
  "anchor_version": "anchor-v1",
  "suite": "synthetic",
  "fixture_hash": "9f8e7d6c5b4a3210…",
  "rubric_version": "2026-05-09.1",
  "model_snapshots": {"sonnet": "claude-sonnet-5", "haiku": "claude-haiku-4-5-20251001", "haiku_judge": "claude-haiku-4-5-20251001"},
  "baseline_comparison": {"prev_score": 4.6, "delta": 0.2, "is_regression": false, "is_improvement": true},
  "phase_latencies_ms": {"analyze": 4200, "clarify": 2100, "generate": 5300},
  "grounding_signals": null,
  "eval_mode": "generate"
}
```

| Field | Meaning |
|---|---|
| `schema_version` | `1` = legacy integer-score records; `2` = float-score records with deterministic_metrics; `3` = adds `fixture_hash`/`anchor_version`/`suite`/`rubric_version`/`model_snapshots`/`baseline_comparison`/`phase_latencies_ms`/`grounding_signals`. Dashboard normalizes all three. |
| `score_max` | Always `5.0` for current rubrics; here for forward-compat if a future rubric adopts a different scale. |
| `fixture` | The fixture directory's basename — a slug, not the JD's identity. See `jd_label`. |
| `jd_label` | (F-14) Best-effort `{title, company}` naming the job posting this run graded — derived deterministically from `jd.txt`'s header via `hardening.extract_jd_label`. Blank fields on a miss; never gates anything. |
| `score` | 0.0–5.0 per the rubric's scale. Not compared against `expected.json:min_{rubric}_score` by the runner (those thresholds are recorded, not enforced) |
| `reasons` | Specific quoted evidence the judge cited. Each reason should reference a phrase from the generated artifact |
| `failed_rules` | Machine-friendly slugs from the rubric's vocabulary. Useful for grepping across many runs |
| `status` | `ok` (graded successfully), `judge_error` (judge response unparseable), `pipeline_error` (analyze/generate threw), `scenario_misaligned` (iteration_quality's scripted edit didn't land this run) |
| `prompt_version` | The `analyzer.PROMPT_VERSION` at run time. Lets the dashboard's score-over-time chart attribute regressions to a specific prompt revision. `candidate:<hash>` marks a run under `--prompt-overrides`, which the baseline views leave out. |
| `eval_mode` | `"generate"` (default — `analyzer.generate()`, the LLM path) or `"assemble"` (F-11 — the deterministic Compose → freeze → assemble path). See [Assembled runs](#assembled-runs---mode-assemble-f-11). `assemble`-mode records always carry `baseline_comparison: null` and are excluded from the regression gate. |
| `run_id` | 12-hex UUID shared by the analyze + generate calls that produced this output. Match against `logs/llm_calls.jsonl` to find the specific LLM calls behind any graded result. |
| `deterministic_metrics.verb_diversity` | Unique leading verbs / total bullets in generated resume. See `hardening.compute_verb_diversity`. |
| `deterministic_metrics.specificity_density` | Fraction of bullets containing at least one quantifier. See `hardening.compute_specificity_density`. |
| `deterministic_metrics.grounding_overlap` | 3-gram overlap between generated and source. **`missing_samples`** is the actionable signal for fabrication detection, not the ratio. See `hardening.compute_grounding_overlap`. |
| `cost_usd` | Sum of all `analyze` + `generate` calls for this fixture, derived from `logs/llm_calls.jsonl` via `hardening.compute_call_cost`, selecting the rows that carry this run's `trace_id` and the fixture's `case_id` (item 181: two runs overlapping on one fixture no longer sum together). Generation only: the eval-judge calls (`judge_*` rows) are excluded. |
| `pipeline_latency_ms` | End-to-end pipeline time excluding judge calls. |
| `anchor_version` | Which `evals/anchors/` snapshot this run graded against (`suite="anchor"` runs only carry a real value; otherwise the current fixture tree). |
| `suite` | `"synthetic"`, `"real"`, `"anchor"`, `"exploration"` or `"golden-v1"` — which fixture tree produced this fixture. |
| `fixture_hash` | sha256 of `jd.txt` + resume file + `expected.json` bytes — pins exactly which fixture content this record graded. Never includes `jd_label` (label derivation must not change what a rerun would hash). |
| `rubric_version` | The rubric file's own version marker, if the rubric declares one; `null` otherwise. |
| `model_snapshots` | The Sonnet, Haiku and judge model IDs in effect for this run, read from `analyzer.SONNET_MODEL` / `HAIKU_MODEL` and `JUDGE_MODEL` (all `hardening.MODEL_PRICING` keys), so a cost figure can always be traced to the pricing that produced it. Under `--model-override` the Sonnet / Haiku entries name the candidate actually sent; the judge never changes. |
| `model_overrides` | Present only on a candidate-model run: the `{pin name: candidate model id}` mapping given to `--model-override`. Absent on every ordinary record. With a `candidate:<hash>` `prompt_version` it is what `hardening.is_candidate_record` reads to keep the record out of the baseline views. |
| `judge_request_id` | The API request id of the judge call that produced this score; join it to the `judge_grade` row's `api_request_id` in `logs/llm_calls.jsonl` for the judge's model, settings and tokens. `null` when the call failed. |
| `trace_id`, `case_id`, `span_id` | (item 181) The run's trace id (32 hex, one per `run_suite` invocation), the case this record graded, and that case's span (16 hex). `case_id` is `<suite>/<name>` (item 182: `synthetic/pm-senior`, `anchor-v1/pm-senior`; the bare fixture name was one string for both), where the suite is `synthetic`, `real`, `anchor-v1` or `exploration`; the record's `fixture` field is still the bare name. Every call row the fixture's pipeline and judges wrote carries the same `trace_id` and `case_id`, with `parent_span_id` equal to this `span_id`, so a record's calls and spend are found by id, not by a time window. No schema bump: older records simply lack them. |
| `judge_cost_usd` | (item 181) On the fixture's `eval_composite` record only: the spend of the fixture's `judge_*` calls, which `cost_usd` leaves out by design. Run totals (`trace_id`, `judge_cost_usd`, `total_cost_usd`) are on `EvalRunResult`. |
| `baseline_comparison` | `null` for `assemble` mode or when no prior baseline exists; otherwise `{prev_score, delta, is_regression, is_improvement}` against `baseline_v1.json`. |
| `phase_latencies_ms` | Per-phase wall-clock breakdown (`analyze`/`clarify`/`generate`/…) of `pipeline_latency_ms`. |
| `grounding_signals` | `null` unless the run used `--grounding-signals`; otherwise the MiniCheck/NLI scorer output for this fixture. |
| `generated_resume_path`, `generated_cover_letter_path` | On every record written after the fixture's generation succeeded (rubric records, including the `clarification_quality` record written when clarify failed, iteration records and `eval_composite`): the path, relative to the output directory, of the file holding the exact text graded. `null` when the text was empty or missing (no file, not an error) or the file could not be written. Absent on the `pipeline_error` record written when generation itself failed, and on older records. See below. |
| `judge_raw_reply_path`, `distinctiveness_raw_reply_path` | Present only when that judge's reply arrived and yielded no usable grade (`status: judge_error` for a rubric): the path of the file holding the reply. `null` when the reply was empty or could not be written. |
| `sidecar_errors` | `{}`, or one entry per file (`resume`, `cover_letter`, `judge_raw`, `distinctiveness_raw`) that could not be written, as `"<error type>: <reason> (<path>)"` in at most 200 characters, the path shortened from the left and never the reason (dropped if the reason alone nearly fills the 200); or, for a file written with characters escaped, the fixed note `"UnicodeEncodeError: characters UTF-8 cannot encode were escaped (backslashreplace)"` (that file's path is set). |

### Generated text and raw judge replies

A run writes, beside `{timestamp}.jsonl`, a directory `{timestamp}.texts/{trace_id}/` holding per fixture:

- `{name}.resume.md` and `{name}.cover_letter.md`: the exact text the fixture generated (what the rubric judges get as `generated_resume` and `generated_cover_letter`; the distinctiveness judge sees the first 3,000 characters, the iteration judge an edited copy), written once, byte-for-byte (UTF-8, no newline translation). Two files, not one with separators, so no separator can be mistaken for content. An empty or missing text writes no file (its path is `null`; this is not an error). A character UTF-8 cannot encode (a lone surrogate) is written as a backslash escape such as `\ud800` and noted in `sidecar_errors`, so the rest of the text is still kept.
- `{name}.judge.{rubric}.txt` (and `{name}.distinctiveness-judge.txt`): only when that judge's reply arrived and yielded no usable grade (not JSON, a bare code fence, JSON that is not an object); the reply exactly as received, before any whitespace or code fence is removed. The record's outcome is what it was before this file existed (`judge_error`, with the same score and reasons). A reply that parsed is not kept: the record already holds the parsed verdict, and the call log row (`judge_request_id`) identifies the call.

`{name}` is the fixture name when it has only letters, digits, `.`, `_` and `-` and at most 60 characters; any other name becomes up to 40 such characters plus `-` and 8 hex characters of a SHA-256 of the name (so `日本語` and `日本語2` stay distinct, and the same name gets the same file name in every run). `-2`, `-3`, … is added if two fixtures in one run would otherwise share a name. Two runs that start in the same second append to one JSONL but get separate `{trace_id}` directories; the record's `trace_id` says which. Nothing is overwritten: a file that already exists is an error recorded in `sidecar_errors`; a failed write leaves no partial file and never fails the fixture. To read a record's résumé: open `<output directory>/<generated_resume_path>`. The baseline loader and the dashboard read `*.jsonl` only, so the directory changes nothing they show. `evals/results/` is gitignored, so nothing here is committed.

**Limits.** A relative path is at most 167 characters (22 for `{timestamp}.texts`, 32 for the trace id, 60 for the name, 51 for the longest suffix with a rubric name capped at 40, and the separators), plus a few for a `-2` suffix; with today's rubrics it is at most 148. On Windows without long paths enabled the whole path must stay under 260 characters, so an output directory longer than about 90 characters can make the writes fail; the failure is recorded in `sidecar_errors`, the run goes on, and no long-path prefix is used. A run that writes no record at all (its JSONL is deleted) removes its text directory too. A run cancelled after a fixture's text was written but before that fixture's first record keeps the text with no record pointing at it (the text is still useful; find it by the run's trace id).

The dashboard at `/_dashboard` reads `evals/results/*.jsonl`, normalizes legacy records, and renders four aggregations described in [How to read the dashboard](#how-to-read-the-dashboard) below.

### Deterministic post-generation metrics — ideal ranges

These ride along on every eval result's `deterministic_metrics` block. They're cheap to compute, LLM-free, and orthogonal to the LLM-judged scores — use them as a sanity check on the rubric verdicts. Not yet rendered as dashboard columns (item 32 restored the recent-eval table for fixture/rubric/score/status, not these three) — read the raw `evals/results/*.jsonl` record.

| Metric | Healthy range | Action when out of range |
|---|---|---|
| `verb_diversity.diversity_ratio` | ≥ 0.6 | < 0.5: inspect `top_repeated`. SYSTEM_PROMPT already discourages verb repetition; if it persists, strengthen with a worked example like the grounding one. |
| `specificity_density.density` | 0.30–0.80 | < 0.30: LLM under-quantified — likely paraphrasing real numbers from source into qualitative language. > 0.80: number-stuffing risk — cross-check grounding score. |
| `grounding_overlap.overlap_ratio` | 0.20–0.50 | The ratio alone is NOT a pass/fail signal. Always read `missing_samples` for items containing technology names, domain nouns, or company-specific phrases — those are the fabrication candidates. Pure-stopword n-grams are filtered out automatically. |
| `cost_usd` (per fixture) | $0.10–$0.15 (Sonnet 5 generation; judge calls excluded) | A spike usually means a longer-than-usual generation — check `pipeline_latency_ms` and the corresponding `logs/llm_calls.jsonl` entry's `output_tokens`. |

### How to read the dashboard

`http://localhost:5000/_dashboard` (only when `python app.py` is running locally).

Five views, top to bottom:

1. **LLM Calls — Summary** cards: count, errors, mean latency, cache-hit ratio, total tokens, **total cost USD**, **mean cost per call**. Cost is computed via `hardening.compute_call_cost` using the same `MODEL_PRICING` table the eval runner uses.
2. **LLM Calls — Recent**: per-call telemetry table. Filterable by date, user (use `eval:{fixture}` to isolate eval traffic), and model.
3. **Eval Quality — Aggregations**:
   - **Per-rubric pass rate** (bar chart): green ≥80%, amber 50-80%, red <50%. Quick health check.
   - **Score over time by rubric** (line chart): each point's tooltip labels its `prompt_version`. Use this to attribute score swings to specific prompt revisions.
   - **Rubric × fixture heatmap**: shows the most-recent score per (rubric, fixture) pair. Color is `hsl(120 * score/5, 60%, 30%)` — red for fail, green for pass. Hover for `prompt_version` and timestamp.
   - **Top failure modes** table: top-20 `failed_rules` slugs by record count (per-record dedup). The first two or three slugs tell you what the next prompt iteration should target.
4. **Eval Results — Recent**: per-rubric verdict rows including `prompt_version`, score, status, failed_rules, and (F-14, item 32) the fixture's `jd_label`. Most recent 200. Deleted in the v1.0.5 tabbed-console redesign (`edde81d`) and restored by item 32 as the Quality tab's "recent evals" tile.

When a tuning iteration is in progress: read the heatmap to find the red cell, the failure-mode table to identify the slug class, and the failing record's `deterministic_metrics.grounding_overlap.missing_samples` for the specific phrases to rule out in the next prompt edit. Then bump `PROMPT_VERSION`, re-run, and watch the score-over-time chart confirm the move.

See [`TUNING_LOG.md`](TUNING_LOG.md) for the running record of prompt iterations and what each one taught us.

### What to do with a failed rubric

Read `failed_rules` first — it tells you which class of failure occurred. Common patterns and where to look:

| Pattern | Likely cause | Where to fix |
|---|---|---|
| `scope_inflation` + `verb_overreach` | The model is overstating what's in source. Especially common on junior fixtures. | Tighten the GROUNDING rule in `analyzer.py:SYSTEM_PROMPT`. The `prompt-archaeologist` subagent is built for this. |
| `missing_must_keyword:X` | The model isn't integrating keyword X. | Often a prompt issue (output_format example doesn't show keyword integration well). Sometimes the keyword is genuinely irrelevant to the candidate's experience and shouldn't be required — re-evaluate the fixture's `must_keywords`. |
| `throat_clearing_opener` | Tone rubric caught a banned cover-letter opening | Adjust `cover_letter_rules` in `generate()`'s prompt. |
| `forbidden_pattern_match` | Grounding caught a regex from `expected.json:forbidden_inventions` | Inspect what was generated and trace back. Sometimes the regex is too broad and needs tightening; sometimes the model is genuinely hallucinating. |
| `length_overflow` / `length_under` | Generated artifact outside expected band | Check the output_format rules for length guidance; generate prompt may need a tighter bound. |
| Always-failing rubric | Rubric is too strict, or model is consistently failing this dimension | Re-read the rubric. If the criteria are right but the model can't meet them, that's a real prompt-engineering problem. |

The [`prompt-archaeologist`](../agents/prompt-archaeologist.md) subagent is purpose-built for this triage — feed it the failed result and it traces back to the specific SYSTEM_PROMPT rule that should have prevented the failure. It outputs a unified diff (does not apply changes).

---

## CI integration

`.github/workflows/ci.yml` runs the smoke subset on PRs labeled `eval`:

```yaml
eval-smoke:
  if: contains(github.event.pull_request.labels.*.name, 'eval')
  steps:
    - run: python evals/runner.py --suite synthetic --subset smoke
```

The `eval` label is opt-in because each labeled PR run costs ~$0.10 in API calls. Maintainers add the label when a PR touches `analyzer.py`, prompts, or anything that could affect output quality.

`ANTHROPIC_API_KEY` must be configured as a repo secret (Settings → Secrets and variables → Actions) for the eval-smoke job to authenticate. Without the secret the job fails with a clear error.

**CI eval scope:** grounding-rubric-only (`--subset smoke`) across the **3 committed synthetic fixtures**, label-gated on `eval`. The `eval-smoke` job has no `continue-on-error`, so the runner's exit `2` fails the required check.

### Do-not-regress: the gate is machine-enforced

The exit-`2` contract above is a real gate, not advisory: a sub-`PASS_THRESHOLD` rubric score **or** a regression past `REGRESSION_DELTA` (0.5) vs the committed `baseline_v1.json` returns exit `2` and fails CI. Because that contract is easy to weaken silently — drop `not regressions` from the `exit_code` line, loosen a threshold, add `continue-on-error` — it is itself pinned by an LLM-free meta-test, [`tests/test_eval_runner.py::TestEvalGateGuard`](../tests/test_eval_runner.py). The meta-test stubs the pipeline (no paid call, so it runs in the default `pytest`) and asserts **both** exit-`2` arms still fire: a grounding score below `PASS_THRESHOLD`, and a grounding score that passes the threshold but drops past `REGRESSION_DELTA` below a seeded baseline. If a future change softens the gate, this test goes red before the gate stops biting.

---

## Cost considerations

Per-run cost (Claude Sonnet 5 + Haiku 4.5 pricing):

| Subset | Pipeline calls | Grading calls | Total LLM calls | Approx. cost |
|---|---|---|---|---|
| `--subset smoke` (3 fixtures × the grounding rubric) | 15 (per fixture: 2 analyze, clarify, generate, distinctiveness judge) | 3 | 18 | from about $0.35 to $0.40 |
| `--subset full` (3 fixtures × every rubric) | 15 | 20 (19 rubric gradings, 1 iteration question) | 35 | from about $0.55 to $0.60* |

_* These are the `--estimate` floor (smoke $0.3431, full $0.5406, from `evals/catalog/costs.json`)
rounded up to 5 cents, with the high end the floor plus 10% rounded up for retries and cache misses.
The console's table of these bands is `window.SARTOR_EVAL_COST` in `dashboard/templates/dashboard.html`,
pinned to the estimate by `tests/test_dashboard_cost_copy.py`. `full` has not been measured as a real
run since the Sonnet 5 upgrade (2026-07-05); the smoke figure is checked by a live post-upgrade
measurement (2026-07-07 UX review, `docs/dev/reviews/2026-07-ux-review/`), 3 fixtures × ~$0.12 = ~$0.37,
about 8% over its floor._

`python evals/runner.py <your flags> --estimate` prints the plan's cost for any selection before you spend it (see [The eval catalog](#the-eval-catalog---list---estimate-and---max-spend)); add `--max-spend USD` to cap it.

Each new fixture adds 5 pipeline calls + one grading call per rubric (`iteration_quality` only for a fixture with an iteration scenario, which adds one more question call). The pipeline calls are the dominant cost (Sonnet input + output). Grading calls are cheap (Haiku, structured output, ~1024 max tokens).

To reduce cost:
- Use `--subset smoke` for routine PR runs; only use `--subset full` for prompt-engineering iterations
- Run `--fixture {single}` for targeted iteration on one failure mode
- Local-only runs of `--suite real` should be limited — don't run the full suite every iteration

---

## Troubleshooting

### `RuntimeError: ANTHROPIC_API_KEY not set`

Either `export ANTHROPIC_API_KEY=...` before the run, or place the key in `.api_key` at the project root (gitignored). Both are checked.

### `Fixture load failed: ... — No resume file in fixture {name}`

Fixture directory is missing `resume.md`, `resume.docx`, or `resume.pdf`. The runner checks all three extensions in order; provide at least one.

### `Fixture load failed: ... — [Errno 2] No such file or directory: '.../expected.json'`

Add `expected.json` to the fixture directory. Even a minimal one works:

```json
{"must_keywords": [], "forbidden_inventions": [], "min_grounding_score": 4}
```

### `Pipeline failed for {fixture}: ...`

The `analyze()` or `generate()` call threw. Common causes:
- `parse_resume` choking on a malformed `resume.md` (check the file for unbalanced markdown)
- API rate limit (429) — the runner doesn't auto-retry; re-run after a moment
- Network timeout — `_call_llm` uses streaming so very long generations shouldn't time out, but check `logs/llm_calls.jsonl` for the failed entry's `latency_ms`

### Judge returns score `null`

The judge's response wasn't valid JSON. Check the result file's `raw` field — that's the judge's actual output. Often the judge added explanatory prose around the JSON; tighten the rubric's "Output format" section to forbid that. Also consider explicitly telling the judge "no markdown code fences."

### All scores are 5

Either the model is genuinely doing great work (possible) or the rubrics are too lenient. The fact that the project's `data-scientist-junior` fixture currently scores 2 on grounding suggests the rubrics ARE tuned conservatively enough — if you see all 5s, look hard at your rubrics' scoring bands.

### CI eval-smoke job fails on a PR you didn't expect

Check the eval result file in the GitHub Actions log. The runner prints the JSONL path; the failed rubrics' `reasons` will show what the judge flagged. Common: a refactoring PR that reordered text in a prompt template can shift the model's output enough to fail grounding even though no rule changed.

---

## Future extensions

Several enhancements are scoped but not yet built:

- **Trend tracking** — aggregate scores by `prompt_version` over time so prompt regressions are visible on the dashboard
- **Auto-invocation of `eval-judge` from `/replay`** — for ad-hoc grading of a single regenerated output without a full eval run
- **Structured failure analysis** — group `failed_rules` slugs across runs to identify systemic issues
- ~~**A/B prompt comparison**~~ — **shipped** (v1.0.4) as the [`--prompt-overrides`](#candidate-prompt-overrides---prompt-overrides) flag + `analyzer.prompt_overrides()`; the [`/prompt-tune`](../commands/prompt-tune.md) skill drives the capture-baseline → candidate → diff → promote loop on top of it
- **Custom judge model** — `--judge-model` flag to override the default Haiku, useful for experimentation with Sonnet-as-judge

---

## Related files

| File | Role |
|---|---|
| [`analyzer.py:SYSTEM_PROMPT`](../analyzer.py) | The persona + ALWAYS/NEVER rules the eval ultimately measures |
| [`analyzer.py:_call_llm`](../analyzer.py) | Shared instrumentation; eval traffic appears in `logs/llm_calls.jsonl` with `username="eval:{fixture}"` |
| [`dashboard/routes.py`](../dashboard/routes.py) | Reads `evals/results/*.jsonl` for the Quality tab's aggregations (heatmap, baseline health, score trend, recent-eval table) |
| [`agents/eval-judge.md`](../agents/eval-judge.md) | Interactive subagent variant of the grading function |
| [`agents/prompt-archaeologist.md`](../agents/prompt-archaeologist.md) | Failure-triage subagent for failed rubrics |
| [`commands/eval.md`](../commands/eval.md) | Slash-command wrapper around `runner.py` |
| [`commands/prompt-tune.md`](../commands/prompt-tune.md) | A/B prompt comparison built on the harness |
| [`vision.md`](../vision.md) | Project-level reasoning for why eval is needed (deterministic-first, LLM-only-when-needed) |
