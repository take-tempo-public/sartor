# Generation and grounding

> **Audience:** `dev`
> **Concept:** how `generate()` produces the tailored résumé / cover-letter
> markdown, and the deterministic post-generation metrics that score whether it
> stayed grounded — the product enforcing on itself the same no-invention rule
> this wiki follows.
> **Sources:** [`analyzer.py`](../../../analyzer.py) (`generate`, the generate
> prompt's GROUNDING CHECK + worked examples, the D5 drafting calls),
> [`hardening.py`](../../../hardening.py) (the post-gen metric functions +
> `assemble_source_union`), [`db/build_context.py`](../../../db/build_context.py)
> (where `prior_clarifications` is staged), [`evals/runner.py`](../../../evals/runner.py)
> (the groundedness composite).
> **Grounding:** per [`SCHEMA.md`](../SCHEMA.md); conclusions tagged `[synthesis]`.

---

## The generate call

[`analyzer.py:generate`](../../../analyzer.py) is "Call 2: Generation" — the heavy
Sonnet call that turns the analysis + context_set into tailored `resume_content`
and (optionally) `cover_letter_content`. It is thin: it builds the prompt via
`_build_generate_prompt`, then hands off to `_parse_or_retry` with
`call_kind="generate"` and a `cached_user_prefix` from `_stable_user_prefix`
([`analyzer.py:generate`](../../../analyzer.py)). The same prompt powers the
token-streaming `generate_streaming` counterpart so SSE routes and non-streaming
callers share one prompt builder `[synthesis]`. When `with_cover_letter` is False
the cover-letter rules + schema line are dropped and the result still carries an
empty `cover_letter_content` so renderers never KeyError
([`analyzer.py:generate`](../../../analyzer.py)).

When `with_cover_letter` is true, both `_build_generate_prompt` and
[`analyzer.py:generate_cover_letter_against_resume`](../../../analyzer.py) include
a `<letter_date>` block read from [`analyzer.py:_letter_date_block`](../../../analyzer.py),
which calls [`analyzer.py:_clock_today`](../../../analyzer.py) to get today's date
formatted as (e.g.) "October 17, 2026". The block is injected into the user prompt
(never the cached prefix) with a direct instruction: the model must copy the date
exactly from `<letter_date>`, not invent one. The worked-example pair in
[`analyzer.py:_COVER_LETTER_RULES_BLOCK`](../../../analyzer.py) shows this expectation
(DATE: NOT OK to use a made-up date; OK to copy the `<letter_date>` value exactly).

The generate calls and the dedicated cover-letter call pass a `validation_context` built by
[`analyzer.py:_corpus_guard`](../../../analyzer.py) with `answered_q_ids=True`, so a prose id
handle in the response is retried once: a corpus experience, title or bullet id such as `b173`,
or the id of an answered clarification question
([`hardening.py:corpus_handles`](../../../hardening.py)). `generate` and `generate_streaming`
pass `hard_fields=_SHIPPED_FIELDS` (`resume_content`, `cover_letter_content`); the dedicated
letter call passes `hard_fields=("cover_letter_content",)`, the only shipped field its response
carries ([`analyzer.py:generate`](../../../analyzer.py),
[`analyzer.py:generate_streaming`](../../../analyzer.py),
[`analyzer.py:generate_cover_letter_against_resume`](../../../analyzer.py)). If a leak survives
the retry and sits in a hard field, the call raises `LLMResponseError`. A leak confined to other
fields (for example `changes_made`, `proofread_notes`) is accepted with a logged warning, and only
when every validation failure on that attempt is a handle leak
([`analyzer.py:_accept_soft_leaks`](../../../analyzer.py)). The guard is inert when nothing was
shipped: [`analyzer.py:_handle_guard`](../../../analyzer.py) returns `None` for an empty handle
set, which is a file-based context with no `career_corpus` and no answered clarification.

## The grounding check is the load-bearing prompt section

The résumé prompt's `<resume_rules>` opens with a **GROUNDING CHECK** applied
"before writing every bullet": each claim — *every number, technology, title,
company, and timeframe* — must trace to the résumé draft, a historical /
supplemental résumé, or a clarification answer; if YES the model may reframe and
keyword-align freely, if NO it must omit ([`analyzer.py`](../../../analyzer.py),
the GROUNDING CHECK block). First-person typed edits **and** clarification answers
are explicitly admitted as ground truth even when the original primary résumé did
not mention them — the carve-out AGENTS.md describes, kept surgical (the
no-invention rule still applies beyond that union) `[synthesis]`.

The teaching signal is the **worked-examples block** — OK / NOT-OK pairs that name
the failure mode in each NOT-OK line ([`analyzer.py`](../../../analyzer.py)):

- paraphrase OK; **inventing a technique / audience** not in source ("time-series
  forecasting", "executive stakeholders") NOT OK;
- restating tooling OK; **naming a vendor / cadence** not in source ("Jenkins",
  "nightly regression") NOT OK;
- "streamlined a workflow" OK; **scope inflation** ("team" → "organization-wide")
  NOT OK;
- echoing a typed edit OK; **extending it with a headcount** the candidate never
  typed ("50 enterprise customers") NOT OK;
- reordering experiences for relevance OK; **reconciling two roles' date ranges**
  onto one NOT OK (dates are immutable).

This pairing — a rule plus a concrete OK/NOT-OK example — is the convention
AGENTS.md mandates extending whenever a new failure mode is added `[synthesis]`.

## Corpus mode tightens grounding to verbatim selection

When the candidate has a corpus, `_build_generate_prompt` prepends a
`<corpus_mode>` block: every emitted bullet must EITHER reproduce a `<bullet>`
verbatim (recording its `id` in `selected_bullets`) OR be listed in
`proposed_new_bullets` for human review — "no other bullets are permitted"
([`analyzer.py`](../../../analyzer.py), the `corpus_mode_block` /
`GROUNDING for corpus mode` text). Dates carry an IMMUTABLE-ground-truth clause,
pinned titles/bullets are forced into the output, and an optional `<summary>` role
intro is verbatim ground truth too. The legacy GROUNDING CHECK still governs the
cover letter and any reframing language between bullets `[synthesis]`.

## The deterministic metrics that score grounding

The prompt is the *ask*; the deterministic metrics in
[`hardening.py`](../../../hardening.py) are the *audit* — no LLM, hot-path-safe,
so they can run on every generation. They share constants (`BULLET_LINE_RE`,
`METRIC_RE`, `STOP_WORDS`) so definitions never drift between metrics `[synthesis]`:

- [`hardening.py:compute_verb_diversity`](../../../hardening.py) — unique
  leading-verbs ÷ bullets; surfaces `top_repeated` offenders (recycled verbs).
- [`hardening.py:compute_specificity_density`](../../../hardening.py) — fraction of
  bullets carrying a metric; high density + low grounding = invented numbers.
- [`hardening.py:compute_top_third_density`](../../../hardening.py) — do the first
  3 bullets of the experience section surface the JD's top-3 essentials.
- [`hardening.py:compute_quantification_rate`](../../../hardening.py) — single float
  for the eval composite; shares `METRIC_RE` with specificity.
- [`hardening.py:compute_grounding_overlap`](../../../hardening.py) — fraction of
  generated 3-grams appearing verbatim in any source; the actionable output is
  `missing_samples` (non-stopword 3-grams absent from every source). The ratio
  alone is **not** pass/fail — legitimate rewriting lowers overlap.
- [`hardening.py:compute_fabricated_specifics`](../../../hardening.py) — the
  sharpened successor to `missing_samples`: per-bullet it extracts typed specifics
  (numbers / %, $, dates, durations, entity tokens), checks each against the source
  union with numeric tolerance + entity alias-normalization, and returns a
  severity-weighted `fabricated_specifics_rate` (numeric > entity) plus
  `flagged_samples`. Those keys are computed from bullets only. Non-bullet prose
  paragraphs ([`hardening.py:_prose_paragraphs`](../../../hardening.py)) are
  checked the same way and reported in separate keys (`total_prose_lines`,
  `prose_total_specifics`, `prose_flagged`, `per_prose_line`,
  `prose_flagged_samples`). When the caller passes `as_of` and the source's role
  dates yield a tenure, a years-of-experience figure within
  [`hardening.py:_years_claim_limit`](../../../hardening.py) is skipped and counted
  in `years_claims_skipped`; without `as_of` every such figure is checked like any
  other number. A flag-for-review signal, not a hard gate (UNCALIBRATED).
- [`hardening.py:compute_date_grounding`](../../../hardening.py) — the KW6 guard:
  bullet scans miss `### Company, Title\tStart – End` heading dates, so this
  multiset-compares heading year ranges against true corpus ranges, catching both
  **alteration** (a range in no experience) and **duplication** (one true range
  stamped on two headings). Warn-only — it never mutates the LLM output.

## One source union, one composite

[`hardening.py:assemble_source_union`](../../../hardening.py) is the *single*
definition of what counts as ground truth — primary résumé + supplementals +
clarification answers — and it deliberately mirrors what `generate()`'s widened
grounding check admits, so the iteration clarifier and the eval-time
fabricated-specifics check can never score against divergent source sets. It is
recomputed per iteration because the union grows as clarifications arrive
([`hardening.py:assemble_source_union`](../../../hardening.py)).

**D5 cross-JD reuse widens the union further.** `assemble_source_union` also folds
in `context_set["prior_clarifications"]` — confirmed clarification answers reused
from the candidate's OTHER applications, staged once by
[`db/build_context.py:build_context_set_from_db`](../../../db/build_context.py)
(corpus-mode only). This mirrors what the drafting calls that accept
`prior_clarifications`
([`analyzer.py:draft_positioning_summary`](../../../analyzer.py),
[`analyzer.py:draft_gap_fill_bullets`](../../../analyzer.py),
[`analyzer.py:suggest_skills`](../../../analyzer.py), and — Epic A sprint A3 —
[`analyzer.py:draft_experience_summaries`](../../../analyzer.py) — see
[[llm-call-catalog]]) are shown as legitimate grounding material via a
`<prior_clarifications>` prompt block once they start citing prior clarifications:
the metric must see the same union the prompt does, or it over-reports
legitimately-reused facts as fabrication. The **legacy `generate()` prompt is
untouched** — this carve-out is scoped to these drafting calls, not blanket (per
[`AGENTS.md`](../../../AGENTS.md) "LLM prompts") `[synthesis]`.

**A3 widens the union a second way, for a different reason.** Beyond D5's
cross-JD clarification reuse, `assemble_source_union` also folds in
`context_set["experience_summary_items"]` — the candidate's own active per-role
intro variants, staged by the same builder. These are real, candidate-authored
corpus text, but `db/build_context.py`'s synthesized `resume.text` never emits
them (it emits titles, bullets, skills, education and certifications only), so
without this widen a role intro the candidate wrote themselves — or a
`draft_experience_summaries` reframing of one — would score as fabricated
`[synthesis]`. The education and certification lines of that `resume.text` carry
the field of study and the issuer (item 196), and the lines the prompt's
`<candidate_profile>` prints (item 202) come from the same two formatters,
[`db/build_context.py:_education_line`](../../../db/build_context.py) and
[`db/build_context.py:_certification_line`](../../../db/build_context.py), so
they add nothing the union lacks `[synthesis]`.

The reportable signal is the **groundedness composite** in
[`evals/runner.py:_groundedness_composite`](../../../evals/runner.py): it folds the
L0 `fabricated_specifics_rate` into a 0–5 projection (`5 * (1 - rate)`) that plugs
into the dashboard's score-over-time chart, attributable by `prompt_version`.
`_enrich_groundedness` later layers in the eval-only L1/L2 (NLI + MiniCheck)
signals when `--grounding-signals` runs; default runs stay honest L0-only
([`evals/runner.py:_enrich_groundedness`](../../../evals/runner.py)).
`_post_generation_metrics` is where every metric above except
`compute_date_grounding` rides along on every eval record
([`evals/runner.py:_post_generation_metrics`](../../../evals/runner.py));
`compute_date_grounding` runs only on the live generate routes, through
`blueprints/generation.py:_check_date_grounding` (called from both
`blueprints/generation.py:run_generation` and
`blueprints/generation.py:run_generation_stream`).

## The recursion worth naming

The wiki's own grounding rule (a page may not assert past its sources — see
[`SCHEMA.md`](../SCHEMA.md)) is the *same rule* the product enforces on its LLM
output: synthesis may select, condense, and reframe, but never invent past the
source. `generate()`'s GROUNDING CHECK is to a tailored bullet what this wiki's
grounding contract is to a synthesized page `[synthesis]`. These metrics are
deterministic by mandate — the no-LLM boundary AGENTS.md draws around
`hardening.py` — referenced here, not restated (charter C-6).

## Related

- [[code-module-map]] — where `generate()` and the metrics sit in the module map.
- [[llm-call-catalog]] — the full set of LLM call kinds; `generate` is Call 2.
- [[deterministic-llm-boundary]] — why the metrics live in `hardening.py` (no LLM).
- [[eval-harness]] — the runner that assembles these metrics + the composite.
- [[document-rendering]] — what consumes the `# / ## / ###` markdown `generate()` emits.
