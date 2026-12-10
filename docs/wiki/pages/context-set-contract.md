# The context_set contract

> **Audience:** `dev`
> **Concept:** the `context_set` JSON artifact — the single contract every pipeline
> stage reads and writes; how it is built, what fields it carries, and the
> resolved-path containment guard that gates every route touching it.
> **Sources:** [`hardening.py`](../../../hardening.py) (`ContextSet`, `build_context_set`,
> `assemble_source_union`, `save_iteration_context`), [`web_infra/security.py`](../../../web_infra/security.py)
> (`_within`), [`db/build_context.py`](../../../db/build_context.py),
> [`docs/dev/architecture.md`](../../dev/architecture.md) §"context_set lifecycle".
> **Grounding:** per [`SCHEMA.md`](../SCHEMA.md); conclusions tagged `[synthesis]`.

---

## What it is

`context_set` is a single JSON object — a `TypedDict` — that is the contract between
every pipeline stage. The wizard's analyze → clarify → recommend → compose → generate →
iterate flow never passes Python objects stage-to-stage; each route loads the JSON file
from disk, mutates it, and writes it back, so the file IS the inter-stage state
`[synthesis]`. The type is declared as
[`hardening.py:ContextSet`](../../../hardening.py), split into a required base
([`hardening.py:_ContextSetRequired`](../../../hardening.py)) and the optional fields
the routes layer on (`class ContextSet(_ContextSetRequired, total=False)`).

## The required core

[`hardening.py:_ContextSetRequired`](../../../hardening.py) names exactly six fields,
all present from the first build: `timestamp`, `candidate`
([`CandidateInfo`](../../../hardening.py): name/email/phone/linkedin_url/website_url/
skills/certifications/education_summary/notes/profile_text/online_profile_text; in corpus
contexts also `education_lines` and `certification_lines`), `resume`
([`ResumeInfo`](../../../hardening.py): format/sections/text/filename/path),
`supplemental_resumes` (list of [`SupplementalResume`](../../../hardening.py)),
`job_description`, and `deterministic_analysis`
([`DeterministicAnalysisBlock`](../../../hardening.py): jd_keywords / resume_keywords /
keyword_overlap / ats_warnings). [`hardening.py:build_context_set`](../../../hardening.py)
is the deterministic builder — it assembles exactly these six from the parsed résumé,
config, profile text, and the keyword/ATS analysis. It contains no LLM call; the
analyze LLM output is attached afterward by the route, not by the builder `[synthesis]`.

## The optional fields routes layer on (`total=False`)

Everything past analyze is added on demand, so older context files round-trip unchanged
`[synthesis]`. The notable members of [`hardening.py:ContextSet`](../../../hardening.py):

- `llm_analysis`, `run_id` — written by `blueprints/analysis.py:run_analysis` after
  `analyze()` returns.
- `clarification_questions` / `clarifications` — the surfaced questions and the user's
  free-form answers (treated as first-person ground truth by `generate()`).
- `iteration` (0 = analyze-only; N = state after the Nth generation) and
  `parent_context_path` — the back-pointer that forms the audit chain.
- `edited_resume_text` / `edited_cover_letter_text` — typed preview edits. By default the
  next generate clears `edited_resume_text` (so it does not double-apply);
  `edited_cover_letter_text` is cleared only by a generate that produced a letter, so a
  résumé-only generate leaves a typed letter edit in place. Under `carry_edits=True` neither
  is cleared (see "Persistence and the iteration chain";
  [`hardening.py:resolve_cover_letter_after_generate`](../../../hardening.py), item 162).
- `last_generated_resume` / `last_generated_cover_letter` / `last_generated_json_resume`
  — the frozen-at-generation snapshot the frontend diffs the live preview against; the
  cached `md_to_json_resume()` makes preview == download with no LLM call.
  `last_generated_cover_letter` is replaced only when a generate produced a letter; a
  résumé-only generate keeps the parent's letter
  ([`hardening.py:resolve_cover_letter_after_generate`](../../../hardening.py), item 162).
