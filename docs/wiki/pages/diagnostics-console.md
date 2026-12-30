# Diagnostics console

> **Audience:** `dev`
> **Concept:** the localhost-only `/_dashboard` console — a read-only Flask
> blueprint of telemetry + eval tiles, plus the SSE eval / tune / annotation
> write surface in `blueprints/diagnostics.py` that drives the in-browser
> self-tuning loop.
> **Sources:** [`dashboard/routes.py`](../../../dashboard/routes.py),
> [`dashboard/__init__.py`](../../../dashboard/__init__.py),
> [`dashboard/README.md`](../../../dashboard/README.md),
> [`dashboard/templates/dashboard.html`](../../../dashboard/templates/dashboard.html),
> [`blueprints/diagnostics.py`](../../../blueprints/diagnostics.py),
> [`web_infra/http.py`](../../../web_infra/http.py),
> [`web_infra/request_gates.py`](../../../web_infra/request_gates.py),
> [`app.py`](../../../app.py),
> [`docs/dev/architecture.md`](../../dev/architecture.md),
> [`docs/dev/system-model.md`](../../dev/system-model.md).
> **Grounding:** per [`SCHEMA.md`](../SCHEMA.md); conclusions tagged `[synthesis]`.

---

## What it is

A self-contained observability surface mounted at `/_dashboard`, registered as
`app.register_blueprint(dashboard_bp, url_prefix="/_dashboard")` inside
[`app.py:register_blueprints`](../../../app.py) — one call among the ten that
factory function makes (see [[code-module-map]] for the full blueprint
roster). The blueprint object is built in
[`dashboard/routes.py:dashboard_bp`](../../../dashboard/routes.py) with a single
`template_folder`, and re-exported from
[`dashboard/__init__.py`](../../../dashboard/__init__.py). It exists so prompt
tuning is *observable* — which prompt revision moved a score, which rubric fails
most, what each failure cost in dollars and seconds `[synthesis]`.

It is not Product. [`system-model.md`](../../dev/system-model.md) files `dashboard/`
under the **Evaluation** function ("measures, verifies, improves Production"),
alongside `tests/` and `evals/`; [`architecture.md`](../../dev/architecture.md)'s
module map lists it between `db/` and `evals/`. Its *dependency* direction is the
category: it reads the eval harness's outputs and the analyzer's telemetry —
co-location in the route tree is not membership in the Product pipeline
`[synthesis]`.

## The localhost + PII guard

The whole blueprint is loopback-only by a `before_request` hook,
[`dashboard/routes.py:_localhost_guard`](../../../dashboard/routes.py), which
`abort(403)`s unless the host is `localhost`, `127.0.0.1`, `::1`, or `[::1]`.
Since Sprint 8.3a this check is no longer a local duplicate: `_localhost_guard`
**calls the shared**
[`web_infra/request_gates.py:_is_localhost_request`](../../../web_infra/request_gates.py)
(which does the `Host`-header split), rather than re-implementing the host set
inline. The write routes in [`blueprints/diagnostics.py`](../../../blueprints/diagnostics.py)
enforce the **same** posture through the identical `_is_localhost_request`
import, each route returning a JSON 403 when it fails — dashboard and
diagnostics now literally share one function instead of two copies with an
"identical host set" `[synthesis]`. This is the access control for surfaces
that touch PII-bearing artifacts under `evals/fixtures/real/` `[synthesis]`.
The console is not part of the canonical `_safe_username` / `_within` route
gate's threat model except where it *writes* — see "Annotate" below; the
security gate itself is canonical in [`AGENTS.md`](../../../AGENTS.md), cited
not restated (D5).

## Read-only blueprint: two GET routes, pure helpers

[`dashboard/routes.py`](../../../dashboard/routes.py) exports two routes:
[`index`](../../../dashboard/routes.py) (the main console, `GET /`) and
[`run_detail`](../../../dashboard/routes.py) (`GET /api/run/<run_id>`, Epic C C2).
The index reads two JSONL sources — `logs/llm_calls.jsonl` (the
analyzer's per-call telemetry) via
[`_read_jsonl`](../../../dashboard/routes.py) and `evals/results/*.jsonl` via
[`_read_eval_results`](../../../dashboard/routes.py) — then renders one template.
The run_detail route returns one run's composite detail (spans, cost, reliability,
and error records) for the run-detail modal, reading one bounded JSONL pass and
reusing the aggregation helpers ([`dashboard/routes.py:run_detail`](../../../dashboard/routes.py)).
The blueprint never writes ([`dashboard/routes.py`](../../../dashboard/routes.py)
docstring: "Localhost-only by guard. Reads JSONL log files; never writes.") `[synthesis]`.

