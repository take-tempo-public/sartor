# PROMPT_VERSION discipline + the prompt-override primitive

> **Audience:** `dev`
> **Concept:** why a single `PROMPT_VERSION` string must bump in the same commit as any prompt change, and how the eval prompt-override and model-override primitives A/B *candidate* prompts or models without editing the persona constants or model pins — quarantining candidate runs via `hardening.py:is_candidate_record` so they never pollute the baseline.
> **Sources:** [`analyzer.py`](../../../analyzer.py), [`evals/runner.py`](../../../evals/runner.py), [`hardening.py`](../../../hardening.py), [`AGENTS.md`](../../../AGENTS.md).
> **Grounding:** per [`SCHEMA.md`](../SCHEMA.md); conclusions tagged `[synthesis]`.

---

## The bump rule (canonical elsewhere — cited, not restated)

[`AGENTS.md`](../../../AGENTS.md) states the binding rule under "LLM prompts" /
"Eval observability": **when any prompt (or per-call prompt template) changes,
bump `PROMPT_VERSION` in the same commit** so observability and eval can
attribute behavior to a revision. Per design fork D5 that contract lives there,
not here — this page documents the *machinery* that makes the rule enforceable
and tunable, and links back to the rule.

**Note:** `PROMPT_VERSION` tracks LLM prompt changes for eval telemetry; **do not
confuse it with RELEASE versioning** ([`docs/governance/charter.md:D-7`](../../../docs/governance/charter.md)), which governs semantic version tags and PyPI package versions—a separate discipline.

## What `PROMPT_VERSION` is

A single module-level string, [`analyzer.py:PROMPT_VERSION`](../../../analyzer.py)
(`"2026-12-27.1"` at this ingest — chore/run-b-evalprep, item 41:
[`analyzer.py:_FIELD_VOCABULARY_RULE`](../../../analyzer.py) is appended to the system prompts of
`draft_positioning_summary`, `draft_gap_fill_bullets` and `suggest_skills`. It tells the model to
call work the evidence already shows by the field's standard term, taken from the field and not
from the job description, and to add no claim, with an OK / NOT OK pair. The `PROMPT_VERSION` comment says it
was not measured with real calls. The value before it, `"2026-12-13.2"`, was
feat/education-import-review, item 105: the extraction prompt describes an `education` array.
Before that, `"2026-12-10.2"` was fix/extraction-placement-handle-leak, item 140:
for a corpus context, [`analyzer.py:_analyze_extraction_prompt`](../../../analyzer.py) says that the
`keyword_placement` fields `suggested_location` and `how` are sentences the candidate reads,
and that a bullet is pointed at by its company, role title and own words in quotes, with an
OK / NOT OK pair. The value before it, `"2026-12-10.1"`, was
fix/corpus-prompt-field-issuer, item 202: for a corpus
context, [`analyzer.py:_stable_user_prefix`](../../../analyzer.py) prints one line per
education and certification row in `<candidate_profile>`, with the field of study and the
issuer; a context without those lines gets the same prefix as before. A change to prompt
input, with no instruction text changed. The two values before that were both
fix/llm-handle-leak-and-letter-date, item 140. `"2026-10-17.1"`: [`analyzer.py:_NO_HANDLES_IN_PROSE_RULE`](../../../analyzer.py) appended to 14 persona constants; both cover-letter prompts carry `<letter_date>` via [`analyzer.py:_letter_date_block()`](../../../analyzer.py) / [`analyzer.py:_clock_today`](../../../analyzer.py). `"2026-10-17.2"`, which superseded it: [`analyzer.py:_analyze_extraction_prompt`](../../../analyzer.py) and [`analyzer.py:_analyze_synthesis_prompt`](../../../analyzer.py) schemas reworded so a bullet is named by company and role or quote, never id).
Its own comment says to bump it when
`SYSTEM_PROMPT`, `CLARIFY_SYSTEM_PROMPT`, **or any per-call prompt template**
changes, because it "labels every JSONL telemetry record so quality regressions
can be attributed to a revision."

The label is stamped on every LLM call's telemetry: the `_emit_call_log` record
in [`analyzer.py`](../../../analyzer.py) writes `"prompt_version":
effective_prompt_version()` alongside `call`, `model`, token counts, and latency.
So the version is not advisory bookkeeping — it is the join key the dashboard's
score-over-time chart groups on `[synthesis]`.

## Why "same commit", and what does *not* count

If a prompt edit shipped without a bump, telemetry would attribute the new
behavior to the *old* version label, silently blending two distinct prompts in
one score series — the exact regression-attribution failure the field exists to
prevent `[synthesis]`. The discipline is the inverse of the cache argument: an
unchanged prompt **must not** bump (a spurious bump fragments the series and can
miss a cache hit) `[synthesis]`.