- `career_corpus` (list of [`CorpusExperience`](../../../hardening.py)),
  `application_id` / `application_run_id`, `composition_overrides`, and
  `llm_recommendations` — the corpus-mode / DB-backed members (B.2–B.3 + the Compose
  step). Absent on file-based contexts.
- `experience_summary_items` — Epic A sprint A3: the candidate's active, approved
  per-role intro variants, grouped by experience
  (`{experience_id, company, items: [{id, text, label, has_outcome}]}`). Staged
  durably by [`db/build_context.py:_experience_summary_groups`](../../../db/build_context.py)
  (corpus mode only, one `WHERE … IN (…)` query, not N+1) so it survives to disk —
  it is legitimate grounding source material for
  [`analyzer.py:draft_experience_summaries`](../../../analyzer.py) that does NOT
  appear in the synthesized `resume.text`, so a metric scored without it would
  report a chosen or reworked role intro as fabrication. Typed `list[Any]`
  deliberately (not a nested TypedDict), because every consumer reads it back off
  JSON on disk or a fresher route-staged copy and must defensively isinstance-check
  each element `[synthesis]`.
- `approved_composition` — Generation-experience re-architecture Phase 4: the frozen,
  fully-resolved JSON Resume document (bullet/summary/skills text in final order plus a
  `meta.sartor` provenance block), written on Compose's explicit "Save and continue"
  (freeze), not on every autosave. When present, `/api/generate` renders it directly
  with **zero** résumé-body LLM calls instead of running `generate()` — see
  [[corpus-to-output-reach]] and [[pipeline-stages]] Step 5. `total=False`, so older
  contexts round-trip unchanged `[synthesis]`. Whether a given context counts as
  frozen is **not** a per-caller judgement: [`hardening.py:frozen_composition_doc`](../../../hardening.py)
  is the one predicate — corpus-mode, `approved_composition` is a dict, and that
  document has content. It lives here, in the module that owns this contract, because
  **two** independent implementations of "frozen" once existed — one in
  `blueprints/generation.py`, one in `blueprints/applications.py` — and disagreed;
  neither seam could host the shared one, since `applications` cannot import
  `generation` without closing the `generation` → `blueprints.templates` →
  `applications` import cycle. It is called from **six** sites today
  (`generation.py:_frozen_composition`, `applications.py:_pre_generate_hydration`,
  `applications.py:save_application_composition`, `applications.py:_read_freeze_state`,
  `applications.py:touch_application_composition`, and `hardening.py:composition_is_stale`,
  which builds on it rather than re-deriving it). The Step-5 wizard rail is a
  **consumer** of the answer, not a fourth implementation: it reads the server's flag
  and never computes the predicate (Epic A item 20; see [[corpus-to-output-reach]] and
  [[frontend-wizard]]). The frozen document's `meta.sartor.inputs_digest` (fix/frozen-composition-staleness,
  stamped by [`corpus_to_json_resume.py:freeze_approved_composition`](../../../corpus_to_json_resume.py))
  records the digest of the composition inputs at freeze time; [`hardening.py:composition_is_stale`](../../../hardening.py)
  later detects staleness when Compose edits move the inputs, so a frozen composition is marked stale
  when [`hardening.py:composition_inputs_digest`](../../../hardening.py) differs from the stamped value `[synthesis]`.
- `compose_corpus_edits` — fix/frozen-composition-staleness (items 106/66): counter of how many
  corpus edits this application's Compose has made (bullet text, approve, add title/intro, skill
  approve/deny). Bumped only by `POST /composition/touch`, which only Compose calls. One of
  [`hardening.py:COMPOSITION_INPUT_KEYS`](../../../hardening.py); a bump after a freeze makes
  `composition_is_stale` true. Absent = 0 `[synthesis]`.