Schema drift is absorbed at read time, not on disk:
[`_normalize_eval_record`](../../../dashboard/routes.py) coerces legacy
(schema_version 1, int scores, no `prompt_version`), v2 (float, with
`deterministic_metrics`) and v3 records to one shape — stored files are never
rewritten. It `setdefault`s a blank F-14 `jd_label` for records predating that field.

Two limits of that normalization are handled explicitly rather than assumed away,
both worth knowing before adding a tile that renders records directly `[synthesis]`:

- `setdefault` fills a **missing** key but never coerces a **present malformed** one,
  so a record carrying `"jd_label": "Acme"` would reach Jinja as a bare string where
  `.title` resolves to Python's `str.title` **method**.
  [`dashboard/routes.py:_jd_label_display`](../../../dashboard/routes.py) is the
  guard: non-dict in, `""` out; otherwise `title · company` with blanks dropped.
- `evals/results/*.jsonl` also holds non-eval reports from other tools (a
  `vector_before_after_*.jsonl` comparison run) that share the directory and lack
  `fixture`/`score` entirely. Every aggregation already gated on a truthy `fixture`;
  the recent-evals list is the one place rendering individual records, so it applies
  the same gate inside its `itertools.islice` rather than crashing on an `Undefined`
  attribute ([`dashboard/routes.py:index`](../../../dashboard/routes.py)).

[`dashboard/routes.py:_fixture_jd_labels`](../../../dashboard/routes.py) builds **one**
most-recent-non-blank-label-per-fixture map shared by the heatmap header and the
baseline-health rows. Deliberately one map rather than each table capturing labels in
its own loop: the two apply different record filters, so independently computing
"latest per fixture" is not guaranteed to pick the same record — and two tables
disagreeing about the same fixture's identity is worse than no label
([`dashboard/routes.py:_fixture_jd_labels`](../../../dashboard/routes.py) docstring).
The rendered gloss is clamped (`.jd-label`, `max-width: 12rem` + ellipsis) because
`table.heatmap` is `width:auto` with no `overflow-x` wrapper, so an unclamped label
would inflate every column
([`dashboard/templates/dashboard.html`](../../../dashboard/templates/dashboard.html)).

The aggregation helpers are **pure** (record list in, dict out, no I/O except
[`_load_baseline`](../../../dashboard/routes.py)) so they unit-test without a live
app `[synthesis]`. They populate the bento grids of tiles on four of the five tabs (Annotate
has none), each tile opening an inline full-width detail panel ([`dashboard.html:openDetail`](../../../dashboard/templates/dashboard.html); Chart.js — vendored at
[`static/vendor/chart.umd.min.js`](../../../static/vendor/chart.umd.min.js), no
runtime CDN; lazy-init on open):

- **Pipeline** — cost ([`_summarize_calls`](../../../dashboard/routes.py) +
  [`_cost_by_call_kind`](../../../dashboard/routes.py)), reliability
  ([`_reliability`](../../../dashboard/routes.py): error% + `max_tokens`
  truncation%), and a per-`run_id` span waterfall
  ([`_run_trace`](../../../dashboard/routes.py)) — all over the filtered call list. As of item 175, eval-judge calls (`judge_grade` and `judge_distinctiveness`, logged via [`analyzer.py:log_judge_call`](../../../analyzer.py)) are written to the same call log and included in the Pipeline cost panel's aggregations `[synthesis]`.
