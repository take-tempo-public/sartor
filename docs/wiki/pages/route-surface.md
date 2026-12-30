# The Flask route surface

> **Audience:** `dev`
> **Concept:** the HTTP surface, now spread across nine `blueprints/` modules
> (one a 7-submodule sub-package) — the mandatory security gate every
> filesystem route shares (now centralized in `web_infra/security.py`), and
> the four route families it carries (wizard, composition, the B.4/B.5
> corpus-completer routes, the applications tracker).
> **Sources:** [`blueprints/`](../../../blueprints/),
> [`web_infra/security.py`](../../../web_infra/security.py),
> [`app.py`](../../../app.py),
> [`docs/dev/architecture.md` §Module map](../../dev/architecture.md),
> [`scripts/enforcement/guards/route_security_lint.py`](../../../scripts/enforcement/guards/route_security_lint.py).
> **Grounding:** per [`SCHEMA.md`](../SCHEMA.md); conclusions tagged `[synthesis]`.

---

The route surface is no longer one file. Sprint 8.3a–h (the WS-1
monolith-to-blueprints split, see [[engineering-workstreams]]) moved every
`@app.route` off `app.py` onto seven domain blueprints under
[`blueprints/`](../../../blueprints/) — `analysis.py`, `generation.py`,
`corpus/` (a 7-submodule sub-package), `templates.py`, `applications.py`,
`users.py`, `diagnostics.py` — beside `assistant.py` and the read-only
`dashboard/` blueprint, which both predate the split. At HEAD, `app.py` carries **zero**
`@app.route` decorators [`app.py`](../../../app.py); the route count that used
to live in one file (93 at the walk's 2026-06-07 reading) is now **124**
`@<bp>.route` decorators spread across ten blueprint modules — the eight domain
blueprints (the seven above and `assistant.py`), plus new `lifecycle.py` (items 146/147, adding three
routes: `GET /healthz`, `POST /api/shutdown`, `POST /api/heartbeat`)
[`blueprints/lifecycle.py`](../../../blueprints/lifecycle.py), plus the separate
read-only `dashboard/` `[synthesis]`. The
seven blueprints that moved out of the monolith
(analysis/generation/corpus/templates/applications/users/diagnostics) register
with **no** `url_prefix`, so every URL they carry stays byte-identical to the
monolith; `assistant_bp` (`/api/assistant`) and `dashboard_bp` (`/_dashboard`)
predate the split and keep their own prefixes
([`app.py:register_blueprints`](../../../app.py)) — see [[code-module-map]] for
the full per-blueprint inventory.

## The security gate (mandatory, enforced) — now centralized in `web_infra`

Every route that reaches the filesystem runs the same trio. The canonical statement
of *why* lives in [`AGENTS.md` §Key patterns / Security](../../../AGENTS.md) and
[`docs/dev/architecture.md` §Security model](../../dev/architecture.md) — cited here, not
restated (design fork D5). The guards themselves moved out of `app.py` (Sprint
8.3a) into the leaf package `web_infra/` so `app.py` and every blueprint share
one definition instead of each carrying (or re-inlining) a copy — `web_infra/`
is asserted never to import `app.py`, any blueprint, or `config.py`
([`web_infra/__init__.py`](../../../web_infra/__init__.py) docstring):

- [`web_infra/security.py:_safe_username`](../../../web_infra/security.py) —
  `secure_filename`-strips traversal, then confirms `<configs_dir>/<user>.config`
  exists; returns `None` for invalid/unknown users. Takes `configs_dir` as an
  explicit keyword-only arg (not a module global) — the seam that lets a test
  call it with a `tmp_path`, no Flask app context; blueprints pass
  `current_app.config["CONFIGS_DIR"]` at the call site `[synthesis]`.
- [`web_infra/security.py:_within`](../../../web_infra/security.py) — resolves a
  request-sourced path and confirms it is a child of a parent dir
  (`.resolve().relative_to(...)`), `False` on `ValueError`. Pure (path + parent
  args only), unchanged in shape from the pre-split version.
- `secure_filename` (werkzeug, imported at
  [`web_infra/security.py`](../../../web_infra/security.py)) — strips traversal
  from any filename before it joins a path.

This is uniform **because a hook guards it**, and the hook's scope widened with
the split (PX-21): [`route_security_lint.py`](../../../scripts/enforcement/guards/route_security_lint.py)
(run via the `edit-write-dispatcher` hook; see [`scripts/enforcement/adapters/hook.py`](../../../scripts/enforcement/adapters/hook.py) and [`claude_dispatcher.py`](../../../scripts/enforcement/adapters/claude_dispatcher.py) since PX-37 / item 152) now runs on an `Edit`/`Write` to
**`app.py` OR any `blueprints/**.py`** module
that adds or modifies a route touching the filesystem (detected by
`open(`/`send_file(`/`Path(`/`OUTPUT_DIR`/etc.) unless **both** `_safe_username`
and `_within` appear in the same content; the read-only `dashboard/` surface is
deliberately excluded (localhost-gated, no `<username>`, fixed diagnostic dirs —
see [[diagnostics-console]]). A committed whole-tree gate,
[`tests/test_route_containment_gate.py`](../../../tests/test_route_containment_gate.py)
(PX-29), backstops the hook with an AST-based do-not-regress assertion across
the blueprint tree. So "consistency tracks enforcement" applies literally to
this surface ([[consistency-tracks-enforcement]]). The download route
[`blueprints/generation.py:download_file`](../../../blueprints/generation.py)
(`GET /api/download/<path:filepath>`) now **calls the canonical `_within` helper
directly** rather than inlining an equivalent check — the pre-split page noted an
older inline idiom here; that idiom is gone `[synthesis]`. The PX-02 opt-in
scrape route [`blueprints/users.py:fetch_profile`](../../../blueprints/users.py)
(`POST /api/users/<username>/profile/fetch`) runs the same gate — `_safe_username`,
then a defensive `_within(config_path, configs_dir)` on the user's `.config`
file — before reading the saved URLs and scraping them via the deterministic
[`scraper.fetch_profile_content`](../../../scraper.py) (no network library
imported here — egress lives in `scraper.py`, on the PX-08 allowlist), caching
the result into `Candidate.online_profile_text` (see [[corpus-data-model]])
`[synthesis]`.

DB-only routes (no request-sourced path) drop `_within` but still validate
ownership via `_safe_username` — e.g.
[`blueprints/applications.py:update_application_status`](../../../blueprints/applications.py)
loads the candidate and rejects with 403 if `_safe_username(candidate.username, …)`
is falsy. Routes acting on an `application_id` centralize this in
[`blueprints/applications.py:_load_application_owned`](../../../blueprints/applications.py),
which returns `(None, None)` unless the owning candidate passes `_safe_username`
`[synthesis]`.

## Wizard routes (the generate pipeline) — `blueprints/analysis.py` + `blueprints/generation.py`

The pipeline stages are driven by a POST per stage (see [[pipeline-stages]] for the
sequence). Each gates on `_safe_username` at entry:

- [`blueprints/analysis.py:run_analysis`](../../../blueprints/analysis.py)
  (`POST /api/analyze`) — P8 human gate #1; reads the DB corpus, 400s on invalid
  user, delegates to `_run_analysis_corpus_backed`.
- [`blueprints/analysis.py:run_analysis_stream`](../../../blueprints/analysis.py)
  (`POST /api/analyze/stream`), plus `run_clarify` (`/api/clarify`),
  `submit_clarifications` (`/api/answer-clarifications`), and
  `run_iterate_clarify` (`/api/iterate-clarify`) — all five analysis-family routes
  live in [`blueprints/analysis.py`](../../../blueprints/analysis.py) (Sprint
  8.3b, the first domain seam extracted from `app.py`).
- [`blueprints/generation.py`](../../../blueprints/generation.py) (Sprint 8.3c) —
  `POST /api/save-edits`, `POST /api/generate` +
  `POST /api/generate/stream`, `POST /api/validate-refinement`,
  `POST /api/generate-cover-letter`, `GET /api/download/<path:filepath>`
  (`download_file`), `POST /api/download-edited`. Both `/api/generate` entry
  points (the non-streaming `run_generation` and SSE `run_generation_stream`)
  return a 409 via [`_stale_composition_response`](../../../blueprints/generation.py)
  when Compose has changed since Save and continue froze the composition
  (fix/frozen-composition-staleness, items 106/66); the 409 carries
  `{error, composition_stale: true}` and both success responses gain
  `edited_resume_text`, `edited_cover_letter_text`, `edits_discarded`, and
  `persist_failed` (true when corpus DB write-back fails; item 160)
  ([`_typed_edits_disposition`](../../../blueprints/generation.py);
  `persist_failed` is set in the persist `except` of
  [`run_generation`](../../../blueprints/generation.py) and
  [`run_generation_stream`](../../../blueprints/generation.py)) `[synthesis]`. In both,
  `cover_letter_preview` is the letter the new child context holds: the generate's own when
  it produced one, otherwise the one already stored, and `edited_cover_letter_text` is the
  typed letter edit the child context carries: empty when a generate that produced a letter
  consumed it (a re-assemble of the same résumé, `carry_edits`, keeps it instead), or when
  there was none (item 162;
  [`resolve_cover_letter_after_generate`](../../../hardening.py)) `[synthesis]`.
  Both also share a hard block at 422 via
  [`_month_block_response`](../../../blueprints/generation.py) when an included
  experience role (work, not education) has year-only ISO dates; the block names
  the roles, hints to add months, and sets `needs_month_precision: true` +
  `month_needed_roles: [<role names>]` in the response so the UI surfaces them before any LLM
  spend `[synthesis]`. The month predicate
  ([`_month_imprecise_roles`](../../../blueprints/generation.py)) reads the
  frozen approved_composition's work entries when Compose froze one, else the
  career_corpus snapshot.
  Last of the pre-LLM refusals (after the stale-composition 409 and the month block),
  both entry points also return a 409 via
  [`_edits_would_be_discarded_response`](../../../blueprints/generation.py)
  (item 170) when a saved typed edit would be lost by this generate — the
  client must confirm with `confirm_discard_edits: true` to proceed `[synthesis]`.
  The response carries `{error, edits_would_be_discarded: true, discards: [...]}`,
  where `discards` is `["resume"]` if the typed résumé edit would be discarded
  (on a frozen deterministic re-assemble of a changed composition), `["cover_letter"]`
  if a requested cover letter would consume the typed letter edit and `carry_edits`
  does not keep it ([`_pending_discards`](../../../blueprints/generation.py); the carry and
  discard rules it mirrors are on [[iteration-audit-chain]]), or both. For
  `/api/generate/stream`, the pre-LLM validation returns before the stream opens;
  unlike `/api/generate` it does not strip a cover-letter block from the frozen
  markdown before the discard check (the stream's post-LLM path also leaves the
  block in place, so the two cannot disagree) `[synthesis]`. The separate
  `/api/generate-cover-letter` route ([`run_generate_cover_letter`](../../../blueprints/generation.py))
  checks for a typed letter edit and returns the same 409 with `discards: ["cover_letter"]`
  before calling the LLM `[synthesis]`.

These call into `analyzer.py`; the blueprints themselves stay request glue,
reading paths from `current_app.config` rather than a module global — the
deterministic/LLM boundary is owned elsewhere (see
[[deterministic-llm-boundary]]).

## Composition (the Compose step) — `blueprints/applications.py`

A GET/POST pair on the application's context file:

- [`blueprints/applications.py:get_application_composition`](../../../blueprints/applications.py)
  (`GET /api/applications/<id>/composition`) — fit-ranks bullets via
  `score_corpus_bullet` and eligible titles by their token overlap with the JD
  keywords and the latest analysis's essential skills (an inline count in the same
  function, not `score_corpus_bullet`), reading pin/exclude/added/summary/title
  overrides out of the context file named by the `context_path` query param, loaded once via
  [`blueprints/applications.py:_load_compose_context`](../../../blueprints/applications.py).
  Response includes `has_frozen_composition`, `composition_stale` and
  `composition_lock_reason`
  ([`blueprints/applications.py:_read_freeze_state`](../../../blueprints/applications.py))
  `[synthesis]` — see [[corpus-to-output-reach]].