## Two builders, one shape

There are two producers. The file-based [`hardening.py:build_context_set`](../../../hardening.py)
(used by the legacy path and by [`evals/runner.py`](../../../evals/runner.py), which
calls it to construct fixtures so the eval set is the real artifact `[synthesis]`), and
the DB-backed [`db/build_context.py:build_context_set_from_db`](../../../db/build_context.py).
The latter is documented as producing a ContextSet whose SHAPE matches the file-based
output exactly — same TypedDict keys, equivalent semantics — so existing prompts work
unchanged; only the data sourcing differs (`resume.text` synthesized from DB bullets,
`resume.format` "md", `resume.path` "", `supplemental_resumes` always `[]`). It also
creates the `application` + `application_run` rows that anchor the audit chain — see
[[application-audit-chain]].

## The source union (grounding's ground truth)

[`hardening.py:assemble_source_union`](../../../hardening.py) derives, from the
context_set, the exact set of texts that count as legitimate source material: the
primary `resume.text`, every supplemental's `text`, every clarification answer **for
this application**, and — D5 cross-JD reuse (`feat/clarifications-to-corpus`) — every
confirmed clarification answer reused from the candidate's *other* applications, read
off `context_set["prior_clarifications"]` (staged once by
`db/build_context.py:build_context_set_from_db`, corpus mode only), and — Epic A
sprint A3 — every active per-role intro variant's text, read off
`context_set["experience_summary_items"]` (see above). It is the single shared
definition consumed by both the iteration clarifier
([`hardening.py:compute_iteration_signals`](../../../hardening.py)) and the eval-time
fabricated-specifics check, so the two can never score against divergent source sets
`[synthesis]`. The carve-out that widens the grounding check to accept clarifications
(and the D5 prior-clarifications widen specifically) is canonical in AGENTS.md "LLM
prompts" — cited, not restated here (D5). See [[generation-and-grounding]].

## Composition staleness detection

[`hardening.py:COMPOSITION_INPUT_KEYS`](../../../hardening.py) names the five fields whose changes
can make a frozen composition stale: `composition_overrides`, `llm_recommendations`,
`llm_skill_recommendations`, `llm_summary_recommendation`, and `compose_corpus_edits`. On freeze,
[`corpus_to_json_resume.py:freeze_approved_composition`](../../../corpus_to_json_resume.py) stamps
`meta.sartor.inputs_digest` with [`hardening.py:composition_inputs_digest`](../../../hardening.py)
— a sha256 of those five keys' JSON-normalized values. Later, [`hardening.py:composition_is_stale`](../../../hardening.py)
compares the current digest to the stamped one to detect whether Compose has edited the composition
since the freeze. A mismatch means the frozen snapshot no longer reflects what Compose would approve
now, so the application must re-freeze to generate. Staleness is **not** stored as a flag — it is
**derived on read** so undoing an edit (reverting a Compose change) makes the snapshot fresh again
without special recovery logic `[synthesis]`.

## Persistence and the iteration chain

`save_context_set` writes iteration 0 (`context_<ts>.json`).
[`hardening.py:save_iteration_context`](../../../hardening.py) writes every subsequent
iteration as a NEW immutable child file (`context_<ts>_iter<N>.json`) rather than
mutating the parent: it deep-copies via a JSON round-trip, increments `iteration`, sets
`parent_context_path` to the parent, caches the frozen generation snapshot, and appends
an [`IterationNote`](../../../hardening.py). The chain of `parent_context_path` pointers
IS the audit trail — see [[iteration-audit-chain]]. By default (`carry_edits=False`), it
clears `edited_resume_text` so it does not re-apply on the next iteration, and clears
`edited_cover_letter_text` only when the generate produced a letter; a résumé-only
generate leaves the typed letter edit, and keeps the parent's
`last_generated_cover_letter` (item 162,
[`hardening.py:resolve_cover_letter_after_generate`](../../../hardening.py), applied in
[`hardening.py:save_iteration_context`](../../../hardening.py)). With `carry_edits=True`
(fix/frozen-composition-staleness, when the frozen path consumes no edits), it carries
forward the edit fields and the parent's cached JSON Resume render so the preview
continues showing them `[synthesis]`.