- **Quality** — baseline-delta health bands
  ([`_baseline_health`](../../../dashboard/routes.py): regressed Δ<−0.5 = the
  merge-block gate, watch Δ<−0.3, else ok), per-rubric pass rate (≥4.0)
  ([`_per_rubric_pass_rate`](../../../dashboard/routes.py)), score trend
  ([`_score_over_time`](../../../dashboard/routes.py), one line per rubric, points
  attributed by `prompt_version`; excludes `status == "judge_error"` records so
  grader crashes do not chart as 0-scores), the (rubric × fixture) HSL heatmap
  ([`_rubric_fixture_heatmap`](../../../dashboard/routes.py); cells with
  `judge_error` render empty), top-20 failure
  modes ([`_failure_mode_frequency`](../../../dashboard/routes.py)), the
  quality-vs-latency Pareto scatter
  ([`_pareto_data`](../../../dashboard/routes.py)), and a **recent evals** tile —
  the most recent 200 records as `timestamp / fixture / jd label / rubric / score /
  prompt v / run / status / failed rules`. That table existed before the v1.0.5
  tabbed-console redesign (`edde81d`) deleted it and was **restored** by item 32 as
  a Quality-tab tile ([`evals/README.md`](../../../evals/README.md) §"How to read
  the dashboard"; [`dashboard/templates/dashboard.html`](../../../dashboard/templates/dashboard.html),
  `data-detail="recent"`). Note what it does *not* show: the three deterministic
  ride-along metrics (`verb_diversity`, `specificity_density`, `grounding_overlap`)
  are **not** dashboard columns — read the raw JSONL for those.
- **Groundedness** — the L0 score over time, deduped one-point-per-run
  ([`_groundedness_trend`](../../../dashboard/routes.py) via
  [`_dedup_by_run`](../../../dashboard/routes.py)) plus the latest run's
  `fabricated_specifics` drill-down
  ([`_latest_groundedness_detail`](../../../dashboard/routes.py)). The score is one run of
  one fixture: the score tile and its panel name the fixture, the run and its time in UTC
  ([`dashboard/templates/dashboard.html`](../../../dashboard/templates/dashboard.html)). The drill-down also
  lists the flagged lines outside the bullets (summary, role intros, cover letter) in
  a separate fold-out labelled as not in the score.
- **Tuning** — runs an A/B pair (baseline vs. candidate override) from the browser via
  `POST /api/tune/run` ([`blueprints/diagnostics.py:tune_run_stream`](../../../blueprints/diagnostics.py)),
  writing eval results via SSE; the prompt picker in [`dashboard/templates/dashboard.html`](../../../dashboard/templates/dashboard.html)
  is populated by [`dashboard/routes.py:_tune_prompt_choices`](../../../dashboard/routes.py),
  which reads `analyzer._BASE_SYSTEM_PROMPTS`. Once the box holds text, picking another
  constant loads that constant's text, and asks first when the text was edited; answering no puts
  the constant back. An empty box stays empty until **Load current text**. The text and its constant survive a page reload, in the browser tab's
  `sessionStorage` ([`dashboard.html:restoreDraft`](../../../dashboard/templates/dashboard.html)).

The open tab is kept in the address (`/_dashboard/#quality`), so a reload comes back to it. An
address that names no known tab opens Pipeline
([`dashboard.html:activateTab`](../../../dashboard/templates/dashboard.html)).

`prompt_version` is the trend axis throughout — score / groundedness charts drop
records lacking one, so a regression is attributable to a specific prompt
revision. The `PROMPT_VERSION`-bump discipline that keeps this honest is
canonical in [`AGENTS.md`](../../../AGENTS.md) (D5).

## In-app help: per-tab + per-tile, a ported primitive

Help appears at two levels: per-tab summaries and per-tile guidance. Each diagnostics pane opens
with a one-line summary + an `(i)`-circle (the static [`.dash-pane-intro`](../../../dashboard/templates/dashboard.html)
rows) that opens a per-tab explainer modal; the Pipeline explainer auto-opens once-ever on first visit.
Every **tile** also carries a lay-line describing what it shows
([`.tile .lay`](../../../dashboard/templates/dashboard.html), Epic C C3 / UX-9) plus an `(i)`-circle
pinned bottom-right (a [`.help-info`](../../../dashboard/templates/dashboard.html) sibling, outside the
tile button to avoid nested-interactive nesting) that opens its own [_DASH_HELP](../../../dashboard/templates/dashboard.html)
entry `[synthesis]`.

The mechanism is a deliberate **port** of the wizard's help primitive (see
[[frontend-wizard]]) — the console is self-contained and never loads
[`static/app.js`](../../../static/app.js), so a tabs-IIFE-local opener
[`dashboard.html:openDashHelp`](../../../dashboard/templates/dashboard.html) + registry
[`dashboard.html:_DASH_HELP`](../../../dashboard/templates/dashboard.html) (keyed
`dashPipeline` / `dashQuality` / `dashGroundedness` / `dashTuning` / `dashAnnotate` at the
tab level, plus per-tile entries) re-implement it inline `[synthesis]`.