The boundary is "prompt **template** vs **data**." A concrete worked example: the
Compose bullet-reorder path carries the inline note that it "reorders DATA, not
the prompt template → no `PROMPT_VERSION` bump" ([`analyzer.py`](../../../analyzer.py),
near the `bullet_order` handling). Reordering the facts fed *into* a prompt is
not a prompt change; rewriting the template around them is.

## System-prompt lock and gate (enforced)

The bump rule for **system prompts** is now machine-enforced. [`tests/test_prompt_hash_gate.py`](../../../tests/test_prompt_hash_gate.py) (which runs inside `python -m scripts.gate`) recomputes a SHA-256 hash for each system prompt against [`evals/prompt_hashes.json`](../../../evals/prompt_hashes.json), the committed lock of hashes per prompt. The lock covers 19 prompts: the 17 constants in [`analyzer.py:_BASE_SYSTEM_PROMPTS`](../../../analyzer.py), plus [`analyzer.py:AVATAR_SYSTEM_PROMPT`](../../../analyzer.py) and [`onboarding/extract_experiences.py:EXTRACT_EXPERIENCES_SYSTEM_PROMPT`](../../../onboarding/extract_experiences.py). When a hash differs from the lock while its version (`PROMPT_VERSION` or `AVATAR_PROMPT_VERSION` for the avatar) is unchanged, the gate fails — naming the prompt — so a forgotten bump is caught at the pytest step `[synthesis]`. [`scripts/prompt_lock.py`](../../../scripts/prompt_lock.py) manages the lock with `--check` (validate) and `--write` (refresh after bumping); `--write` refuses to record a changed hash under an unchanged version, blocking attempts to edit around the rule. The binding rule lives at [`docs/governance/enforcement.md:C3`](../../../docs/governance/enforcement.md) `[synthesis]`.

Each call-log row also carries `prompt_sha256`, the hash of the system text actually sent ([`analyzer.py:_identity_fields`](../../../analyzer.py)); on the base path it equals the lock's hash for that prompt, and under `prompt_overrides` it is the override's hash. It is `None` when the call failed before a request was built. Nothing in the dashboard reads it yet `[synthesis]`.

**Declared limits:** the lock covers **system prompts only**. User-prompt templates are inline f-strings (~25 sites), so a change there stays under the convention (unenforced). A hand-edited lock (both hash and version edited) passes.

## The prompt-override primitive (eval tuning loop)

A/B-testing a candidate prompt by editing the persona constants would (a) ship an
untested prompt to production and (b) need a real `PROMPT_VERSION` bump — making
"try a variant" a committed change. The override primitive removes both costs.

It is a `ContextVar`-backed context manager,
[`analyzer.py:prompt_overrides`](../../../analyzer.py): you pass a mapping of
persona-constant **name** → replacement text; an unknown key raises `ValueError`
(fail loud — a typo'd name silently no-op'ing would mislabel a baseline run as a
candidate). An empty / `None` mapping is a no-op.

Resolution happens at every call site through
[`analyzer.py:_resolve_system_prompt`](../../../analyzer.py), which reads the
active override for `name` else falls back to the baseline in the
[`analyzer.py:_BASE_SYSTEM_PROMPTS`](../../../analyzer.py) registry. That registry
maps each overridable constant name (`SYSTEM_PROMPT`, `CLARIFY_SYSTEM_PROMPT`,
`RECOMMEND_SYSTEM_PROMPT`, … **17 keys** at this ingest) to its baseline value and
is defined at module end, after every constant exists. **Override scope is exactly
those named system-prompt constants** — not the dynamic user-prompt builders
`[synthesis]`.

The registry **grows** as calls join the shared funnel — it is not a fixed list.
The most recent addition is `DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT` (Epic A
sprint A3, 2026-08-09), registered alongside the new
`analyzer.py:draft_experience_summaries` call. Before that, `SCOPE_CHECK_SYSTEM_PROMPT`
(item 21, 2026-08-02) arrived when `check_refinement_scope` stopped calling
`client.messages.create` directly and moved onto `_parse_or_retry` with a named
persona constant; registering it is what makes that call A/B-able at all
([`analyzer.py:_BASE_SYSTEM_PROMPTS`](../../../analyzer.py),
[`analyzer.py:check_refinement_scope`](../../../analyzer.py)) `[synthesis]`. So a
count quoted anywhere (including the number above, and
`blueprints/diagnostics.py:tune_run_stream`'s docstring, which was reworded from
"the eight keys" to "the registered keys" for exactly this reason) is a snapshot;
`sorted(_BASE_SYSTEM_PROMPTS)` is the live answer, and the `ValueError` in
[`analyzer.py:prompt_overrides`](../../../analyzer.py) prints it.