All writes to context files are serialized for safety against two distinct hazards.
[`hardening.py:write_context_atomic`](../../../hardening.py) closes **torn reads**: it
writes to a unique temp file and atomically moves it into place via `os.replace` (rather
than truncating in-place), so a concurrent reader always sees either the whole old file
or the whole new one. This is necessary on Windows where `Path.write_text` truncates
before writing, leaving a window where reads see empty or half-written JSON that fails
to parse. However, atomic writes do NOT prevent **lost updates**: when a route reads the
whole context dict, spends seconds in an LLM call, then writes the stale dict back, any
concurrent delta written during that window is silently erased. This was
live — a candidate's drafted positioning summary could vanish permanently after being
persisted. It is closed by [`hardening.py:context_transaction`](../../../hardening.py),
a context manager that acquires a per-file in-process lock, re-reads the file fresh
inside the lock (discarding the caller's optimistic pre-call copy), yields the dict to
the caller for delta application only (NOT for carrying stale sub-dicts back in), then
writes atomically on clean exit. The LLM call stays outside the lock — only the
microseconds-fast delta application is serialized — and transient staging keys are
never present on the fresh read, so the "don't leak staging keys into the iteration
chain" hazard disappears structurally. See
`tests/test_draft_summary.py:TestConcurrentContextWriters`,
[`docs/dev/diagnosis/compose-summary-draft-settle-hole.md`](../../dev/diagnosis/compose-summary-draft-settle-hole.md)
(the original twelve sites in `blueprints/applications.py`), and
[`docs/dev/diagnosis/context-write-lost-update-gap.md`](../../dev/diagnosis/context-write-lost-update-gap.md)
(five additional sites found in `blueprints/analysis.py` and `blueprints/generation.py`)
for the full evidence and design rationale.

## The containment guard

Because the context path arrives from the client, every route that loads or writes one
first checks [`web_infra/security.py:_within`](../../../web_infra/security.py): it
resolves the path and asserts it sits under `OUTPUT_DIR`
(`path.resolve().relative_to(parent.resolve())`), returning `403` otherwise. `_within`
(alongside `_safe_username`, which now takes an explicit `configs_dir` keyword rather
than reading a module global) moved out of `app.py` into the leaf `web_infra` package in
the app.py→blueprints decomposition (Sprint 8.3a), so every blueprint imports the same
definition instead of re-inlining it `[synthesis]`. This is the resolved-path half of the
project's filesystem gate (alongside `_safe_username` + `secure_filename`); the gate
itself is canonical in AGENTS.md "Key patterns" and enforced by the `route-security-lint`
hook (now scanning `app.py` + `blueprints/**.py`) — cited, not duplicated (D5). The guard
recurs at dozens of context-loading routes across `blueprints/analysis.py`,
`blueprints/generation.py`, and `blueprints/applications.py` `[synthesis]`.

## Related

- [[code-module-map]] — where `hardening.py` and the builders sit in the module graph.
- [[iteration-audit-chain]] — how `parent_context_path` threads the iteration files.
- [[pipeline-stages]] — the analyze→generate→iterate stages that read/write this file.
- [[deterministic-llm-boundary]] — why `build_context_set` carries no LLM call.
- [[corpus-data-model]] — the DB rows the `_from_db` builder projects into this shape.
- [[corpus-to-output-reach]] — how `approved_composition` is produced and consumed downstream.
- [[frontend-wizard]] — the wizard rail that gates Step 5 on this contract's `frozen_composition_doc` predicate.