It is intentionally **not** coupled: the port reuses the wizard's `#helpModal` element
ids/classes ([`dashboard.html`](../../../dashboard/templates/dashboard.html)) and the same
`cb_help_seen:` localStorage prefix, so the shared `Help` page-object and the UX-suite's
once-ever-suppression seed apply to both surfaces unchanged. First-view auto-open is gated
by [`dashboard.html:_maybeFireDashHelp`](../../../dashboard/templates/dashboard.html),
which returns early on the seen-flag before opening — the suppression contract the UX
suite's tour-stop seed relies on `[synthesis]`. The annotate tab's verdict legend
(`keep`/`fix`/`omit`/`fabricated`, each glossed plainly) and the per-pane "why empty" copy
were rewritten for lay readers in the same pass — the write mechanism (routes + gating) is
unchanged from "The SSE self-tuning loop" below.

Each entry in [`dashboard/templates/dashboard.html:_DASH_HELP`](../../../dashboard/templates/dashboard.html) carries a `learnMore` field (e.g. `'dev-diagnostics#pipeline'`) that [`static/help-modal.js:cbOpenHelpModal`](../../../static/help-modal.js) renders as a "Read more in the docs" link. The URL is constructed via [`cbDocsUrl`](../../../static/help-modal.js), resolving to the published docs root [`CB_DOCS_BASE`](../../../static/help-modal.js) (`https://sartor-docs.taketempo.com/docs/`); the link element is hidden when no `learnMore` target exists. [`tests/test_help_learn_more.py`](../../../tests/test_help_learn_more.py) enforces that every help bubble carries a `learnMore` target and that the page slug and anchor (if any) resolve to published doc page headings `[synthesis]`.

## The SSE self-tuning loop (writes live in `blueprints/diagnostics.py`)

The interactive write surface is **not** in the blueprint — it is a set of
routes in [`blueprints/diagnostics.py`](../../../blueprints/diagnostics.py)
(Sprint 8.3h, the last domain seam extracted from `app.py` — after it the
monolith carried zero routes), keeping the `dashboard_bp` blueprint read-only
`[synthesis]`. Each route is `_is_localhost_request`-gated and streams via
[`web_infra/http.py:_sse`](../../../web_infra/http.py)
(`event: <name>\ndata: <json>\n\n`) over a `text/event-stream` Response so a
paid wait reads as alive — every SSE route captures its `current_app.config`
values as locals **before** the generator runs (the generator executes lazily,
after the view returns and the app context is gone) `[synthesis]`:

- [`blueprints/diagnostics.py:eval_run_stream`](../../../blueprints/diagnostics.py) —
  `POST /api/eval/run`. The browser face of `python evals/runner.py …`: drives
  `evals.runner.run_suite` in a worker thread and streams
  `start`/`fixture_start`/`analyzing`/`clarifying`/
  `generating`/`rubric_done`/`fixture_done`/`done`. **Paid** (Sonnet + Haiku); all
  validation (bad suite, unknown user, missing seed) returns a JSON 4xx *before*
  the worker spends anything.
- [`blueprints/diagnostics.py:tune_run_stream`](../../../blueprints/diagnostics.py) —
  `POST /api/tune/run`. Runs `run_suite` **twice** in one worker — baseline (no
  overrides) then candidate (the pasted `prompt_overrides` map) — and streams a
  per-(fixture, rubric) delta from the LLM-free `evals.tune` helpers. The
  candidate self-stamps `prompt_version=candidate:<hash>` via
  `analyzer.prompt_overrides`, so the regression baseline
  (`evals/runner.py:_load_baseline_scores`) and dashboard baseline views
  exclude it via `hardening.is_candidate_record`; promote stays manual (the
  route never edits `analyzer.py`).
- `POST /api/annotation/*` — the annotation-step write surface, running the v1.0.4
  tuning loop in-browser, all in
  [`blueprints/diagnostics.py`](../../../blueprints/diagnostics.py):
  [`annotation_bootstrap_stream`](../../../blueprints/diagnostics.py)
  (`/api/annotation/bootstrap`, paid) drives analyze→clarify→generate over pasted
  JDs; [`annotation_save`](../../../blueprints/diagnostics.py) writes a
  fail-closed-validated `annotations.json`;
  [`annotation_collate`](../../../blueprints/diagnostics.py) (`…/collate`,
  deterministic) reuses `collate_expected` + `build_improvement_brief` →
  `expected.json` + `improvement_brief.md` + a runnable anchor `jd.txt`;
  [`annotation_score_grounding`](../../../blueprints/diagnostics.py) (`…/score`,
  **no paid calls**) backfills NLI/MiniCheck pre-scores over a throwaway
  in-memory SQLite.