- [`blueprints/applications.py:save_application_composition`](../../../blueprints/applications.py)
  (`POST /api/applications/<id>/composition`) — persists `{context_path, pinned[],
  excluded[], added[], bullet_order, pinned_summary_id, pinned_title_ids}` back into
  the context file in place. The handler **rebuilds `composition_overrides`
  wholesale**, so the debounced autosave sends the full state each time
  `[synthesis]` — this is the clobber surface tracked in the compose memory.
  Ownership rides `_load_application_owned`; `_within` gates `context_path`. The
  response's `frozen` field is **not** an echo of the request's `freeze` flag: it
  is [`hardening.py:frozen_composition_doc`](../../../hardening.py) applied in-lock
  to the dict about to be written, so a freeze that resolved to a document
  `/api/generate` would refuse to assemble answers `false` (Epic A item 20); the
  response also includes `stale`
  ([`hardening.py:composition_is_stale`](../../../hardening.py)) to signal whether
  Compose has changed since the freeze `[synthesis]` — see [[corpus-to-output-reach]].
  Its `composition_lock_reason` says why there is no frozen document
  ([`hardening.py:composition_lock_reason`](../../../hardening.py), item 68):
  `empty_corpus` when the analysis ran with no active role, `not_approved` when nothing
  usable has been approved yet, and null when there is one.