## Quarantine: a candidate run never pollutes the baseline

[`analyzer.py:effective_prompt_version`](../../../analyzer.py) is the single
resolver for the stamp:

- **No active override** → returns `PROMPT_VERSION` verbatim.
- **Override active** → returns `candidate:<digest>`, where `<digest>` is the
  first 12 hex chars of a sha256 over the canonical (`sort_keys=True`) JSON of the
  override mapping — stable for a given candidate, so repeated runs of the same
  candidate share one label.

Because the stamp differs, prompt-override telemetry sorts into its own `candidate:*`
bucket. Model-override runs keep the real `PROMPT_VERSION` but are identified by the
`model_overrides` field. Both are filtered from the baseline via [`hardening.py:is_candidate_record`](../../../hardening.py),
which returns true for either `candidate:` prefix or a non-empty `model_overrides`
field, so neither pollutes the score-over-time baseline `[synthesis]`.

## Default-path byte-identity (why production is untouched)

The primitive is designed so the no-override path is **byte-identical** to the
pre-primitive code: with no override active, `_resolve_system_prompt` returns the
*identical constant object* (so the bytes sent to the API — and thus the
analyze→generate prompt cache — are unchanged), and `effective_prompt_version()`
returns `PROMPT_VERSION` verbatim. The module comment is explicit that only the
eval harness / `/prompt-tune` skill enter the context manager; the production
request path in `app.py` never does, so `analyze()` / `generate()` stay on the
default path.

## How the eval harness drives it

[`evals/runner.py`](../../../evals/runner.py) exposes `--prompt-overrides PATH`, a
JSON file mapping a prompt-constant name to candidate text. The CLI does the
file read + shape-validation (object of string→string, else exit 1); the
prompt-**name** validation happens once inside `run_suite`, before any paid LLM
call. When overrides are present `run_suite` enters `prompt_overrides(...)`,
computes the `candidate:<hash>` it will run under, and logs a loud warning that
the run is kept out of the regression baseline and the dashboard's baseline views.
Every result record then stamps
`effective_prompt_version()`. With no `--prompt-overrides`, `run_suite`'s default
invocation is byte-identical to the historical path (`prompt_overrides({})` is a
no-op). This is the substrate the `/prompt-tune` and v1.0.4 tuning loop build on
`[synthesis]`.

## A second version: AVATAR_PROMPT_VERSION

The doc-grounded assistant ("avatar", Sprint 7.5) is a **separate LLM subsystem** from the résumé pipeline — a different persona and **not an eval target** — so it carries its own [`analyzer.py:AVATAR_PROMPT_VERSION`](../../../analyzer.py) (`"2026-09-29.1"` at this ingest, per its own inline comment). When `AVATAR_SYSTEM_PROMPT` (the avatar's persona, [`analyzer.py:AVATAR_SYSTEM_PROMPT`](../../../analyzer.py)) changes, bump `AVATAR_PROMPT_VERSION` in the same commit; a tweak to the avatar's prompt should not force a bump to `PROMPT_VERSION`, which would muddy résumé score-over-time attribution on the dashboard `[synthesis]`. The avatar persona is intentionally **not** in the `_BASE_SYSTEM_PROMPTS` registry — the prompt-override machinery is résumé-scoped by construction, so the avatar is out of its reach.

It stamps the avatar's telemetry via an explicit `prompt_version` parameter. When `avatar_answer_streaming` calls [`analyzer.py:_call_llm_streaming`](../../../analyzer.py), it passes `prompt_version=AVATAR_PROMPT_VERSION` ([`analyzer.py:avatar_answer_streaming`](../../../analyzer.py)); the generator's finally block uses `prompt_version or effective_prompt_version()` (in the record built in [`analyzer.py:_call_llm_streaming`](../../../analyzer.py)), so the avatar's `avatar_answer` telemetry rows are stamped with `AVATAR_PROMPT_VERSION` directly, not with `PROMPT_VERSION` or a `candidate:<hash>` `[synthesis]`. The avatar's calls are separable in telemetry by both `call_kind="avatar_answer"` and `prompt_version=AVATAR_PROMPT_VERSION`, and the avatar is not an eval target `[synthesis]`.

## Related

- [[code-module-map]] — where `analyzer.py` sits in the module graph.
- [[llm-call-catalog]] — the call kinds whose telemetry the version stamps; the avatar's `avatar_answer` is one of them (stamped `AVATAR_PROMPT_VERSION`, not `PROMPT_VERSION`).
- [[eval-harness]] — `runner.py`, `--prompt-overrides`, model overrides via `analyzer.py:model_overrides()`, and the result records.
- [[deterministic-llm-boundary]] — the deterministic modules that never bump it.