### The annotation routes fail closed on a mismatched pin (items 11 → 13, 5)

[`blueprints/diagnostics.py:_resolve_bootstrap_pin`](../../../blueprints/diagnostics.py)
decides which bootstrap doc a fixture's routes read, and now returns
`(path, stale_reason)` rather than a bare path. Item 11 pinned the read to
`annotations.json`'s own `bootstrap_source` so a later bootstrap run — which always
gets its own `bootstrap-<timestamp>.json`
([`_new_bootstrap_path`](../../../blueprints/diagnostics.py)) — could not silently
misalign an in-progress annotation. Item 13 found that fix checked only that the
**path** existed, never that its **content** still matched: a run overwriting that
same path in place still resolved silently, producing a real fixture whose `jd.txt`
and `expected.json` came from different postings.

So when the annotation carries a `bootstrap_fingerprint` (see [[eval-harness]]), the
resolver re-fingerprints the pinned file and, on a mismatch, sets `stale_reason` and
returns `path=None` — it deliberately does **not** fall through to the newest
`bootstrap-*.json`, because silently substituting a different bootstrap is the exact
failure being guarded. Load, Save, Score and Collate turn that into an HTTP **409**,
"Stale bootstrap pin" with the reason
([`blueprints/diagnostics.py:_stale_pin_response`](../../../blueprints/diagnostics.py)),
before writing anything, and the page shows the reason. A fixture with no bootstrap at all
answers 404. The fixture list keeps a stale fixture and marks it "stale"
([`blueprints/diagnostics.py:_stale_fixture_summary`](../../../blueprints/diagnostics.py)).
Collate answers a second **409** when
`ensure_anchor_covered_by_annotations` rejects the anchor
([`blueprints/diagnostics.py:annotation_collate`](../../../blueprints/diagnostics.py)).
Annotations predating the field are unaffected — the check is skipped, not
failed `[synthesis]`. `_resolve_bootstrap_path` survives as a thin
convenience wrapper that discards the reason; the fixture list reads through it.

**The server owns the scores and the pin (item 5).** Scoring rewrites the pinned bootstrap file with
the scores in it, which changes its fingerprint. So the Score route stores the new fingerprint in
`annotations.json` with the scores, but only when the file carried the old one
([`blueprints/diagnostics.py:_patch_annotation_scores`](../../../blueprints/diagnostics.py)). If the
pin or the bootstrap's content changed while scoring ran, the stream ends in an error event and no
scores are written ([`blueprints/diagnostics.py:annotation_score_grounding`](../../../blueprints/diagnostics.py)).
Save takes the score fields, `bootstrap_source` and `bootstrap_fingerprint` from the server's files,
because the browser may hold a draft from before scoring; where the bootstrap has no score, the saved
file's is kept ([`blueprints/diagnostics.py:_adopt_server_fields`](../../../blueprints/diagnostics.py)).
Since Save writes the current fingerprint itself, it first compares the document's bullets, skills
and clarification questions with the pinned bootstrap's, and answers 409 when they differ
([`blueprints/diagnostics.py:_bootstrap_identity`](../../../blueprints/diagnostics.py)). The page
makes the same comparison before it restores a browser draft
([`dashboard.html:_bootstrapIdentity`](../../../dashboard/templates/dashboard.html)).

**A restored draft can be discarded (item 257).** While the open labels came from a browser draft,
the page shows a **Discard draft** button. It asks first, loads the last saved labels (or the blank
set) and only then drops the draft, so a failed load keeps it
([`dashboard.html:discardDraft`](../../../dashboard/templates/dashboard.html),
[`dashboard.html:loadFixture`](../../../dashboard/templates/dashboard.html)). Reload rebuilds the
fixture list only.