- [`blueprints/applications.py:touch_application_composition`](../../../blueprints/applications.py)
  (`POST /api/applications/<id>/composition/touch`) — marks that the application's
  Compose is about to edit a corpus row (fix/frozen-composition-staleness, item 106).
  Body: `{context_path}`. Returns `{application_id, stale}`. Writes nothing when
  the context holds no frozen composition; when it does, bumps `compose_corpus_edits`
  (one of [`hardening.py:COMPOSITION_INPUT_KEYS`](../../../hardening.py)) in the
  context so the frozen composition reads as stale until Save and continue
  re-approves `[synthesis]`.

## Experiences CRUD — `blueprints/corpus/experiences.py`

The role-curation surface — experiences, bullets, titles, and per-role summary
variants — lives in
[`blueprints/corpus/experiences.py`](../../../blueprints/corpus/experiences.py).
Soft-retired rows (`is_active=0`) stay in the DB to preserve audit chains;
hard-delete is refused `[synthesis]`. **B2 ATS conformance:** both
[`create_experience`](../../../blueprints/corpus/experiences.py) and
[`update_experience`](../../../blueprints/corpus/experiences.py)
validate that `start_date` and `end_date` are `YYYY-MM` (month required), returning
400 if a bare year is submitted — this enforces the month-precision bar that the
generate-time month block `[synthesis]` checks for.

