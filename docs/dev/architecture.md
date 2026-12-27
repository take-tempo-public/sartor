# Architecture — sartor.

> **Purpose:** developer-facing architecture overview. The system
> diagram, the module map, the DB schema, and the LLM routing table.
> One page that a new contributor (human or LLM) can skim to get
> oriented and then navigate the codebase confidently.
> **Audience:** `dev` — humans contributing PRs; LLM agents (Claude Code,
> sub-agents) onboarding to the repo.
> **Authoritative for:** the canonical pipeline shape, the on-disk
> data flow, the model assignment per LLM call, the DB ER model.
> When the code changes shape, this doc — including the four fenced
> Mermaid diagrams it embeds — must change with it.
> Sibling docs:
> [`CLAUDE.md`](../../CLAUDE.md) (contributor contract),
> [`docs/dev/PRODUCT_SHAPE.md`](PRODUCT_SHAPE.md) (product intent),
> [`docs/dev/perf/PERF_ANALYZE.md`](perf/PERF_ANALYZE.md) (analyze latency audit),
> [`vision.md`](../../vision.md) (LLM persona rules).

---

## System overview

Sartor is a local-first Flask app that tailors résumés and
optional cover letters to specific job descriptions. Analyze and
Clarify establish JD strategy and candidate detail; **all résumé
tailoring happens at Compose** (Sonnet 5 drafting against the JD
and corpus); final assembly is deterministic once Compose is
frozen — zero LLM calls for the résumé body (P1 hardening
boundary, charter C-6):

1. **Analyze** *(two-pass)* — Haiku 4.5 extraction (JD signals,
   keywords, typed hidden_qualities) → Sonnet 5 synthesis
   (comparison, suggestions, overall strategy). Produces strategy
   + keywords only — analyze does **not** select bullets.
2. **Clarify** *(optional, Haiku)* — surfaces real-but-undocumented
   candidate experience
3. **Compose** — `recommend_bullets` (Haiku) proposes an advisory
   bullet shortlist; a deterministic resolver
   (`(recommended ∪ added ∪ pinned ∪ accepted_generated) − excluded`,
   `corpus_to_json_resume.py:225`) decides the authoritative set,
   with the user's pins/excludes/adds always winning. Sonnet 5
   drafts JD-tailored content: `draft_positioning_summary`
   (summary), `draft_gap_fill_bullets` (new bullet proposals,
   accept/retire), and `draft_experience_summaries` (one batched call
   drafting a per-role intro line for every included role, keep/reject),
   plus Haiku `recommend_skills`/`suggest_skills`.
   User curates, then **"Save and continue" freezes** the
   composition into `approved_composition` — deterministic from
   that point on.
4. **Generate** — if Compose was frozen: **zero LLM calls**, the
   résumé body assembles directly from `approved_composition`.
   Without a frozen composition the server still falls back to the
   legacy Sonnet `generate()` call, but the wizard rail no longer
   reaches that path: Step 5 opens only when the server reports a
   frozen composition (item 20, `_wizardReachable` in `static/app.js`). The
   fallback is reachable only by a direct `POST /api/generate` (item 67).
   A Compose edit made after the freeze marks it **stale**
   (`hardening.composition_is_stale`): Step 5 re-locks and both generate
   routes refuse with a 409 until Save and continue re-approves (items 106/66,
   `fix/frozen-composition-staleness`). A request that would lose a *saved* typed
   edit is refused the same way, before any LLM call, with a 409
   `edits_would_be_discarded` naming what would go; the client confirms with the
   user and re-sends with `confirm_discard_edits: true` (item 170,
   `feat/confirm-before-overwriting-typed-edits`; `/api/generate-cover-letter`
   answers the same way for a typed letter edit).
5. **Surgical refinement** *(optional, corpus mode)* — Sonnet
   drafts a reworded bullet (`draft_surgical_refinement`, no new
   facts permitted); accepting loops back to Compose rather than
   re-invoking Generate.
6. **Iterate** *(optional, repeatable)* — clarify-iteration + a
   new Generate pass per round (same frozen/legacy branch as
   step 4); child context files chain via `parent_context_path`
7. **Generate cover letter** *(optional, Sonnet)* — against the
   finalized résumé, with the same refine/iterate affordances

Two steps sit outside that sequence. They're listed here because the user walkthrough
deliberately carries no route or model detail and points at this section:

- **Corpus import** (before any application): the Career corpus tab's **+ Import résumé**
  posts to `POST /api/users/<username>/corpus/ingest-resume`
  (`blueprints/corpus/curation.py:442`). The file is saved under `resumes/<user>/`, and one
  Haiku `extract_experiences` call splits it into roles and bullets. The new rows land as
  pending review (`is_pending_review=1`; the route's docstring, `curation.py:443-452`).
- **Post-generation metrics**: every generation carries deterministic metrics — verb
  diversity, specificity density, and `grounding_overlap`, the fabrication signal —
  computed in `hardening.py` (`compute_grounding_overlap`, `hardening.py:997`; assembled at
  `hardening.py:2026-2029`) against the same source union the drafting calls treat as
  ground truth. Preview edits are saved as the next round's baseline by
  `POST /api/save-edits` (`blueprints/generation.py:662`).

Full sequence diagram — rendered inline below (the single source; see [The four canonical diagrams](#the-four-canonical-diagrams)).

```mermaid
%% Pipeline of one full Sartor apply-run.
%% 
%% Shows the LLM calls that can fire across a single application,
%% the Flask route that triggers each, and which model is used.
%% analyze() is a TWO-PASS call: Haiku 4.5 extraction (JD signals) feeds
%% a Sonnet 5 synthesis pass (the analyze→generate cache writer) — it
%% produces strategy + keywords only, never bullet selection.
%% All résumé TAILORING happens at Compose: recommend_bullets (Haiku)
%% proposes an advisory shortlist; draft_positioning_summary,
%% draft_gap_fill_bullets and draft_experience_summaries (all Sonnet 5,
%% the last BATCHED across roles) draft JD-tailored content;
%% recommend_skills/suggest_skills (Haiku) handle skills. "Save and
%% continue" freezes the composition (approved_composition) —
%% Generate then assembles the résumé body with ZERO LLM calls
%% (Charter C-6). The wizard locks Step 5 until the composition is
%% frozen (static/app.js:7094), so the legacy generate() Sonnet call
%% (the else branch below) is reachable only by a direct POST (item 67).
%% draft_surgical_refinement (Sonnet 5) handles post-generate rewording
%% and loops back to Compose rather than re-calling Generate.
%% 
%% Renders natively on GitHub Markdown and in any Mermaid live editor.
%% Source: analyzer.py + blueprints/ route map (re-verified 2026-07-28
%% against the frozen-composition + Compose-time-drafting architecture;
%% originally verified 2026-05-25, two-pass analyze + clarify→Haiku
%% updated 2026-06-02, R1 Phase 2 / v1.0.3).

sequenceDiagram
    accTitle: Sartor apply-run pipeline sequence
    accDescr: Sequence diagram of one full apply-run across Analyze, optional Clarify, Compose (bullet shortlist, Compose-time Sonnet drafting, freeze), Template preview, Generate (frozen deterministic assemble vs legacy LLM fallback), optional surgical refinement looping back to Compose, optional repeatable Iterate, and optional Cover letter generation. Shows the user, the static/app.js frontend, the Flask blueprints, analyzer.py, the heavy-reasoning and structured-selection LLM tiers, the SQLite database, and the on-disk output directory, with the Flask route and analyzer call each step triggers.
    autonumber
    participant U as User
    participant FE as Frontend<br/>(static/app.js)
    participant APP as Flask blueprints
    participant ANL as analyzer.py
    participant SO as Sonnet 5
    participant HK as Haiku 4.5
    participant DB as SQLite<br/>(db/resume.sqlite)
    participant FS as Disk<br/>(output/&#60;user&#62;/)

    Note over U,FS: Step 1 — Analyze
    U->>FE: paste JD, click ANALYZE
    FE->>APP: POST /api/analyze
    APP->>DB: insert Application (status=draft) + ApplicationRun (iter 0)
    APP->>ANL: analyze(ctx, jd)
    Note over ANL: phase: extraction
    ANL->>HK: call_kind="analyze_extraction" (~10s, ~1.1k out)
    HK-->>ANL: JSON {essential_skills, hidden_qualities[typed], keyword_placement, ...}
    Note over ANL: phase: synthesis — cache writer<br/>(shares SYSTEM_PROMPT + user prefix with generate)
    ANL->>SO: call_kind="analyze_synthesis" (~58s, ~2.6k out)
    SO-->>ANL: JSON {comparison, suggestions, overall_strategy}
    Note over ANL: merge → AnalyzeResponse (combined p50 67.7s)
    ANL-->>APP: parsed result
    APP->>FS: save context_*.json (iter 0)
    APP-->>FE: 200 + context_path
    FE-->>U: Step 1 panel + Continue

    Note over U,FS: Step 2 — Clarify (optional)
    U->>FE: click GET CLARIFYING QUESTIONS
    FE->>APP: POST /api/clarify
    APP->>ANL: clarify(ctx)
    ANL->>HK: call_kind="clarify" (~7.5s)
    HK-->>ANL: 3-5 questions
    ANL-->>APP: questions
    APP->>FS: write back to same context file
    APP-->>FE: questions
    FE-->>U: render Q&A form
    U->>FE: submit answers
    FE->>APP: POST /api/answer-clarifications
    APP->>FS: merge answers into context

    Note over U,FS: Step 3 — Compose (bullet shortlist + LLM tailoring + curation + freeze)
    FE->>APP: POST /api/applications/&#60;id&#62;/recommend (auto)
    APP->>ANL: recommend_bullets(ctx)
    ANL->>HK: call_kind="recommend" (~8s)
    HK-->>ANL: bullet_ids[] per experience (advisory shortlist only)
    ANL-->>APP: recommendations
    APP->>FS: write llm_recommendations to context
    FE->>APP: POST /api/applications/&#60;id&#62;/draft-summary (auto, once)
    APP->>ANL: draft_positioning_summary(ctx, jd)
    ANL->>SO: call_kind="draft_summary"
    SO-->>ANL: drafted two-sentence summary
    ANL-->>APP: draft
    APP->>FS: write composition_overrides.summary_text
    FE->>APP: POST /api/applications/&#60;id&#62;/draft-gap-fill (auto, once)
    APP->>ANL: draft_gap_fill_bullets(ctx, jd)
    ANL->>SO: call_kind="draft_gap_fill"
    SO-->>ANL: proposed new bullets, JD-driven + corpus-grounded
    ANL-->>APP: proposals
    APP->>FS: write llm_gap_fill_proposals (transient — accept creates a pending Bullet)
    FE->>APP: POST /api/applications/&#60;id&#62;/draft-experience-summaries (on "Add role intros" opt-in, or explicit)
    APP->>ANL: draft_experience_summaries(ctx, jd)
    ANL->>SO: call_kind="draft_experience_summary" (ONE call, every included role)
    SO-->>ANL: one JD-fitted intro line per role (roles with thin evidence omitted)
    ANL-->>APP: drafts
    APP->>FS: write llm_experience_summary_drafts (transient — keep creates a pending ExperienceSummaryItem)
    FE->>APP: POST .../recommend-skills or /suggest-skills (auto or user "Suggest")
    APP->>ANL: recommend_skills / suggest_skills
    ANL->>HK: call_kind="recommend_skill" / "suggest_skill"
    HK-->>ANL: skill ordering / proposed new skills (pending review)
    U->>FE: pin/exclude/add bullets, accept/retire gap-fill, approve skills
    FE->>APP: POST /api/applications/&#60;id&#62;/composition
    APP->>FS: write composition_overrides (deterministic resolver — see step overview above)
    U->>FE: click SAVE AND CONTINUE
    FE->>APP: POST .../composition {freeze:true}
    APP->>DB: freeze_approved_composition()
    Note over DB: deterministic JSON Resume snapshot + work_provenance<br/>(no LLM — corpus_to_json_resume.py:349)
    DB-->>APP: approved_composition
    APP->>FS: write approved_composition to context

    Note over U,FS: Step 4 — Template (live preview, no LLM)
    U->>FE: select persona
    FE->>APP: GET /api/applications/&#60;id&#62;/preview?template_id=N
    APP->>DB: approved_composition if frozen, else build_json_resume_from_corpus()
    DB-->>APP: JSON Resume v1.0 doc
    APP-->>FE: rendered HTML
    FE-->>U: iframe shows live preview (byte-identical to eventual download)

    Note over U,FS: Step 5 — Generate
    U->>FE: click GENERATE
    FE->>APP: POST /api/generate
    alt frozen — Compose was completed (the common path)
        APP->>APP: _assemble_from_frozen_composition(frozen_doc)
        Note over APP: Charter C-6: ZERO LLM calls for the résumé body.<br/>markdown + selected_bullets derived from approved_composition.work_provenance
        APP->>FS: write resume_*.docx / .pdf / .md directly from the JSON Resume doc
    else legacy — no frozen composition (direct POST only, the wizard locks Step 5 until frozen, item 67)
        APP->>ANL: generate(ctx, with_cover_letter=False)
        ANL->>SO: call_kind="generate" (~50s, ~2.3k out)
        SO-->>ANL: {resume_content, changes_summary}
        ANL-->>APP: parsed
        APP->>FS: write resume_*.docx / .pdf / .md
    end
    APP->>FS: save_iteration_context() → context_*_iter1.json
    APP->>DB: write generated output back onto the iter-0 ApplicationRun
    APP-->>FE: paths + previews
    FE-->>U: Step 6 panel with downloads

    Note over U,FS: Step 5b — Surgical refinement (optional, corpus mode — loops back to Compose)
    U->>FE: select résumé text, request a targeted rewrite
    FE->>APP: POST /api/validate-refinement
    APP->>ANL: check_refinement_scope()
    ANL->>HK: call_kind="check_refinement_scope" (max_tokens=128)
    HK-->>ANL: {valid, reason?}
    FE->>APP: POST /api/applications/&#60;id&#62;/draft-refinement
    APP->>ANL: draft_surgical_refinement(ctx, jd)
    ANL->>SO: call_kind="draft_surgical_refinement"
    SO-->>ANL: reworded bullet (no new facts permitted)
    U->>FE: accept
    FE->>APP: POST /api/applications/&#60;id&#62;/accept-refinement
    APP->>FS: write accepted bullet (deterministic)
    APP-->>FE: wizardGoTo(3) — back to Compose
    Note over FE: does NOT re-invoke /api/generate

    Note over U,FS: Step 6 — Iterate (optional, repeatable)
    U->>FE: edit preview, click ITERATE CLARIFY
    FE->>APP: POST /api/iterate-clarify
    APP->>ANL: clarify_iteration(ctx, edits, signals)
    ANL->>SO: call_kind="iterate_clarify" (~14s)
    SO-->>ANL: 3-5 follow-up questions
    APP->>FS: append to clarification_questions
    U->>FE: submit answers, click GENERATE again
    FE->>APP: POST /api/generate (again — same frozen/legacy branch as Step 5)
    Note over APP: child context: parent_context_path chain

    Note over U,FS: Optional — Cover letter
    U->>FE: click + GENERATE COVER LETTER
    FE->>APP: POST /api/generate-cover-letter
    APP->>ANL: generate_cover_letter_against_resume()
    ANL->>SO: call_kind="generate_cover_letter" (~17s)
    SO-->>ANL: {cover_letter_content}
    APP->>FS: write cover_*.docx / .pdf / .md
    APP->>DB: write generated_cover_letter_md onto the run row
    APP-->>FE: preview
```

*(This fenced diagram is the single source as of v1.0.9 — the standalone `docs/diagrams/pipeline.mmd` copy was retired to remove the two-copy sync-drift risk.)*

### The four canonical diagrams

As of v1.0.9 (`docs/diagrams-a11y`), these four fenced Mermaid blocks are
the **single source** — the standalone `docs/diagrams/*.mmd` copies were
retired to remove the two-copy sync-drift risk that "edit either copy and
keep both in sync" relied on discipline alone to prevent. Each block now
also carries `accTitle`/`accDescr` a11y directives for screen readers.

| Diagram | Source | Purpose |
|---|---|---|
| Pipeline (§System overview, above) | `analyzer.py` + `blueprints/` route map | One full apply-run, sequence-diagram view |
| Persistence (§Persistence model) | `db/models.py` | DB tables + FK relationships + cascade behavior |
| Data flow (§context_set lifecycle) | `hardening.py` + route handlers | `context_set` lifecycle across iterations |
| LLM routing (§LLM routing + cost) | `analyzer.py` `_call_llm` sites + `docs/wiki/pages/llm-call-catalog.md` | Which route fires which model, and which calls share a cached prefix |

All four render natively on GitHub in a fenced `mermaid` block, and
parse cleanly by every modern LLM. Use a local Mermaid live editor
(`mermaid.live`) to preview changes before commit. `app.py` carries zero
`@app.route` handlers as of v1.0.8 (8.3h) — every route lives on a domain
blueprint (see [Module map](#module-map) below), so `blueprints/` is this
table's route-map source, not `app.py`.

> **Resolved 2026-07-28 (was: "Known staleness," 2026-07-07, F-22).** The
> prior note here covered only the model-version labels ("Sonnet 4.6" vs the
> running `claude-sonnet-5`) — those are now fixed inline throughout this
> file. The larger issue found on the same pass: all four diagrams
> (and this file's prose) still described the pipeline shape from *before*
> `fix/compose-frozen-composition` (merged 2026-07-06) — missing the
> Compose-time Sonnet drafting calls (`draft_positioning_summary`,
> `draft_gap_fill_bullets`), the freeze step (`approved_composition`), and
> the frozen-vs-legacy branch at Generate. That structural gap is fixed as
> of this edit; `docs/wiki/pages/pipeline-stages.md` and
> `docs/wiki/pages/llm-call-catalog.md` were already accurate and served as
> the source for this refresh.

---

## Module map

Every module has one stated purpose; code that belongs elsewhere goes elsewhere. The table
covers the root modules, then the packages. It names each module's main public surface and
does not count routes or files. Counts drift, so re-derive them when you need them (for
routes: `grep -rcE '@[a-z_]+\.(route|get|post|put|patch|delete)\(' blueprints/`).

**Root modules**

| File | Purpose | Key public surface | What NOT to put here |
|---|---|---|---|
| [`app.py`](../../app.py) | Thin composition root — the `create_app(Config)` application factory, the module-level WSGI / console handle (`app = create_app()`), and `main()`. It holds no routes: every route lives on a blueprint, and the security/config helpers live in `web_infra/` | `create_app()`, `register_blueprints()`, `main()` | route handlers, path globals, per-request helpers; LLM calls; parsing logic |
| [`config.py`](../../config.py) | The typed application configuration the factory is built from (paths and flags, injected rather than read from globals) | `Config` | request handling, business logic |
| [`analyzer.py`](../../analyzer.py) | All LLM calls; system prompts; response parsing | `analyze()`, `clarify()`, `clarify_iteration()`, `recommend_bullets()`, `recommend_summaries()`, `generate()`, `generate_cover_letter_against_resume()`, `_parse_or_retry()`, `SYSTEM_PROMPT` family | Filesystem I/O, route handling, schema definitions |
| [`hardening.py`](../../hardening.py) | Deterministic Python: keyword extraction, ATS checks, context-set lifecycle, post-generation metrics | `build_context_set()`, `save_iteration_context()`, `summarize_recent_edits()`, `compute_iteration_signals()`, `ContextSet` TypedDict, verb-diversity / specificity / grounding scorers | LLM calls (P1 hardening boundary) |
| [`generator.py`](../../generator.py) | Document output: .md / .docx / .pdf | `generate_resume()`, `generate_resume_from_json_resume()`, `generate_cover_letter()`, `_write_docx_from_json_resume()`, `_render_pdf_from_json()`, `BULLET_RE` normalizer | LLM calls, parsing of LLM responses |
| [`parser.py`](../../parser.py) | Résumé file parsing (.docx / .pdf / .md → structured dict) | `parse_resume()`, format-specific helpers | LLM calls, document generation |
| [`pdf_render.py`](../../pdf_render.py) | Jinja2 + Playwright PDF and live-preview render | `render_pdf()`, `render_html_string()`, `html_template_path_for()` | LLM calls, route handling |
| [`json_resume.py`](../../json_resume.py) | JSON Resume v1.0 normalizer for markdown → structured | `md_to_json_resume()`, `SCHEMA_URI` | LLM calls, generation |
| [`corpus_to_json_resume.py`](../../corpus_to_json_resume.py) | Build JSON Resume doc directly from corpus DB rows + composition overrides | `build_json_resume_from_corpus()` | LLM calls, route handling |
| [`docx_to_persona_html.py`](../../docx_to_persona_html.py) | Deterministic HTML+CSS preview companion for an uploaded persona `.docx` (so the live preview matches the template) | `generate_companion()`, `resolve_companion_html()`, `extract_persona_style()`, `detect_layout_fidelity()` | LLM calls, route handling |
| [`scraper.py`](../../scraper.py) | LinkedIn / portfolio URL fetch (best-effort) | `fetch_url_content()`, `fetch_profile_content()` | LLM calls, processing |
| [`preflight.py`](../../preflight.py) | Capability preflight: what this machine can do (Python, OS, Chromium, API key, vector index, container), asked before it matters; behind `--doctor` | `probe_all()`, `Capability`, the per-capability probes | LLM calls, installing anything |
| [`save_key.py`](../../save_key.py) | Save the API key read from standard input; what the [starters](starters.md) run in the container | `main()`, `write_api_key()` | asking Anthropic, anything that imports `app` |
| [`demo_fixtures.py`](../../demo_fixtures.py) | Canned analyzer payloads for offline demo mode (F-19): the app runs end to end with no API key | `is_demo_mode()`, `demo_analysis()`, `demo_generate()`, and one `demo_*` per analyzer call | real LLM calls, real user data |

**Packages**

| Package / file | Purpose | Key public surface | What NOT to put here |
|---|---|---|---|
| [`blueprints/`](../../blueprints/) | Every Flask route, one domain seam per module: `analysis`, `generation`, `corpus/` (a sub-package on one `corpus_bp`: experiences, summaries, skills, tags, curation, proposals, and `career_assets` for education + certifications; serializers in `_shared.py`), `templates` (persona templates + live preview; home of the `_resolve_persona_*` resolvers), `applications` (the application tracker + per-application Compose; home of `_load_application_owned`), `users` (the SPA shell + user/config CRUD), `diagnostics` (the console's paid and write routes, [diagnostics](diagnostics.md)) and `assistant` (the doc-grounded assistant's SSE route plus the `recall.sources` wiring and the lazily built `model2vec` embedder). Each seam registers without a `url_prefix` (except `assistant`, at `/api/assistant`), reads paths from `current_app.config`, imports `web_infra`, and never imports `app.py`. Which seams may import `anthropic` is fixed by the egress allowlist (`tests/test_egress_allowlist.py`) | one `*_bp` per module | the LLM call itself (that is `analyzer.py`); importing `app.py` |
| [`web_infra/`](../../web_infra/) | Cross-cutting HTTP-layer helpers shared by every blueprint: `security` (`_safe_username`, `_within`), `request_gates` (`_is_localhost_request`), `http` (SSE), `config_io`, `provisioning`, `clients` (the Anthropic client factory), `openapi` | `_safe_username()`, `_within()`, `_sse()`, `_get_client()`, `_is_localhost_request()` | route handlers; LLM calls |
| [`db/models.py`](../../db/models.py) | SQLAlchemy 2.0 ORM models — see persistence diagram | `Candidate`, `Experience`, `Bullet`, `SummaryItem`, `Application`, `ApplicationRun`, etc. | Route handlers, business logic |
| [`db/session.py`](../../db/session.py) | SQLAlchemy engine + session factory; Alembic migration runner | `init_db()`, `get_session()` | Business logic |
| [`db/migrations/`](../../db/migrations/) | Alembic migrations, one numbered revision per schema change | revision files | data fixes that aren't schema changes |
| [`db/build_context.py`](../../db/build_context.py) | Builds the `context_set` from the corpus DB (the corpus-mode counterpart of `hardening.build_context_set`); bullet scoring | `build_context_set_from_db()`, `score_corpus_bullet()` | Route handlers |
| [`db/persist_run.py`](../../db/persist_run.py) | Writes a generation's structured output (résumé markdown, selected bullets and titles, cover letter) back to the corpus DB as a run row | `persist_corpus_generation()`, `persist_cover_letter_md()` | LLM calls |
| [`db/ats_roundtrip.py`](../../db/ats_roundtrip.py) | ATS round-trip self-check: re-parses a generated `.docx` and compares it with what was meant to be written | `run_ats_roundtrip()` | LLM calls |
| [`onboarding/`](../../onboarding/) | One-shot import of file-based résumés into the corpus: `corpus_import` (the importer), `extract_experiences` (the Haiku extraction call, made through `analyzer._parse_or_retry`; on the egress allowlist), `experience_match` (duplicate-role merge scoring), `review_cli` | the importer entry points | request handling |
| [`recall/`](../../recall/) | **Memory substrate**: deterministic, provenance-stamped retrieval and assembly that *feeds* the doc-grounded assistant. The core is stdlib-only and refactor-immune (`tests/test_recall_boundary.py` enforces the boundary). `memory_source.InMemorySource` is the reference `Source`; `planes` is the access/disclosure filter (audience + scope). `recall/sources/` adds the injected `WikiSource` (S1), `GitGrepSource` (S2), `SessionSource` (S5-P1) and `VectorSource` (S3: brute-force cosine over a rebuildable sidecar, the one tier that imports `numpy`; embedder injected). The vector index is built offline by `scripts/build_vector_index.py` into the gitignored `db/vector_index/` | `Unit`, `Source`, `Scope`, `Context`, `assemble()`, `InMemorySource`, `filter_units()`, the four source tiers | LLM calls; `app.py`/`analyzer`/DB/Flask imports; **`model2vec`** (the embedder is injected by the wiring layer, which keeps the substrate embedder-agnostic and extractable); sartor-specific paths baked into the tiers |
| [`dashboard/`](../../dashboard/) | The diagnostics console's page at `/_dashboard`: server-rendered tabs over the LLM call log and eval results, plus `GET /_dashboard/api/run/<id>`. It never writes; its paid and write controls call `blueprints/diagnostics.py`. Per-tab reference: [diagnostics](diagnostics.md) | `dashboard_bp` | LLM calls, mutation |
| [`personas/bundled/`](../../personas/bundled/) | The bundled résumé templates, each a `.docx` + `.html` + `.css` triple (see [bundled templates](bundled-templates.md)) | template files | code |
| [`ui_pages/`](../../ui_pages/) | Framework-free Page Object Model for the wizard and the console, with one selector registry (`selectors.py`), shared by the Playwright UX suite and `scripts/capture_screenshots.py` | one page object per screen | test assertions (they belong in `tests/ux/`) |
| [`evals/runner.py`](../../evals/runner.py) | LLM eval harness — synthetic + real fixtures, 0.0-5.0 rubric scoring | `run_suite()`, `_load_baseline_scores()` | Production paths |
| [`evals/seed_import.py`](../../evals/seed_import.py) | Eval tooling: deterministic, LLM-free importer — the inverse of `export_corpus_seed`. Reads a `seed.json`, validates the schema version, and reconstructs the corpus into a fresh in-memory SQLite (PKs preserved) so the eval runner's `--seed` path drives `build_context_set_from_db` like the live pipeline. Not part of the runtime. | `import_seed()`, `seeded_session()`, `load_seed()`, `validate_seed()` | LLM calls, production import, pre-filtering (lives in `build_context_set_from_db`) |
| [`evals/bootstrap.py`](../../evals/bootstrap.py) | Eval tooling: drives one corpus seed against N JDs through the real `analyze`/`clarify`/`generate` pipeline, then deterministically dedups generated bullets/skills across JDs (Jaccard 0.75) into a gitignored `bootstrap.json` under `evals/fixtures/real/`. **Orchestrates LLM calls; dedup + collation are deterministic.** A `_within` guard refuses to write elsewhere. Not part of the runtime. | CLI — `python -m evals.bootstrap --seed <p> --jd-dir <d>`; `build_bootstrap_document()`, `dedup_texts()`, `run_pipeline_over_jds()` | Production import; duplicating LLM-call logic (reused from `analyzer.py`) |
| [`evals/annotation.py`](../../evals/annotation.py) | Eval tooling: **deterministic, LLM-free** annotation contract, from `bootstrap.json` to a `--suite real` fixture: a fail-closed validator, the blank `annotations.json` skeleton, and collation into `expected.json` + an improvement brief. A `_within` guard refuses to write outside `evals/fixtures/real/`. Not part of the runtime. | CLI — `python -m evals.annotation --bootstrap <p> --emit-template` / `--collate`; `validate_annotations()`, `build_annotation_template()`, `collate_expected()`, `build_improvement_brief()` | LLM calls; production import; editing prompt constants |
| [`evals/grounding_signals.py`](../../evals/grounding_signals.py) | Offline grounding scorers (DeBERTa NLI, MiniCheck-FT5) over generated bullets; needs the `[eval-grounding]` extras. Eval-only | `run_grounding_signals()`, `score_nli_bullets()`, `score_minicheck_bullets()` | production import |
| [`evals/tune.py`](../../evals/tune.py) | Deterministic candidate-vs-baseline delta table for the prompt-tuning loop | `build_delta_table()`, `format_delta_table()`, `load_scores()` | LLM calls |
| [`evals/field_vocabulary.py`](../../evals/field_vocabulary.py) | Eval tooling: deterministic, LLM-free score of which of a profession's golden skill names appear in a drafted text (item 41). It gates nothing | `score()`, `skill_names()`, `main()` | production import |
| [`evals/corpus_drafting_probe.py`](../../evals/corpus_drafting_probe.py) | A targeted corpus-mode probe for `analyzer.draft_experience_summaries` (A3) | `run()`, `main()` | production import |
| [`scripts/`](../../scripts/) | Tooling, never imported by the running app. The main groups: the quality gate (`gate.py`), CI and PR helpers (`ci_wait.py`), work tracking (`work_items.py`), the docs toolchain (`doc_registry.py`, `check_doc_*.py`, `docs_move.py`, `project_docs_to_mdx.py`, `wiki_relevance.py`, `wiki_freshness.py`), handoff provenance (`verify_doc_template.py`, `print_handoff_pointer.py`, `check_handoff_pointer.py`), the enforcement core (`enforcement/`, see [tooling](tooling.md)), eval and data tooling (`export_corpus_seed.py`, `perf_baseline.py`, `build_vector_index.py`), and screenshots (`capture_screenshots.py`) | CLIs (`python -m scripts.<name>`) | production import |

**Code that crosses modules.** When a blueprint route needs to call the LLM, it imports the
analyzer function. When the analyzer needs deterministic processing, it imports from
`hardening.py`. **These directions never reverse**: `hardening.py` does not import
`analyzer.py`, and neither `analyzer.py` nor any blueprint imports `app.py`.

---

## Persistence model

The DB schema is rendered inline below.

```mermaid
%% Persistence model — db/resume.sqlite ER diagram.
%% 
%% Shows the active DB tables and their foreign-key relationships.
%% Cascade behavior (ON DELETE CASCADE vs SET NULL) noted per edge
%% where it differs from the SQLAlchemy default. Source of truth:
%% db/models.py — verify with `grep -nE "^class |ForeignKey" db/models.py`.
%% 
%% Pattern legend:
%%   ||--o{   one (required) to many
%%   }o--||   many to one (required)
%%   ||--o|   one to (optional) one
%%   }o--o{   many to many (junction table; rendered as two edges)
%% 
%% Renders on GitHub Markdown via `mermaid` fenced block.
%% Field lists are abbreviated to the joinable / curatable columns;
%% audit timestamps (created_at, updated_at) omitted for readability.

erDiagram
    accTitle: Sartor database entity-relationship diagram
    accDescr: Entity-relationship diagram of the SQLite schema rooted at candidate, showing experience, experience_title, bullet, summary_item, tag and its three junction tables, skill, persona_template, application, application_run, application_bullet, and clarification, with foreign-key cardinality and cascade-versus-set-null behavior labeled on each relationship.
    candidate {
        int id PK
        string username UK
        string name
        string email
        string phone
        string linkedin_url
        string website_url
        text profile_text "legacy; SummaryItem variants are canonical post-v1.0"
    }

    experience {
        int id PK
        int candidate_id FK
        string company
        string location
        string start_date "YYYY-MM"
        string end_date "YYYY-MM or NULL=current"
        text summary
        int is_active "soft-retire"
    }

    experience_title {
        int id PK
        int experience_id FK
        string title
        int is_official "partial unique idx: one per experience"
        int truthful_enough_to_use
        int is_pending_review
        string source "official | user_added | llm_proposed:&lt;run_id&gt;"
    }

    bullet {
        int id PK
        int experience_id FK
        text text
        int display_order
        int is_active "soft-retire"
        int is_pending_review
        string source
        string pattern_kind "xyz | car | star"
        int has_outcome
    }

    summary_item {
        int id PK
        int candidate_id FK
        text text
        string label
        int display_order
        int is_active
        int has_outcome
    }

    tag {
        int id PK
        string kind "role | domain | skill | tech"
        string value
        string display_value
    }

    bullet_tag {
        int bullet_id PK_FK
        int tag_id PK_FK
        float confidence
    }

    experience_title_tag {
        int experience_title_id PK_FK
        int tag_id PK_FK
        float confidence
    }

    summary_item_tag {
        int summary_item_id PK_FK
        int tag_id PK_FK
        float confidence
    }

    skill {
        int id PK
        int candidate_id FK
        string name
        string category
        string proficiency
    }

    persona_template {
        int id PK
        int candidate_id FK "NULL=bundled"
        string name
        string path
        string source "bundled | owned"
        int is_default
        int primary_role_tag_id FK
        text description
    }

    application {
        int id PK
        int candidate_id FK
        string title
        text jd_text
        string jd_fingerprint
        string status "draft | submitted | rejected | interview | offer | accepted"
    }

    application_run {
        int id PK
        int application_id FK
        int iteration
        int parent_run_id FK "self-FK; iteration audit trail"
        string run_id UK "12-hex correlation primitive"
        string prompt_version
        int persona_template_id FK
        text corpus_snapshot_json
        text analysis_json
        text clarifications_json
        text generated_resume_md
        text generated_cover_letter_md
        text ats_roundtrip_json
    }

    application_bullet {
        int id PK
        int application_run_id FK
        int bullet_id FK "no cascade; retire instead"
        int position
    }

    clarification {
        int id PK
        int candidate_id FK
        int application_id FK
        string question
        text answer
        string kind "experience_probe | scope_probe | iteration_probe"
        int promoted_to_bullet_id FK
    }

    candidate ||--o{ experience          : "1 → N (cascade)"
    candidate ||--o{ summary_item        : "1 → N (cascade)"
    candidate ||--o{ skill               : "1 → N (cascade)"
    candidate ||--o{ persona_template    : "1 → N (owned only)"
    candidate ||--o{ application         : "1 → N (cascade)"
    candidate ||--o{ clarification       : "1 → N (cascade)"

    experience ||--o{ experience_title   : "1 → N (cascade)"
    experience ||--o{ bullet             : "1 → N (cascade)"

    bullet ||--o{ bullet_tag             : "1 → N (cascade)"
    experience_title ||--o{ experience_title_tag : "1 → N (cascade)"
    summary_item ||--o{ summary_item_tag : "1 → N (cascade)"

    tag ||--o{ bullet_tag                : "1 → N"
    tag ||--o{ experience_title_tag      : "1 → N"
    tag ||--o{ summary_item_tag          : "1 → N"
    tag ||--o{ persona_template          : "1 → N (primary_role_tag_id)"

    application ||--o{ application_run   : "1 → N (cascade); parent_run_id chains iterations"
    application_run ||--o| application_run : "parent_run_id (self, SET NULL)"
    application_run ||--o{ application_bullet : "1 → N (cascade)"
    application_run }o--o| persona_template   : "N → 1 (SET NULL)"

    bullet ||--o{ application_bullet     : "1 → N (NO CASCADE; soft-retire only)"

    application ||--o{ clarification     : "1 → N (cascade)"
    bullet ||--o| clarification          : "promoted_to_bullet_id"
```

*(This fenced diagram is the single source as of v1.0.9 — the standalone `docs/diagrams/persistence.mmd` copy was retired to remove the two-copy sync-drift risk.)*
Highlights:

- **Candidate** is the root of nearly every other table. One row
  per user; identity columns + the legacy `profile_text` (kept
  for back-compat with pre-`SummaryItem` data).
- **Experience → ExperienceTitle / Bullet** is the corpus
  backbone. Bullets are the only fully-Corpus-Item type
  ([`docs/dev/PRODUCT_SHAPE.md §3`](PRODUCT_SHAPE.md) for the
  asymmetry matrix); SummaryItem extends the same pattern.
- **Tag** is shared across bullets, titles, summary items, and
  persona templates via junction tables — one taxonomy, multiple
  consumers.
- **Application → ApplicationRun** captures every iteration of
  every apply-run. `ApplicationRun.parent_run_id` forms the
  iteration audit trail (self-referential, ON DELETE SET NULL).
- **ApplicationBullet** is the audit row: which bullets ended up
  in which run's output, at what position. Bullets are NEVER
  cascade-deleted (soft-retire only) to preserve audit integrity.

---

## LLM routing + cost

Full picture — rendered inline below.

```mermaid
%% LLM routing — every product call kind, with model assignment and
%% cache-prefix usage. Every kind but avatar_answer goes through
%% analyzer.py `_parse_or_retry()` / `_parse_or_retry_streaming()`;
%% extract_experiences is called from onboarding/extract_experiences.py
%% and reaches the same send path. The eval judge (evals/runner.py) is not
%% a product call and is not drawn.
%% 
%% Source: the call sites above + the SONNET_MODEL / HAIKU_MODEL constants
%% (stream routes, the frozen-path cover letter and the skills route path
%% re-checked 2026-10-19 — see docs/wiki/pages/llm-call-catalog.md for the
%% full, continuously-maintained table this diagram summarizes).
%% This diagram carries no cost or latency numbers — see
%% docs/dev/perf/PERFORMANCE_HISTORY.md's Era 4 section for the real-corpus
%% baseline.
%% 
%% Two model tiers:
%%   - Sonnet 5: heavy reasoning, JSON-structured output, costlier
%%   - Haiku 4.5: structured selection / classification, cheap, fast
%% 
%% generate's route is CONDITIONAL: it only fires when Compose was not
%% frozen (approved_composition absent) — the common path assembles the
%% résumé body deterministically with zero LLM calls. The frozen path still
%% makes one LLM call when the request opts in to a cover letter
%% (blueprints/generation.py `_assemble_from_frozen_composition`). See the
%% "System overview" sequence diagram above for the frozen/legacy branch.
%% 
%% A call uses the "cached_user_prefix" trick when it can re-use a long
%% static user-message block across attempts within the same run (the
%% retry path shares the cache). analyze_synthesis runs under the shared
%% SYSTEM_PROMPT and WRITES the [SYSTEM_PROMPT][corpus+resume] prefix that
%% generate READS; the Haiku analyze_extraction pass has its own
%% EXTRACTION_SYSTEM_PROMPT (separate cache pool). The clarify variants send
%% no cached user prefix at all (their own system prompt, a small user
%% prompt).
%% 
graph LR
    accTitle: Sartor LLM call routing and cost tiers
    accDescr: Graph of every product LLM call kind grouped into a heavy-reasoning Sonnet 5 subgraph (analyze_synthesis, iterate_clarify, generate, generate_cover_letter, draft_summary, draft_gap_fill, draft_experience_summary, draft_surgical_refinement) and a structured-selection Haiku 4.5 subgraph (analyze_extraction, clarify, recommend bullets, recommend_summary, recommend_skill, suggest_skill, suggest_skill_from_corpus, recommend_experience_summary, critique_proposal, promote_clarification_to_bullet, extract_experiences, avatar_answer, check_refinement_scope), connected from the Flask route that triggers each, with the generate routes (including the streaming ones) shown as conditional on whether Compose was frozen, the frozen path still reaching the cover letter call when a cover letter is requested, and a legend distinguishing calls that reuse a cached prompt prefix from calls that do not.
    subgraph SO[Sonnet 5 — heavy reasoning]
        direction TB
        A1[analyze_synthesis<br/>cache writer<br/>strategy + keywords only]
        A3[iterate_clarify]
        A4[generate<br/>CONDITIONAL — only when<br/>Compose was not frozen]
        A5[generate_cover_letter]
        A6[draft_summary<br/>Compose-time drafting]
        A7[draft_gap_fill<br/>Compose-time drafting]
        A8[draft_surgical_refinement<br/>post-generate reword, no new facts]
        A9[draft_experience_summary<br/>Compose-time drafting<br/>BATCHED — one call, all roles]
    end

    subgraph HK[Haiku 4.5 — structured selection]
        direction TB
        A0[analyze_extraction]
        A2[clarify]
        H1[recommend<br/>bullet shortlist — advisory only]
        H2[recommend_summary]
        H3[critique_proposal]
        H4[promote_clarification_to_bullet]
        H5[extract_experiences<br/>onboarding/corpus_import]
        H6[recommend_skill]
        H7[suggest_skill]
        H8[suggest_skill_from_corpus]
        H9[recommend_experience_summary]
        H10[avatar_answer<br/>doc-grounded assistant]
        H11[check_refinement_scope<br/>fail-open, max_tokens=128]
    end

    %% Routes that fire each call
    R_AN[/POST /api/analyze/] --> A0
    R_AN --> A1
    R_ANS[/POST /api/analyze/stream/] --> A0
    R_ANS --> A1
    R_CL[/POST /api/clarify/] --> A2
    R_IT[/POST /api/iterate-clarify/] --> A3
    R_GE[/POST /api/generate/] -.->|frozen: no LLM for the résumé body| DET[deterministic assemble<br/>from approved_composition]
    R_GE -->|legacy: not frozen| A4
    R_GES[/POST /api/generate/stream/] -.->|frozen: no LLM for the résumé body| DET
    R_GES -->|legacy: not frozen| A4
    DET -.->|only if a cover letter is requested| A5
    R_CO[/POST /api/generate-cover-letter/] --> A5

    R_RC[/POST /api/applications/&lt;id&gt;/recommend/] --> H1
    R_RS[/POST /api/applications/&lt;id&gt;/recommend-summary/] --> H2
    R_DS[/POST /api/applications/&lt;id&gt;/draft-summary/] --> A6
    R_DG[/POST /api/applications/&lt;id&gt;/draft-gap-fill/] --> A7
    R_DR[/POST /api/applications/&lt;id&gt;/draft-refinement/] --> A8
    R_DES[/POST /api/applications/&lt;id&gt;/draft-experience-summaries/] --> A9
    R_RSK[/POST /api/applications/&lt;id&gt;/recommend-skills/] --> H6
    R_SSK[/POST /api/applications/&lt;id&gt;/suggest-skills/] --> H7
    R_SSC[/POST /api/users/&lt;u&gt;/skills/suggest-from-corpus/] --> H8
    R_RES[/POST /api/applications/&lt;id&gt;/recommend-experience-summaries/] --> H9
    R_PC[/POST /api/proposals/&lt;id&gt;/critique/] --> H3
    R_PR[/POST /api/clarifications/&lt;id&gt;/promote-to-bullet/] --> H4
    R_IM[/POST /api/users/&lt;u&gt;/corpus/ingest-resume/] --> H5
    R_AV[/POST /api/assistant/ask/] --> H10
    R_VR[/POST /api/validate-refinement/] --> H11

    %% Cache-prefix usage. analyze_synthesis (A1) runs under the shared
    %% SYSTEM_PROMPT, so its cached prefix [SYSTEM_PROMPT][corpus+resume]
    %% is byte-identical to generate's — synthesis WRITES the prefix and
    %% generate READS it (only on the legacy/not-frozen branch). The Haiku
    %% analyze_extraction pass (A0) uses its own EXTRACTION_SYSTEM_PROMPT
    %% (separate cache pool). clarify variants send no cached user prefix.
    classDef cached fill:#0f172a,stroke:#10b981,color:#d1fae5
    classDef nocache fill:#0f172a,stroke:#ef4444,color:#fecaca
    classDef det fill:#1e3a8a,stroke:#60a5fa,color:#dbeafe

    class A1,A4 cached
    class A0,A2,A3,A5,A6,A7,A8,H1,H2,H3,H4,H5,H6,H7,H8,H9,H10,H11 nocache
    class DET det

    %% Legend (rendered as a subgraph that visually clarifies the colors)
    subgraph Legend["legend"]
        L1[green border = uses cached_user_prefix]:::cached
        L2[red border = no cached_user_prefix, the system block may still cache]:::nocache
        L3[blue = deterministic, no LLM]:::det
    end

    %% Retry attribution — every call kind sent through _parse_or_retry has a
    %% sibling "<kind>_retry" call_kind for dashboard breakdowns. Implementation:
    %% analyzer.py `_parse_or_retry()` / `_parse_or_retry_streaming()`.
    %% avatar_answer (H10) is sent once with no parse step, so it has none.
```

*(This fenced diagram is the single source as of v1.0.9 — the standalone `docs/diagrams/llm-routing.mmd` copy was retired to remove the two-copy sync-drift risk.)*
This diagram carries no per-call latency numbers as of 2026-07-28 (the prior
ones were pre-Sonnet-5 synthetic figures, removed rather than left stale).
[`docs/dev/perf/PERF_ANALYZE.md`](perf/PERF_ANALYZE.md) is the original
analyze-latency audit that motivated the R1 split (historical); for current
real-corpus latency/cost, see
[`docs/dev/perf/PERFORMANCE_HISTORY.md`](perf/PERFORMANCE_HISTORY.md)'s
Era 4 section.

**Sonnet 5** (`claude-sonnet-5`) handles heavy reasoning:
`analyze_synthesis`, `iterate_clarify`, `generate` (legacy/not-frozen
path only), `generate_cover_letter`, and the four Compose-time
drafting calls — `draft_summary`, `draft_gap_fill`,
`draft_experience_summary` (batched: ONE call covering every included
role, never one per role), `draft_surgical_refinement`.
These calls produce large JSON
responses. `analyze` is a **two-pass** call — a Haiku
extraction pass feeds the Sonnet synthesis pass.

**Haiku 4.5** (`claude-haiku-4-5-20251001`) handles structured
selection / classification: `analyze_extraction` (JD signals),
`clarify`, `recommend` (bullets), `recommend_summary`,
`recommend_skill`, `suggest_skill`, `suggest_skill_from_corpus`,
`recommend_experience_summary`, `critique_proposal`,
`promote_clarification_to_bullet`, `extract_experiences`,
`avatar_answer` (the doc-grounded assistant), and
`check_refinement_scope` (fail-open refinement-note classifier,
`max_tokens=128`). Full table with route + call site:
[`docs/wiki/pages/llm-call-catalog.md`](../wiki/pages/llm-call-catalog.md).

**Cache prefix.** `analyze_synthesis` and `generate` share a heavy
cached user prefix (corpus + résumé blocks): synthesis runs under
the shared `SYSTEM_PROMPT` and WRITES the prefix that `generate`
READS. The Haiku `analyze_extraction` pass uses its own
`EXTRACTION_SYSTEM_PROMPT` (separate cache pool). The clarify
variants (`clarify`, `clarify_iteration`) send no cached user
prefix, so they neither write nor read the heavy one. Every other
call caches at most its system block, and a prefix shorter than the
model's minimum cacheable length is not cached at all: in the call
log, Haiku 4.5 rows with a short prefix show no cache writes. Which
kinds cache, and how often a cache read follows a write, is measured
in work item 137 (`docs/dev/work/items/`), not restated here.

**Thinking and output limits.** `THINKING_POLICY` in
[`analyzer.py`](../../analyzer.py) maps each pinned model to the
`thinking` field sent, and no call site overrides it. Every call
uses `MAX_TOKENS` except `check_refinement_scope` (128, above). A
call-log row carries the settings sent in `request_settings`; rows
written before that field existed (item 175) carry none, so for
them the setting is read from the policy table, not from the row.

**Retry attribution.** Every call_kind sent through
`_parse_or_retry()` (or its streaming variant) has a sibling
`<kind>_retry` for dashboard breakdowns. Implementation in
[`analyzer.py`](../../analyzer.py). `avatar_answer` is the exception:
it is sent once, with no parse step, so it has no retry kind.

**Typed contracts (pydantic-in-the-loop).** Every call's expected shape is a
`pydantic.BaseModel` subclass — `_LLMResponse` (`analyzer.py:273`) and its
per-call subclasses (`AnalyzeResponse`, `ClarifyResponse`, `GenerateResponse`,
etc.). `response_model.model_validate()` runs on the parsed JSON before a
response is trusted, and validation is not limited to shape: a `Literal`-typed
field (`HiddenQualityItem.category`, `analyzer.py:433`) rejects an out-of-enum
value, and a `@model_validator(mode="after")` can enforce a semantic rule —
`ClarifyResponse.enforce_composition_rules` (`analyzer.py:506`) fails
validation unless `clarify()`'s question-composition rules hold (a
`context_probe` question when `hidden_qualities` is non-empty; ≥60% of
questions typed `experience_probe`/`context_probe`). The resulting
`ValidationError` is what *drives* the retry, not just what it is logged as:
`_parse_or_retry()` (`analyzer.py:2093`, streaming variant
`_parse_or_retry_streaming()`) catches it, appends the error text to the
prompt inside a `<retry_reason>` block, and re-calls the model
(`analyzer.py:2164`-2188) — the "structured retry" [`README.md`](../../README.md)
refers to under "For developers."

---

## context_set lifecycle

The `context_set` JSON file is the contract between every stage.
Full data-flow diagram, rendered inline below.

```mermaid
%% Data flow — context_set lifecycle.
%% 
%% Shows how the JSON `context_set` artifact is built, mutated, and
%% chained across the wizard steps and iterations. The context file is
%% the single source of truth between LLM calls — every route that
%% touches it does so through `hardening.py:build_context_set` or
%% `save_iteration_context`, and validates containment under OUTPUT_DIR
%% via `_within()`.
%% 
%% A NEW timestamped child file is written on every /api/generate so
%% the parent_context_path chain is the iteration audit trail.
%% 
%% Compose-time drafting (draft-summary, draft-gap-fill) writes into the
%% SAME iter-0 context as recommend/recommend-summary — no new context
%% file per Compose action. Freezing ("Save and continue") writes
%% approved_composition into that same file; it is the gate /api/generate
%% checks to decide the frozen (zero-LLM) vs legacy (Sonnet generate())
%% branch.
%% 
%% Source: hardening.py (ContextSet TypedDict, save_iteration_context),
%% blueprints/ route handlers, corpus_to_json_resume.py (freeze_approved_composition,
%% build_json_resume_from_corpus), blueprints/generation.py (_frozen_composition,
%% _assemble_from_frozen_composition).

flowchart TD
    accTitle: Sartor context_set lifecycle data flow
    accDescr: Flowchart of the context_set JSON artifact's lifecycle from analyze through clarify, Compose (recommend, Compose-time Sonnet drafting, curation, freeze), generate (frozen deterministic assemble vs legacy LLM fallback, decided by whether approved_composition is present), iterate, and cover-letter generation, showing on-disk context and output files as rectangles, Flask routes as rounded nodes, LLM-touching steps highlighted, and deterministic Python merge/save steps, including the parent_context_path chain linking each generated iteration to its parent.
    %% On-disk artifacts (rectangles)
    %% Routes (rounded)
    %% LLM-touching nodes (yellow)
    %% Deterministic Python (blue)

    classDef onDisk fill:#1f2937,stroke:#9ca3af,color:#f3f4f6
    classDef route fill:#374151,stroke:#60a5fa,color:#e5e7eb
    classDef llm fill:#78350f,stroke:#fbbf24,color:#fef3c7
    classDef det fill:#1e3a8a,stroke:#60a5fa,color:#dbeafe

    Start([User picks JD]) --> R1
    R1[/POST /api/analyze/]:::route --> BCS[build_context_set<br/>candidate + experience + bullet snapshot]:::det
    BCS --> LLM1{{analyze<br/>Haiku extract → Sonnet synth}}:::llm
    LLM1 --> SCS[save_context_set<br/>writes iter 0]:::det
    SCS --> CTX0[(output/&lt;u&gt;/context_TS.json<br/>iter=0)]:::onDisk

    CTX0 --> R2{Clarify?}:::route
    R2 -->|skip| R3
    R2 -->|/api/clarify| LLM2{{clarify<br/>Haiku 4.5}}:::llm
    LLM2 --> M1[merge clarification_questions]:::det
    M1 --> CTX0
    CTX0 --> R2A[/POST /api/answer-clarifications/]:::route
    R2A --> M2[merge clarifications]:::det
    M2 --> CTX0

    CTX0 --> R3[/POST /api/applications/&lt;id&gt;/recommend/]:::route
    R3 --> LLM3{{recommend_bullets<br/>Haiku 4.5<br/>advisory shortlist only}}:::llm
    LLM3 --> M3[merge llm_recommendations]:::det
    M3 --> CTX0
    CTX0 --> R3B[/POST /api/applications/&lt;id&gt;/draft-summary/]:::route
    R3B --> LLM3B{{draft_positioning_summary<br/>Sonnet 5}}:::llm
    LLM3B --> M3B[merge composition_overrides.summary_text]:::det
    M3B --> CTX0
    CTX0 --> R3C[/POST /api/applications/&lt;id&gt;/draft-gap-fill/]:::route
    R3C --> LLM3C{{draft_gap_fill_bullets<br/>Sonnet 5}}:::llm
    LLM3C --> M3C[merge llm_gap_fill_proposals<br/>transient — accept/retire]:::det
    M3C --> CTX0

    CTX0 --> R4[/POST /api/applications/&lt;id&gt;/composition<br/>user pins / excludes / adds / accept-gap-fill/]:::route
    R4 --> M4[merge composition_overrides<br/>deterministic resolver owns final bullet set]:::det
    M4 --> CTX0
    CTX0 --> R4F[/POST .../composition freeze=true<br/>Save and continue/]:::route
    R4F --> FRZ[freeze_approved_composition<br/>deterministic — Charter C-6]:::det
    FRZ --> CTXF[(context.approved_composition<br/>+ work_provenance)]:::onDisk

    CTXF --> R5[/POST /api/generate/]:::route
    CTX0 --> R5
    R5 --> DEC{approved_composition<br/>present?}:::route
    DEC -->|yes: frozen, common path| ASM[_assemble_from_frozen_composition<br/>ZERO LLM for résumé body]:::det
    ASM --> SIC[save_iteration_context<br/>writes NEW child file]:::det
    ASM --> RUNDB[persist_corpus_generation<br/>resume md + bullets/titles → run row]:::det
    DEC -->|no: legacy — direct POST only,<br/>the wizard locks Step 5 until frozen| ACS[_apply_chosen_summary<br/>resolve pin > rec > default]:::det
    ACS --> LLM4{{generate<br/>Sonnet 5}}:::llm
    LLM4 --> SIC
    LLM4 --> RUNDB
    SIC --> CTX1[(output/&lt;u&gt;/context_TS_iter1.json<br/>parent_context_path → iter 0)]:::onDisk
    SIC --> ARTOUT[(output/&lt;u&gt;/resume_TS.docx /<br/>.pdf / .md / .jsonresume.json)]:::onDisk

    CTX1 --> R5R[/POST /api/applications/&lt;id&gt;/draft-refinement/<br/>surgical refinement, corpus mode/]:::route
    R5R --> LLM3D{{draft_surgical_refinement<br/>Sonnet 5<br/>no new facts}}:::llm
    LLM3D --> R5RA[/POST .../accept-refinement/]:::route
    R5RA --> M3D[merge accepted bullet]:::det
    M3D --> CTX0
    %% Note: this loops back to Compose (CTX0) — it does NOT re-invoke /api/generate.

    CTX1 --> R6{Iterate?}:::route
    R6 -->|/api/save-edits| M5[merge edited_resume_text / edited_cover_letter_text<br/>NO iteration advance]:::det
    M5 --> CTX1
    R6 -->|/api/iterate-clarify| CIS[compute_iteration_signals<br/>verb diversity + grounding + edits]:::det
    CIS --> LLM5{{clarify_iteration<br/>Sonnet 5}}:::llm
    LLM5 --> M6[append iter_qN questions]:::det
    M6 --> CTX1
    R6 -->|/api/generate again — same frozen/legacy branch as above| ACS2[_apply_chosen_summary or<br/>_assemble_from_frozen_composition]:::det
    ACS2 --> LLM6{{generate iter ≥ 1<br/>Sonnet 5<br/>historical_resumes block<br/>legacy branch only}}:::llm
    LLM6 --> SIC2[save_iteration_context]:::det
    SIC2 --> CTX2[(output/&lt;u&gt;/context_TS_iter2.json<br/>parent_context_path → iter 1)]:::onDisk

    CTX2 --> R7{Cover letter?}:::route
    R7 -->|/api/generate-cover-letter| LLM7{{generate_cover_letter<br/>Sonnet 5}}:::llm
    LLM7 --> AROUTCL[(output/&lt;u&gt;/cover_TS.docx /<br/>.pdf / .md)]:::onDisk
    LLM7 --> CLDB[persist_cover_letter_md<br/>cover-letter md → same run row]:::det

    R7 -->|done| Done([Download])
```

*(This fenced diagram is the single source as of v1.0.9 — the standalone `docs/diagrams/data-flow.mmd` copy was retired to remove the two-copy sync-drift risk.)*

Key invariants:

- **One file per iteration.** `/api/generate` writes a NEW child
  file via `save_iteration_context()`; the `parent_context_path`
  chain is the audit trail. The parent is never mutated.
- **Containment guard.** Every route that reads/writes a context
  file checks `_within(path, OUTPUT_DIR)`. Path traversal is
  CVE-class — see [`SECURITY.md`](../../SECURITY.md).
- **Resumability.** Clarify questions and answers ride along on
  the same file; users can quit and resume mid-application.
- **Run ID propagation.** The same 12-hex `run_id` (minted in
  `/api/analyze`) propagates through every LLM call so
  `logs/llm_calls.jsonl` correlates the entire session.
- **Freeze is the fork point.** `approved_composition` (written by
  `freeze_approved_composition`, deterministic) is what `/api/generate`
  checks to decide its branch. Present → zero LLM calls for the résumé
  body. Absent → the legacy Sonnet `generate()` call fires instead. The
  wizard can't get there: Step 5 stays locked until the server reports a
  frozen composition (`static/app.js:7094`). Only a direct
  `POST /api/generate` reaches the legacy branch (item 67, accepted as a limit
  on 2026-12-18).

---

## Output formats

| Format | Pipeline | Template type | When to use |
|---|---|---|---|
| **`.md`** | `_normalize_markdown()` → `md_to_json_resume()` → identity override + ATS scrub → `json_resume_to_markdown()` → write (same JSON Resume intermediate as `.docx`/`.pdf`, fix/output-identity-and-dates) | None | Quick paste; ATS submissions that accept markdown |
| **`.docx`** | `_normalize_markdown()` → `_write_docx()` with persona `.docx` as style template | `personas/bundled/<name>.docx` | Word-based ATS portals; recruiter inbox |
| **`.pdf`** | `_normalize_markdown()` → `md_to_json_resume()` → Jinja2 `.html` → Playwright Chromium → PDF | `personas/bundled/<name>.html` + `.css` | Direct apply forms; user portfolios |

Every résumé output also writes a sidecar
`resume_TS.jsonresume.json` (canonical JSON Resume v1.0
intermediate) for downstream tooling and re-render. Best-effort
write; failures don't block the primary output.

**Cover letters share the same three formats** (`generate_cover_letter(content, ..., output_format)`):
`.md` is normalized markdown; `.pdf` renders through the shared
`personas/cover_letter.html` business-letter shell via Playwright
(`pdf_render.render_cover_letter_pdf`), byte-faithful to the Step-6
preview; `.docx` uses `_write_cover_letter_docx()` (persona font, dense
single-spaced body, no name banner, inline addressee — the business-letter
styling decisions). No JSON Resume sidecar — a cover letter is not a résumé.

---

## Security model

Single-tenant local-first; the server binds to `127.0.0.1:5000`
only. Full threat model in [`SECURITY.md`](../../SECURITY.md).

Two helpers every route that touches the filesystem must use:

- **`_safe_username(username) -> str | None`** — strips path
  traversal via `secure_filename`; verifies the user's
  `configs/<user>.config` actually exists. Returns `None` for
  invalid / unknown users.
- **`_within(path, parent) -> bool`** — resolves the input path
  and confirms it's a child of `parent`. Always called on
  paths sourced from request data.

The `route-security-lint` hook in `.claude-plugin/hooks/` blocks
`Edit`/`Write` on `app.py` that defines a new route handler
without these guards. Don't bypass it.

---

## Test discipline

`python -m scripts.gate` (its steps are listed once, in
[`scripts/gate.py`](../../scripts/gate.py); CI runs the same script) is the minimum bar and must pass before
any commit lands. The eval harness (`python evals/runner.py --suite
synthetic`) is label-gated CI — from about $0.55 to
$0.60 per full run under Sonnet 5
(down from ~$1.50 pre-Sonnet-5; see `evals/TUNING_LOG.md`).

When a prompt changes, bump `PROMPT_VERSION` in the same commit
so the eval dashboard can attribute score changes correctly.
The version string lives in [`analyzer.py`](../../analyzer.py).

---

## Where to go next

- **Adding a new LLM call?** Mirror the pattern in `analyzer.py`:
  add a `RECOMMEND_X_SYSTEM_PROMPT`, an `X` function, a
  `recommend_x` route, an eval rubric. See `recommend_summaries`
  as the latest example.
- **Adding a new corpus item type?** Mirror `SummaryItem`: model
  + migration + CRUD routes + recommend call + Compose UI
  surface. See [`PRODUCT_SHAPE.md §3`](PRODUCT_SHAPE.md) for
  the unifying pattern.
- **Adding a new output format?** Add a branch to
  `generator.generate_resume()` and a renderer module. The
  JSON Resume intermediate already exists; reuse it.
- **Debugging a slow call?** Start with
  [`docs/dev/perf/PERF_ANALYZE.md`](perf/PERF_ANALYZE.md); reproduce the
  audit query against your own `logs/llm_calls.jsonl`.