The same routes surface F-14 labels so a JD's identity is visible at the moment it
matters: `annotation_fixtures` passes the bootstrap's `jd_labels` through to the
fixture dropdown; the collate response adds `anchor_jd_label` next to `anchor_jd`, and
the server log line names both; and the bootstrap SSE `done` event carries `jd_labels`
plus a company-preferred-title-fallback-`?` summary in its log line
([`blueprints/diagnostics.py`](../../../blueprints/diagnostics.py)). Browser-side,
`jdLabelText` / `jdLabelsSummary` in
[`dashboard.html`](../../../dashboard/templates/dashboard.html) mirror
`_jd_label_display` — a deliberate duplication, since the payload crosses the wire as
JSON and cannot share the one Python rule. `jdLabelsSummary` refuses to single out a
posting when a bootstrap covers more than one, rendering a count + names instead:
there is no single "the" identity until an anchor is resolved at collate time
`[synthesis]`.

**Paid-run single-flight lock:** Concurrent paid runs are blocked at two layers. A
global client-side `window.sartorRunLock` ([`dashboard.html`](../../../dashboard/templates/dashboard.html))
gates the six long-running-run buttons in `LOCK_BTN_IDS` (eval / tune / bootstrap /
grounding-score / collate-run / the static Collate button; all paid except grounding-score,
which scores locally on CPU) within one browser tab; `acquire()` returns an owner token (numeric)
or null, and `release(token)` is a no-op unless that token owns the lock (item 119). A server-side
process-wide run slot ([`blueprints/diagnostics.py:_RUN_SLOT`](../../../blueprints/diagnostics.py),
a `threading.Lock`) is taken by the four SSE run routes via
[`blueprints/diagnostics.py:_single_flight_sse`](../../../blueprints/diagnostics.py) after their
eager validation, answering HTTP 409 with error "A diagnostics run is already in progress." if
held (item 117). The slot lives as long as the work, not the connection — a disconnect only asks the worker
to stop at its next checkpoint, so the worker frees it in its `finally`. While any one run is in flight,
the tab buttons are disabled and a prominent `#runLockBanner` warns the user not to close the tab
`[synthesis]`. `seed_export` (the deterministic corpus snapshot feature in the Annotate tab) deliberately
does not acquire the lock and may run in parallel with paid runs `[synthesis]`.

**Run cancellation (disconnect-as-cancel):** Each SSE route polls its result queue
with a [`blueprints/diagnostics.py:_HEARTBEAT_INTERVAL_S`](../../../blueprints/diagnostics.py)
`5.0`-second timeout instead of blocking forever on `queue.get()` — one
`events.get(timeout=_HEARTBEAT_INTERVAL_S)` inside each of
[`annotation_score_grounding`](../../../blueprints/diagnostics.py),
[`annotation_bootstrap_stream`](../../../blueprints/diagnostics.py),
[`eval_run_stream`](../../../blueprints/diagnostics.py) and
[`tune_run_stream`](../../../blueprints/diagnostics.py) —
yielding a plain SSE comment line (`: heartbeat\n\n`) when the timeout expires.
Without periodic yields, a closed tab is invisible to Werkzeug until the blocking
worker call finishes — with the heartbeat, a disconnect is noticed within 5 seconds
`[synthesis]`. When the client closes the fetch or clicks the Cancel button (both fire
`GeneratorExit` into the generator), each SSE route wraps its stream body in
`try/except GeneratorExit` — one block per route, in the same four functions
(`annotation_score_grounding`, `annotation_bootstrap_stream`, `eval_run_stream`,
`tune_run_stream`) — to
capture the disconnect, set a `threading.Event(cancel_event)`, and pass
`cancel_check=cancel_event.is_set` into its evals-layer call
([`run_grounding_signals`](../../../blueprints/diagnostics.py),
[`run_pipeline_over_jd_texts`](../../../blueprints/diagnostics.py),
[`run_suite`](../../../blueprints/diagnostics.py) for both eval and tune) so worker
threads can short-circuit their loops on cancellation `[synthesis]`. The
`tune_run_stream` route has an additional optimization: its baseline-then-candidate
worker checks `if not cancel_event.is_set()` before starting the expensive
candidate run, so a disconnect during baseline skips the candidate entirely rather than
launching a second full paid run the client gave up on `[synthesis]`. Cancellation is
signalled by client disconnect rather than a separate `POST /cancel` route `[synthesis]`.
An earlier version of this page gave the reason as a
single-threaded server that could not service a second request while the SSE connection
was open; that is false, because the production entry point is threaded (Flask's
`run()` defaults `threaded=True`, observed in
[`tests/test_production_server_concurrency.py`](../../../tests/test_production_server_concurrency.py)).
The reason the design chose disconnect-as-cancel is therefore not established here. The frontend
[`dashboard.html`](../../../dashboard/templates/dashboard.html) Cancel button shows
"Cancelling…" on click but offers no server confirmation — once the fetch aborts, the
client side cannot receive a message from a closed connection, making this an
accepted UX limitation rather than a defect `[synthesis]`.