Three routes implement soft-retire semantics:

- [`list_experiences`](../../../blueprints/corpus/experiences.py)
  (`GET /api/users/<username>/experiences`) hides soft-retired roles by default;
  pass `?include_retired=1` to show them. Each role's payload includes
  `needs_month` ([`_experience_summary_dict`](../../../blueprints/corpus/_shared.py)),
  computed server-side via the same [`needs_month_precision`](../../../json_resume.py)
  predicate the generate-time block uses, so the corpus "MONTH NEEDED" badge and
  the block agree by construction `[synthesis]`.
- [`update_experience`](../../../blueprints/corpus/experiences.py)
  (`PUT /api/experiences/<id>`) accepts `is_active`, which is where RESTORE
  lands. The loader `_load_experience_for_candidate` deliberately does NOT filter
  on `is_active` — a filter there would 404 every mutation on a retired role,
  this restore route first among them `[synthesis]`.
- [`delete_experience`](../../../blueprints/corpus/experiences.py)
  (`DELETE /api/experiences/<id>`) sets `is_active=0` on the role AND cascades to
  its bullets; the role-level flag is the load-bearing half, and the response
  carries `is_active` `[synthesis]`.

The response serializers
[`_experience_summary_dict`](../../../blueprints/corpus/_shared.py) and
[`_experience_detail_dict`](../../../blueprints/corpus/_shared.py) emit the
role's own `is_active`. That flag is always emitted regardless of
`?include_retired`, which governs child rows only `[synthesis]`.

## Corpus-completer routes (Sprint 6.6 B.4 / B.5) — `blueprints/applications.py`

Fired from the Compose step; each takes `{context_path}`, validates it with
`_within(cp, current_app.config["OUTPUT_DIR"])`, checks `ctx["application_id"]`
matches, runs one Haiku call, and writes the result back into the context file —
all three now live alongside the composition routes in
[`blueprints/applications.py`](../../../blueprints/applications.py) (Sprint 8.3f):

- [`blueprints/applications.py:recommend_application_experience_summaries`](../../../blueprints/applications.py)
  (`POST /api/applications/<id>/recommend-experience-summaries`, B.4) — picks the
  best per-role intro variant, batched; persists
  `llm_experience_summary_recommendations`. It stages only the intros Compose offers for this
  application: active, and either reviewed or kept for this application (item 259).
  Short-circuits with no LLM call when no role has 2+ of those. Suggests only — nothing
  auto-applies.
- [`blueprints/applications.py:recommend_application_skills`](../../../blueprints/applications.py)
  (`POST /api/applications/<id>/recommend-skills`, B.5) — orders/curates the
  candidate's **active, approved** skills (`is_active=1, is_pending_review=0`);
  persists `llm_skill_recommendations`. Pending/inactive skills can never be
  recommended.
- [`blueprints/applications.py:suggest_application_skills`](../../../blueprints/applications.py)
  (`POST /api/applications/<id>/suggest-skills`, B.5) — proposes NEW skills
  grounded in JD ∩ corpus, inserting each as a **pending** Skill
  (`source="llm_proposed"`, `is_pending_review=1`). Pending skills never reach the
  recommend set, the preview, or the generate prompt until a human approves — the
  approve/deny gate is the grounding backstop `[synthesis]` (see [[corpus-to-output-reach]]).

A corpus-wide variant, [`blueprints/corpus/skills.py:suggest_skills_from_corpus_route`](../../../blueprints/corpus/skills.py)
(`POST /api/users/<u>/skills/suggest-from-corpus`, owner feature ask F-02), runs
the same machinery independent of a JD so candidates can populate skills before
starting applications — evidence-only gate (no JD ∩ corpus AND), persisting as pending
Skills identical to the per-application route `[synthesis]`.

Corpus CRUD (the curation surface these read) moved to its own sub-package,
[`blueprints/corpus/`](../../../blueprints/corpus/) — a single
`corpus_bp = Blueprint("corpus", __name__)`
([`blueprints/corpus/_bp.py`](../../../blueprints/corpus/_bp.py)) that seven route
submodules attach to: `experiences.py` (experiences + bullets + titles +
experience-summaries), `summaries.py`, `skills.py` — e.g.
[`blueprints/corpus/skills.py:create_skill`](../../../blueprints/corpus/skills.py)
(`POST /api/users/<u>/skills`) — `career_assets.py` (education + certifications),
`tags.py` (tag suggest + link/unlink — `_link_tag_route` / `_unlink_tag_route`,
e.g. [`blueprints/corpus/tags.py:link_bullet_tag`](../../../blueprints/corpus/tags.py)
and siblings for title/skill), `curation.py` (upload + list-résumés + duplicates +
ingest + accept), and `proposals.py` (critique / decide / promote-to-bullet — the
only corpus submodule on the `anthropic` egress allowlist). Cross-cutting
serializers (`_skill_to_dict`, `_tag_list`) live in
[`blueprints/corpus/_shared.py`](../../../blueprints/corpus/_shared.py) and are
re-exported for `blueprints/applications.py` to import `[synthesis]`.

## Applications tracker — `blueprints/applications.py`

The lifecycle layer over generated applications:

- [`blueprints/applications.py:list_applications`](../../../blueprints/applications.py)
  (`GET /api/users/<u>/applications`) — newest-first, optional `?status=` filter
  validated against `_VALID_APP_STATUSES` (unknown → 400); returns
  `{applications:[], needs_onboarding:true}` when the user has no candidate row.
- [`blueprints/applications.py:get_application`](../../../blueprints/applications.py)
  (`GET /api/applications/<id>`) — full detail: metadata + runs + pending-proposal
  counts.
- [`blueprints/applications.py:update_application_status`](../../../blueprints/applications.py)
  / `update_application_notes` / `update_application_meta` (PUT) — status stamps
  `sent_at` / `outcome_at` on the right transitions; all three are DB-only and
  ownership-gated.

The status/run history these expose is the application audit trail (see
[[application-audit-chain]]).

## OpenAPI spec emission on five GET routes (spectree Layer B)

Five read-only `GET` routes across three blueprint files —
`users.list_users` + `users.get_config`
([`blueprints/users.py`](../../../blueprints/users.py)),
`corpus.experiences.list_experiences`
([`blueprints/corpus/experiences.py`](../../../blueprints/corpus/experiences.py)),
and `applications.list_applications` + `applications.get_application`
(above) — additionally carry an `@spec.validate(resp=..., skip_validation=True,
tags=[...])` decorator against the shared `web_infra/openapi.py:spec`
instance. `skip_validation=True` means this is documentation-only: the
routes' request handling, security gate, and response bodies are unchanged
`[synthesis]`. See [[openapi-api-reference]] for the full treatment (the
response models, the `mode="strict"` scoping, and the
`scripts/generate_openapi_spec.py` generator this decoration feeds).

## Other blueprints (not re-catalogued here)

Five more seams round out the ten-module surface; each has its own wiki
treatment or is a small enough seam not to need a dedicated route-by-route
section on this page — see [[code-module-map]] for the full per-blueprint
inventory:

- [`blueprints/templates.py`](../../../blueprints/templates.py) (Sprint 8.3e) —
  persona-template + live-preview routes; the canonical home of the
  `_resolve_persona_*` resolvers `generation.py` imports.
- [`blueprints/users.py`](../../../blueprints/users.py) (Sprint 8.3g) — the SPA
  shell (`GET /`) + user/config CRUD + `fetch_profile` (above), and routes
  for user creation and deletion. [`blueprints/users.py:create_user`](../../../blueprints/users.py)
  (`POST /api/users`) returns 400 if the name is in
  [`blueprints/users.py:_RESERVED_PROFILE_NAMES`](../../../blueprints/users.py)
  or 409 if already taken, both comparisons case-insensitive.
  A name with no config is also refused with 409 when
  [`blueprints/users.py:_profile_leftovers`](../../../blueprints/users.py)
  finds something under it: anything at one of the three places in `_PROFILE_FOLDERS`,
  an empty folder and a same-named file included, or a `candidate` row with exactly
  that username. The answer carries the labels it found as `leftovers`, its message says
  what is there and where, and no config is written. The check runs under
  [`web_infra/provisioning.py:PROFILE_LOCK`](../../../web_infra/provisioning.py)
  together with the taken-name check and the write; if it raises, the route
  answers 500 and nothing is created.
  [`blueprints/users.py:delete_user`](../../../blueprints/users.py)
  (`DELETE /api/users/<username>`, item 133). The body must carry
  `{"confirm": "<username>"}`, and the name must be the stored one exactly,
  letter case included. Refused (403) before anything is removed: the sample
  profiles in `_SAMPLE_PROFILES`. It removes the user's folders under
  `RESUMES_DIR`, `OUTPUT_DIR` and `PERSONAS_DIR`, then the `candidate` row
  (the schema's cascades clear the dependent rows), then the config last: the
  config is what makes a profile exist. The row delete and config unlink both
  happen under [`web_infra/provisioning.py:PROFILE_LOCK`](../../../web_infra/provisioning.py),
  which [`web_infra/provisioning.py:_get_or_provision_candidate`](../../../web_infra/provisioning.py)
  also takes when it creates a row, so a request that arrives in between
  waits, then finds no config and adds no row; the row is deleted once.
  A folder that cannot be removed answers 500 with what remains and leaves
  the row and the config untouched. A row delete that fails also answers 500
  with what remains and keeps the config. Either way the delete can be
  repeated. Every path is checked before anything is
  removed; a folder that does not resolve to exactly `<root>/<user>` is
  refused with 403, and a personas folder that is the bundled templates'
  folder is never removed.
  [`blueprints/users.py:update_config`](../../../blueprints/users.py) answers
  404 for a user that does not exist, so a save cannot re-create a deleted
  profile.
- [`blueprints/diagnostics.py`](../../../blueprints/diagnostics.py) (Sprint
  8.3h, the last seam) — annotation/bootstrap/eval/tune, incl. the SSE
  self-tuning loop; see [[diagnostics-console]].
- [`blueprints/assistant.py`](../../../blueprints/assistant.py) — the one-route
  doc-grounded-assistant seam (`POST /api/assistant/ask`), the first blueprint to
  exist (Sprint 7.5, predates the WS-1 split).
- [`blueprints/lifecycle.py`](../../../blueprints/lifecycle.py) (items 146/147) —
  server lifecycle routes: `GET /healthz` (app identity), `POST /api/shutdown`
  (in-app Quit, same-origin + custom-header guard), `POST /api/heartbeat`
  (keep-alive when idle shutdown is on via `--idle-timeout`).

## Related

- [[code-module-map]] — where `blueprints/` and `web_infra/` sit among the modules.
- [[engineering-workstreams]] — WS-1, the monolith-to-blueprints split this page now reflects.
- [[pipeline-stages]] — the stage sequence the wizard routes drive.
- [[frontend-wizard]] — the client that calls this surface.
- [[corpus-to-output-reach]] — how the B.4/B.5 routes feed the generate prompt.
- [[application-audit-chain]] — the runs/status history behind the tracker routes.
- [[diagnostics-console]] — the diagnostics blueprint's SSE write surface.
- [[consistency-tracks-enforcement]] — why the security gate is uniform (the hook).
- [[openapi-api-reference]] — the spectree OpenAPI decoration on five of these GET routes.