Every annotation write is contained:
[`blueprints/diagnostics.py`](../../../blueprints/diagnostics.py) routes apply
`_safe_username()` (from `web_infra`) + `secure_filename(slug)` +
`_within(path, current_app.config["ANNOTATION_ROOT"])` (= `evals/fixtures/real/`,
gitignored) — the canonical gate from [`AGENTS.md`](../../../AGENTS.md), here on
a localhost-only seam (D5). This module imports no `anthropic` itself — the paid
work is delegated to `evals.runner` / `evals.bootstrap` / the `web_infra`
client factory, so `blueprints/diagnostics.py` is **not** on the PX-08 egress
allowlist `[synthesis]`.

## Error capture and run-detail modal (Epic C C1c, C2)

Errors on LLM calls are now captured with redaction and size limits. Every error row
(`status="error"`) in `logs/llm_calls.jsonl` carries two new fields (since C1c):
`error_type` (the exception class name) and `error_message` (the exception text, redacted
and capped). The redaction is deterministic, run by
[`analyzer._redact_error_message`](../../../analyzer.py) in the exception handlers of
[`analyzer._call_llm_streaming`](../../../analyzer.py) (its `finally` block then builds
the row and writes it, or hands it to the parse loop to write through
[`analyzer._emit_deferred_row`](../../../analyzer.py) when a `row_sink` was passed), and masks API keys, header values, and caps the message at 500 characters
with a `…[truncated]` marker `[synthesis]`. See
[`SECURITY.md` §User data residency](../../../SECURITY.md) for the telemetry contract.

The run-detail modal (Epic C C2, UX-7/UX-8) lets users drill into a run's error records by
clicking a `run_id` link in the Pipeline waterfall or an error-count badge in any tile.
The [`run_detail`](../../../dashboard/routes.py) route (`GET /api/run/<run_id>`) returns one
bounded JSONL pass over the call log, filtered to that run_id, then computes the same
trace / reliability / cost aggregations reused by the index, plus an `errors` list
carrying `call_kind`, `timestamp`, `model`, `stop_reason`, `latency_ms`, `error_type`,
and `error_message` `[synthesis]`. Rows written before C1c carry `None` for the message
fields, never empty strings or fabricated defaults.

## Run-lock gating and UI feedback (Epic C C1b, C3)

Long-running-run buttons (eval / tune / bootstrap / grounding-score / collate-fixture;
all paid except grounding-score, which scores locally on CPU) are gated by both a client-side lock in `window.sartorRunLock` and a server-side run slot — see
"Paid-run single-flight lock" above for the dual-layer design `[synthesis]`. The client lock's
`acquire()` returns an owner token (or null), and `release(token)` only succeeds when the token
matches, making the lock idempotent and safe against declined or already-finished callers
(item 119). While any one run is in flight, the other buttons are disabled and a prominent opaque
`#runLockBanner` (sticky, above the sticky tabs) warns the user not to close the tab
`[synthesis]`. Deterministic runs like seed-export do not acquire the lock and may run in parallel.
While the banner shows, a CSS `:has()` rule on
[`runLockBanner`](../../../dashboard/templates/dashboard.html) moves the sticky tab bar down to sit under it
`[synthesis]`.

Tabs are themselves sticky ([`dashboard/templates/dashboard.html`](../../../dashboard/templates/dashboard.html),
`.dash-tabs`) so users don't lose their place on long scrolling panes (Annotate, Tuning).
An opaque background on the tabs is required to prevent page content scrolling underneath
and showing through — on smaller screens where tabs wrap, the gap between rows would
otherwise be transparent, breaking the sticky affordance `[synthesis]`.

## Related

- [`docs/dev/diagnostics.md`](../../dev/diagnostics.md) — canonical per-tab developer reference (routes, paid-run gating, run-lock mechanics).
- [[code-module-map]] — where `dashboard/`, `blueprints/diagnostics.py`, and the eval tooling sit in the tree.
- [[eval-harness]] — `evals/runner.py`, whose `results/*.jsonl` this console reads.
- [[route-surface]] — the Flask routes, including the SSE eval/tune/annotation seam.
- [[frontend-wizard]] — the wizard help primitive this console ports.
