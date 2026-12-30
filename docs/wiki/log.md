# Wiki log

> Append-only record of ingest + lint runs and structural changes to the wiki.
> Newest entry last. See [`SCHEMA.md`](SCHEMA.md) for the source model these record.

## 2026-06-08 — skeleton stood up (`docs/wiki-skeleton`)

Created the committed `docs/wiki/` skeleton (WS-4a step 2):
[`SCHEMA.md`](SCHEMA.md), [`index.md`](index.md), [`overview.md`](overview.md)
(seeded from and deferring to [`../system-model.md`](../system-model.md)), this
`log.md`, `.last_ingest_sha` (sentinel — no ingest yet), and the empty `pages/` home.
Added the root [`llms.txt`](../../llms.txt).

**No code ingest yet.** `pages/` is empty and `.last_ingest_sha` carries no SHA, so the
first `/wiki-ingest` (after the `/wiki-*` skills land in `feat/wiki-skills`, WS-4a step
3) performs a full cold pass. See
[`../dev/RELEASE_ARC.md`](../dev/RELEASE_ARC.md) §Phase 4.5.

## 2026-06-09 — first ingest: the excellence-walk source (`wiki/ingest-excellence-walk`)

**Mode: content-scoped ingest — NOT a code cold pass / diff pass** (WS-4a step 4). The
first real population of `pages/`. Scoped to the preserved excellence-walk source only,
synthesized per [`SCHEMA.md`](SCHEMA.md)'s page conventions + one grounding rule.

**Sources read** (all under [`../dev/excellence-walk/`](../dev/excellence-walk/)):
`excellence-walk.md` (master capture), `q1-overview.md`, `q2-consistency.md`,
`q3-downloads.md`, `README.md`. `walkthrough-sprint-plan.md` was read for provenance only
(its content is already folded into [`../dev/RELEASE_ARC.md`](../dev/RELEASE_ARC.md) §Phase
4.5) and got no page.

**Pages created (8):** `excellence-walk` (provenance hub), `system-model-derivation`,
`project-self-assessment`, `consistency-tracks-enforcement`, `non-dependency-downloads`,
`engineering-workstreams`, `llm-wiki-design`, `governance-extraction`. `index.md` updated;
`[[backlinks]]` reconciled bidirectionally.

**`.last_ingest_sha` deliberately LEFT at the sentinel.** That checkpoint tracks the last
successful **code** ingest (per [`SCHEMA.md`](SCHEMA.md) "Source model"); this was a
*docs* ingest, not a code pass. Advancing it would falsely assert the code was ingested
and would prematurely silence the commit-time freshness reminder before WS-4b ever runs.
It stays the sentinel until `wiki/cold-ingest-code` (WS-4b, after Sprint 6.4). The
excellence-walk pages are grounded in committed docs, so they are not subject to the
`sha → HEAD` code-staleness check.

**The source stays put — it already *is* the raw layer.** `docs/dev/excellence-walk/`
remains a frozen, git-tracked source. Per [`SCHEMA.md`](SCHEMA.md), git already provides
the raw-layer role for tracked material (immutable, diffable, provenanced), so `raw/`
stays at zero and **nothing is copied or relocated into a `raw/` folder** — the wiki pages
synthesize *from* this source and cite it. (Any future `raw/` is the Governance pass's
concern, scoped to genuinely-homeless *prescriptive* material — not a relocation home for
this descriptive capture; see [`pages/governance-extraction.md`](pages/governance-extraction.md).)

**Verification (lint + audit checks, per the `/wiki-lint` + `/wiki-audit` procedures).**
Lint: **PASS** (no ERROR) — all 8 pages present and listed in `index.md`; every
`[[backlink]]` resolves to an existing page slug; every relative link target resolves
(22/22); no orphans; staleness = sentinel (a code cold pass is pending — expected, not an
error); code-module coverage = INFO (WS-4b). Audit (`consistency-tracks-enforcement` +
`governance-extraction`): all load-bearing claims **SUPPORTED** against cited sources; no
UNSUPPORTED. Freshness reminder confirmed **silent** (sentinel carries no 40-char SHA).

## 2026-06-13 — second ingest: the code cold pass (`wiki/cold-ingest-code`)

**Mode: code COLD pass** (WS-4b, item 5) — the first ingest of the *code* architecture,
distinct from the 2026-06-09 content-scoped pass. The repo at HEAD `9816b45` was read,
chunked per the [`../architecture.md`](../architecture.md) module map, and synthesized
into **16 new `pages/`**, every code claim `path:line`-grounded per
[`SCHEMA.md`](SCHEMA.md)'s one grounding rule.

**Sources read** (HEAD `9816b45`): `analyzer.py`, `hardening.py`, `parser.py`,
`generator.py`, `scraper.py`, `json_resume.py`, `corpus_to_json_resume.py`,
`pdf_render.py`, `app.py`, `db/` (`models.py`, `build_context.py`, `persist_run.py`),
`evals/` (`runner.py`, `bootstrap.py`, `rubrics/`), `dashboard/`, `static/app.js`,
`templates/index.html`, plus [`../architecture.md`](../architecture.md) +
`../diagrams/*.mmd` (retired 2026-07-10, `docs/diagrams-a11y`).

**Pages created (16):** `code-module-map` (hub), `deterministic-llm-boundary`,
`prompt-version-discipline`, `context-set-contract`, `iteration-audit-chain`,
`corpus-data-model`, `corpus-to-output-reach`, `application-audit-chain`,
`pipeline-stages`, `llm-call-catalog`, `generation-and-grounding`, `route-surface`,
`frontend-wizard`, `document-rendering`, `eval-harness`, `diagnostics-console`.
[`index.md`](index.md) updated; `[[backlinks]]` reconciled bidirectionally, incl. new
inbound links into `consistency-tracks-enforcement`, `project-self-assessment`,
`engineering-workstreams`, and `non-dependency-downloads`.

**Audience-tag convention authored** ([`SCHEMA.md`](SCHEMA.md) "Audience tag"): a
machine-parseable blockquote line `> **Audience:** ` + a backticked `user`|`dev` token,
plus blanket path→audience rules. All content pages stamped — [`overview.md`](overview.md)
= `user`; the 24 `pages/` = `dev`. `audience: user` education pages are **reserved** for
the Sprint-6.5 sweep (a lint INFO, not an error). This is the boundary the planned
doc-assistant access plane gates on (see
[`../dev/memory-architecture.md`](../dev/memory-architecture.md)).

**`.last_ingest_sha` advanced sentinel → `9816b45851acf5aac3e4249e14bdd8664a8fab29`** —
this *is* the code pass, so the checkpoint now carries a real 40-char SHA and the
commit-time freshness reminder goes live (it was deliberately silent under the sentinel).

**Diagram drifts folded in** (the re-read caught them, as tracked in
[`../dev/RELEASE_CHECKLIST.md`](../dev/RELEASE_CHECKLIST.md)): Step-2 in
`../diagrams/pipeline.mmd` (retired 2026-07-10, `docs/diagrams-a11y` —
content lives solely in `../architecture.md` now) + the embedded copy in
[`../architecture.md`](../architecture.md) "GET INTERVIEW QUESTIONS" → "GET CLARIFYING
QUESTIONS" (the Step-6 iterate flow was already correct);
`../diagrams/data-flow.mmd` (retired 2026-07-10) cover-letter node brought up to
`cover_TS.docx /<br/>.pdf / .md` to match the already-correct `../architecture.md`.

**Authoring method.** A 16-page Workflow — one author agent per page, then a *different*
adversarial grounding auditor per page (the [`/wiki-audit`] discipline). 8 pages passed
clean; 8 had drift the audit caught and the fix pass corrected — e.g. the `app.py` route
count (75 → **92** `@app.route`), `check_refinement_scope` as a 2nd raw LLM call site that
bypasses the `_call_llm` funnel, `_emit_call_log`'s JSON key (`call`, not `call_kind`), and
`CandidateInfo`'s `linkedin_url`/`website_url` (not `links`).

**Verification (lint + audit).** Lint: **PASS** (no ERROR) — all **24** `pages/` ↔
`index.md` agree both ways; every `[[backlink]]` resolves (no dangling); no orphans
(`code-module-map` is the hub); staleness now = a real 40-char SHA (= HEAD, 0 code files
changed since). Audit: the adversarial per-page pass + an independent re-verify of the
highest-impact structural claims (route count, the scope-check call site, the telemetry
key) all SUPPORTED at HEAD; zero UNSUPPORTED remain. Gate: `ruff` ✓ · `mypy` ✓ · `pytest`
**1169/1169** (docs-only — no `.py` touched).

## 2026-06-13 — diff refresh: Chart.js vendoring (`chore/wiki-refresh`)

**Mode: diff** (`9816b45` → `e4e01fd`). Triggered by PX-01 (`fix/vendor-chartjs`,
2026-06 product review), which vendored Chart.js to
[`../../static/vendor/chart.umd.min.js`](../../static/vendor/chart.umd.min.js) and
dropped the `cdn.jsdelivr.net` runtime fetch.

**Scope.** The 78-file diff split: **38** files under `docs/dev/reviews/` were
**excluded** (the review archive forbids wiki ingestion — provenance model); **~28**
`docs/wiki/` files are the artifact, not sources; of the 11 actionable source changes,
`../architecture.md` + `../diagrams/{pipeline,data-flow}.mmd` were WS-4b's own
drift-fixes **already reflected** in the pages it wrote (re-read confirmed, no page
change). A whole-wiki grep confirmed exactly one stale line.

**Page changed (1).** [`pages/diagnostics-console.md`](pages/diagnostics-console.md) —
the shared-drawer note "Chart.js from CDN" → "Chart.js — vendored at
`static/vendor/chart.umd.min.js`, no runtime CDN", with a `path` cite per the grounding
rule. `index.md` unchanged (its one-liner didn't reference the CDN).

**Verification.** Wiki grep for `cdn`/`chart…from…CDN` → only score-over-time chart
hits remain. Gate: `ruff` ✓ · `mypy` ✓ · `pytest` **1169/1169** (docs-only — no `.py`).

## 2026-06-14 — diff refresh: v1.0.6 PX band (`chore/wiki-refresh-px-v106`)

**Mode: diff** (`e4e01fd` → `93a34b9`). The v1.0.6 PX band since the last code-keyed
checkpoint: **PX-02** (profile/website scrape re-wire — the only substantial code change),
PX-08/PX-13 (egress falsifiability test + eval-smoke gate exit-2 guard), PX-03/05/07
(disclosure docs), PX-09/PX-14 (C-0 no-invention reword + GROUNDING_METRIC three-source
union — a [`../dev/GROUNDING_METRIC.md`](../dev/GROUNDING_METRIC.md) *doc* reword, **not** a
code change).

**Scope.** Canonical living docs (`AGENTS.md`, `CONTRIBUTING.md`, `SECURITY.md`,
`vision.md`, [`../system-model.md`](../system-model.md), `../walkthrough.md`, `../dev/*`,
`CHANGELOG.md`, `pyproject.toml`, `llms.txt`, …) are wiki-**referenced**, never duplicated
(design fork D5) — no page restates them. The `docs/wiki/` files in range
([`overview.md`](overview.md), [`pages/diagnostics-console.md`](pages/diagnostics-console.md),
this `log.md`, `.last_ingest_sha`) are the prior `chore/wiki-refresh` pass's own artifacts,
already current at `e4e01fd` (`overview.md`'s PX-09 re-sync to `../system-model.md` was done
there — a re-read confirmed, no page change this round). New test files add no new
wiki-keyed concept. Of the actionable **source** changes, four facts drifted.

**Pages changed (4).**
- [`pages/route-surface.md`](pages/route-surface.md) — `@app.route` count `92` → **93**;
  added the PX-02 [`app.py:fetch_profile`](../../app.py) route
  (`POST /api/users/<u>/profile/fetch`), `_safe_username` + `_within(config_path, CONFIGS_DIR)`-gated,
  running the deterministic `scraper.fetch_profile_content` and caching into
  `Candidate.online_profile_text`.
- [`pages/corpus-data-model.md`](pages/corpus-data-model.md) — alembic head `0009` → **0010**
  ([`0010_online_profile_text.py`](../../db/migrations/versions/0010_online_profile_text.py),
  `down_revision="0009"`): adds `Candidate.online_profile_text`, the PX-02 scrape cache — a
  **DISTINCT** channel from the `profile_text` β.6 positioning summary; native `ADD COLUMN`
  (no batch recreate) because `candidate` is a parent table (cascade-delete safety).
- [`pages/eval-harness.md`](pages/eval-harness.md) — `PROMPT_VERSION` `2026-06-12.2` →
  **`2026-06-13.1`** (PX-02 added the `<candidate_web_presence>` block).
- [`pages/prompt-version-discipline.md`](pages/prompt-version-discipline.md) — the same stale
  `PROMPT_VERSION` literal → **`2026-06-13.1`**.

[`index.md`](index.md) corpus-data-model one-liner `0009` → `0010`. No `[[backlink]]` changes
(no new pages). `assemble_source_union` wording **left as-is** — already the 3-source union;
PX-14 changed `GROUNDING_METRIC.md`, not the function body (verified: the `hardening.py` diff
touches only `CandidateInfo` + `build_context_set`).

**`.last_ingest_sha` advanced `e4e01fd` → `93a34b9738a5272d39539675d3fe56ea91b5fd31`** (HEAD).

**Authoring + verification.** Four direct factual edits (every value pre-verified against
HEAD), then a per-page **adversarial grounding audit** (author≠auditor; one read-only
auditor per page, falsify-against-source). 3 pages PASS clean; the route-surface audit
**caught a real error** — the first draft wrongly called `fetch_profile` `_within`-free, but
it runs `_within(config_path, CONFIGS_DIR)` ([`app.py`](../../app.py):256-258) — corrected +
re-grounded. All changed claims SUPPORTED at HEAD (`grep -c @app.route app.py` = 93; head
`0010`, nothing revises it; `PROMPT_VERSION` = `2026-06-13.1` at `analyzer.py:280`). Lint:
24 `pages/` ↔ `index.md` agree both ways; every `[[backlink]]` resolves; staleness now =
HEAD. Gate: `ruff` ✓ · `mypy` ✓ (159 files) · `pytest` **1191/1191** (docs-only — no `.py`;
the one full-suite failure was the known intermittent UX-tier flake
`test_positioning_pin_preserves_title_pin`, green on isolated re-run).

## 2026-06-14 — content pass: user-facing education guides (`feat/education-tailor-corpus-wizard`)

**Mode: hand-authored content pass — NOT a code ingest / diff pass** (Sprint 6.5, #1 + #18).
The first authoring INTO the wiki's reserved `audience: user` section, mirroring the in-app
education copy this branch ships. Like the 2026-06-09 excellence-walk pass, this is a
*content* pass: it does **not** advance `.last_ingest_sha` (that checkpoint tracks the last
**code** ingest, per [`SCHEMA.md`](SCHEMA.md) "Source model"). The branch *does* change code
(`static/app.js`, `static/style.css`, tests), so the dev-tier
[`pages/frontend-wizard.md`](pages/frontend-wizard.md) may now drift from HEAD — that
code-keyed refresh is deferred to a later `chore/wiki-refresh` / the version-bump branch, and
leaving the checkpoint at `93a34b9` keeps the freshness reminder correctly flagging it.

**Pages created (5, `audience: user`):** `using-sartor` (the first-run hub),
`tailoring-a-resume`, `career-corpus`, `resume-templates`, `candidate-memory`. Each mirrors
the in-app `_HELP_REGISTRY` copy (`static/app.js`) and the wizard surfaces in
`templates/index.html`; plain-language, no technical background assumed.

**Wiki meta updated.** [`index.md`](index.md) gained a "User-facing education" section and
its "Reserved / planned" note flipped from *reserved* to *authored*; [`SCHEMA.md`](SCHEMA.md)
"Audience tag" + "Status" updated (the `user`-tier set is now [`overview.md`](overview.md) +
these five); [`overview.md`](overview.md) gained a one-line "new here?" pointer to
`using-sartor`. `[[backlinks]]` reconciled bidirectionally among the five (hub ↔ guides).

**Verification.** Every `[[backlink]]` resolves to an existing page slug (the five new guides
+ the cross-links among them); the only relative links out are to [`overview.md`](overview.md),
which resolve. Grounding: each user page describes shipped, observable behavior and names the
source surfaces (`templates/index.html` panels + `static/app.js` `_HELP_REGISTRY`); the
no-fabrication promise defers to [`overview.md`](overview.md) (D5 — not restated). The full
quality gate (`ruff` + `mypy` + `pytest` incl. `-m ux` / the axe gate) is run on the branch's
combined code + content before commit; the result is recorded with the branch in
[`../dev/RELEASE_CHECKLIST.md`](../dev/RELEASE_CHECKLIST.md).

## 2026-06-15 — diagnostics-console education landed; dev-tier drift noted (`feat/education-diagnostics-annotate`)

**Mode: note only — NOT an ingest / diff pass** (Sprint 6.5, #15 + #20 + #22). This branch
applied in-app help to the localhost `/_dashboard` console (its own ported help mechanism in
`dashboard/templates/dashboard.html` + lay-language annotate/empty-state copy). The console is
a **dev surface**, so the education is dev content — **no `audience: user` page is authored**;
the in-app copy is the home for it.

**Dev-tier drift.** The dev-tier [`pages/diagnostics-console.md`](pages/diagnostics-console.md)
now drifts from HEAD (the console gained a `#helpModal`, a per-tab `_DASH_HELP` registry, and
rewritten copy). As with the 2026-06-14 frontend changes, `.last_ingest_sha` is **left at**
`93a34b9` (this is not a code ingest), which keeps the commit-time freshness reminder correctly
flagging the dev-tier pages. The consolidated code-keyed refresh (`diagnostics-console.md` +
`frontend-wizard.md`) is deferred to a later `chore/wiki-refresh` / the version-bump branch —
do NOT spin a standalone wiki branch.

**Follow-on (`docs/eval-stack-install-guide`, #17, 2026-06-15).** The user-facing install
docs branch appended **one sentence** to the same `dashboard/templates/dashboard.html`
`dashQuality` help body (an eval-stack install pointer → `CONTRIBUTING.md` / `docs/install.md`).
Same file, same conclusion: the `diagnostics-console.md` drift is already flagged above and
`.last_ingest_sha` stays at `93a34b9` — the deferred consolidated refresh picks this up too. No
new wiki branch.

## 2026-06-15 — diff refresh: Sprint 6.5 education (dev-tier pages) (`chore/version-bump-v1.0.6`)

**Mode: diff** (`93a34b9` → `7d8f427`). The consolidated, code-keyed dev-tier refresh deferred
by the 2026-06-14 (`feat/education-tailor-corpus-wizard`) content pass and the 2026-06-15
(`feat/education-diagnostics-annotate`) note — both left `.last_ingest_sha` parked at `93a34b9`
precisely so this version-bump branch would pick the drift up. The `/wiki-ingest` op is dormant
(not installed), so this pass was done by hand per [`SCHEMA.md`](SCHEMA.md)'s page + grounding
conventions.

**Scope.** The Sprint 6.5 education band since the parked checkpoint. The FRONTEND source changes
in range are [`../../static/app.js`](../../static/app.js) (+336),
[`../../dashboard/templates/dashboard.html`](../../dashboard/templates/dashboard.html) (+285),
[`../../static/style.css`](../../static/style.css) (+57), and
[`../../templates/index.html`](../../templates/index.html) (+19): the reusable in-app help
primitive (`#helpModal` + `openHelpModal` + `_HELP_REGISTRY` + `_initHelp`), per-surface
`(i)`-circle help, the KW3 new-user first-run tour (`_helpTourArmed` / `_maybeFireTourStop` /
`_fireWizardTourStop`), the dashboard's PORT of that primitive (`#helpModal` + `_DASH_HELP` +
`openDashHelp` + `_maybeFireDashHelp`), and the rewritten dashboard annotate / empty-state copy —
plus #17's one-sentence eval-stack pointer in the `dashQuality` help body. The `audience: user`
education guides ([`using-sartor`](pages/using-sartor.md), …) were already authored in the
2026-06-14 content pass and were **not** re-touched (D5 — content pass, not a code key). The
`../../ui_pages/{dashboard_console,selectors}.py` changes in range are Playwright POM / selector
test infrastructure — no wiki page describes that layer, so no page change.

**Pages changed (2, both `audience: dev`).**
- [`pages/diagnostics-console.md`](pages/diagnostics-console.md) — added an "In-app help: a ported
  primitive, not a shared import" section (the `.dash-pane-intro` summary + `(i)` rows;
  [`openDashHelp`](../../dashboard/templates/dashboard.html) +
  [`_DASH_HELP`](../../dashboard/templates/dashboard.html) keyed
  `dashPipeline`/`dashQuality`/`dashGroundedness`/`dashTuning`/`dashAnnotate`; the once-ever
  [`_maybeFireDashHelp`](../../dashboard/templates/dashboard.html); the deliberate-port-not-import
  point — reuses the wizard's `#helpModal` ids + `cb_help_seen:` prefix, never loads `app.js`) +
  the lay-language annotate/empty-state note. Added `dashboard/templates/dashboard.html` to the
  Sources header and a `[[frontend-wizard]]` backlink.
- [`pages/frontend-wizard.md`](pages/frontend-wizard.md) — extended the Concept line; added an
  "In-app help + the KW3 first-run tour" section ([`_HELP_REGISTRY`](../../static/app.js) +
  [`openHelpModal`](../../static/app.js) + [`_initHelp`](../../static/app.js) +
  [`_maybeAutoOpenHelp`](../../static/app.js) / `cb_help_seen:` seam; the shared `#helpModal`
  ([`templates/index.html`](../../templates/index.html)) + `.help-info` CSS
  ([`static/style.css`](../../static/style.css)); the KW3 tour —
  [`_helpTourArmed`](../../static/app.js) / [`_maybeFireTourStop`](../../static/app.js) /
  [`_fireWizardTourStop`](../../static/app.js), armed by `createUser` + an empty-corpus
  `_landingTab`, fired from `_wizardRender` / wizard entry, `offsetParent`-guarded). Added
  `static/style.css` to Sources + a `[[diagnostics-console]]` backlink.

[`index.md`](index.md) unchanged (both one-liners stayed true). No new pages (29 `pages/` total).
The new `[[frontend-wizard]]` ↔ `[[diagnostics-console]]` backlink pair is bidirectional. Neither
page carries a per-page source-SHA marker (`SCHEMA.md` stamps only the audience tag), so only
`.last_ingest_sha` advances.

**`.last_ingest_sha` advanced `93a34b9` → `7d8f427e16be8a9110de202026cb0becb79b6694`** (HEAD).

**Authoring + verification.** Direct factual edits; every cited symbol pre-verified at HEAD
(`openHelpModal`:1644 / `_initHelp`:1689 / `_HELP_REGISTRY`:1484 / `_armHelpTour`:1756 /
`_maybeFireTourStop`:1760 / `_fireWizardTourStop`:1772 in `static/app.js`; `openDashHelp`:893 /
`_DASH_HELP`:811 / `_maybeFireDashHelp`:927 / `#helpModal`:554 / `.dash-pane-intro` in
`dashboard/templates/dashboard.html`; `#helpModal`:872 in `templates/index.html`;
`.help-info`:891 / `.has-help-icon`:884 in `static/style.css`). Gate: `ruff` ✓ · `mypy` ✓ ·
`pytest` **1212/1212** (docs-only — no `.py` touched).

## 2026-06-16 — first self-documenting loop run: v1.0.7 band (`feat/self-documenting-wiki`)

**Mode: diff** (`7d8f427` → `a008f86`) — **the inaugural `/wiki-self-update` run.** This is
the loop ([`../dev/self-documenting-loop-design.md`](../dev/self-documenting-loop-design.md))
executed end-to-end for the first time: orchestrator surfaces cost → Haiku `wiki-scribe`
synthesis → separate Haiku `wiki-grounding-auditor` (author≠auditor) → deterministic
`wiki-lint` → checkpoint advance → this log. (The two model-pinned subagents are not yet
registered in-session — they load on a Claude Code reload — so this run reproduced them as
Haiku-pinned agent invocations against the committed `agents/wiki-scribe.md` /
`agents/wiki-grounding-auditor.md` definitions; the registered path is byte-identical and
verifies on reload.)

**Scope (cost surfaced before spend).** 47 changed sources in window (excl. `docs/wiki/` +
`docs/dev/reviews/`) — the v1.0.7-to-date band: Sprint 7.1 plugin activation, 7.2 governance
extraction, 7.3 design + this branch's loop infra. **Per D5 the wiki references-not-duplicates
the canonical/contract docs** (`AGENTS.md`, `CLAUDE.md`, `vision.md`, `docs/governance/`,
`CONTRIBUTING.md`, `SECURITY.md`, `docs/system-model.md`, …) → almost none map to a page. The
discipline holding is the headline result: **47 changed sources → 1 affected page.** Notably,
the 7.1 commands/agents move (`.claude-plugin/commands/` → `commands/`) drifted only
`docs/system-model.md` (fixed on 7.1) — **no wiki page restated the old location** (the lone
`.claude-plugin` cite, in [`pages/route-surface.md`](pages/route-surface.md), is the unchanged
`route-security-lint.sh` hook).

**Page changed (1).** [`pages/governance-extraction.md`](pages/governance-extraction.md) — it
described the extraction as *"planned… build a separate, later, gated branch"* with **three
open sub-decisions**, but Sprint 7.2 LANDED it. Updated: status → **design settled + build
LANDED at `docs/governance/` (7.2)**; the three sub-decisions → **resolved** (home =
`docs/governance/`; per-doc boundaries codified in `charter.md`'s citation map; `AGENTS.md`
shape = critical-rules-inline-with-pointer, F-gov-05); the governance `RELEASE_ARC §Phase 4.5`
cites **re-anchored → §Phase 4.7** (governance moved there 2026-06-12); added
`charter.md`/`enforcement.md`/`metrics.md` as cited sources. The crux description is preserved.
[`index.md`](index.md) one-liner reconciled ("the planned…" → "LANDED Sprint 7.2"). No
`[[backlink]]` topology change.

**Auditor catch-rate (tuning signal, not a gate).** The independent auditor pass returned
**SUPPORTED 14 / DRIFTED 3 / UNSUPPORTED 0** — it caught **3 fragile bare-line-number cites**
the scribe introduced (`RELEASE_ARC … line 689-690`, `AGENTS.md lines 19-28`, `RELEASE_ARC …
lines 693-694`) and suggested stable section/decision anchors; the orchestrator applied all
three re-anchors (SCHEMA prefers a symbol/anchor over a bare line number). Catch-rate this run
= 3 drift items caught on the 1 audited page; author≠auditor earned its keep on run #1.

**WATCH (surfaced, not auto-edited — human decision).** Two phrasings reference `raw/` as
"introduced by [the] governance-extraction [branch]" ([`pages/llm-wiki-design.md`](pages/llm-wiki-design.md)
line 68 + the `governance-extraction` Related gloss), but 7.2 landed `docs/governance/`
**without** introducing `raw/` (`docs/wiki/raw/` still does not exist; raw/ remains future).
The auditor read these as forward-looking-and-still-true; left as-is for a human call rather
than silently rewritten. Also noted: [`pages/engineering-workstreams.md`](pages/engineering-workstreams.md)
"active — landing across v1.0.6" for WS-4 is now nearly "landed" (minor, pre-existing, §4.5 is
WS-4's correct home). Neither is a release blocker.

**`.last_ingest_sha` advanced `7d8f427` → `a008f86d03e67570272641864378ff846ed6cf46`**
(= HEAD at the loop run; the subsequent wiki-refresh commit touches only `docs/wiki/`, which
the loop excludes, so no drift is introduced).

**Loop invariant held: this run produced a reviewable diff — it did NOT auto-commit.** The
human reviewed the diff and committed it. Lint: PASS (no ERROR) — the changed page's 12
relative links + 5 `[[backlinks]]` all resolve; `index.md` ↔ `pages/` agree; no bare-line
cites remain. Gate: `ruff` ✓ · `mypy` ✓ (162 files) · `pytest` (docs-only — no `.py` touched).

## 2026-06-20 — diff refresh: consolidated v1.0.7 pre-tag (`chore/version-bump-v1.0.7`)

**Mode:** diff (`a008f86…` → `3561657` = the version-bump branch's non-wiki tip). The 52-commit
v1.0.7 feature band (Sprints 7.4–7.8d): the `recall/` Memory substrate, the doc-grounded
assistant / "avatar" (`blueprints/assistant.py`, `static/assistant.js`), the S3 vector tier,
and the citation-format work. **Per D5 the wiki references-not-duplicates** — and the new
subsystems (`recall/`, `blueprints/`, `static/assistant.js`) are cited by **zero** pages, so
they map to no existing page. **Owner-scoped a BOUNDED pre-tag refresh:** the route-surface /
module-map / new-subsystem how-to documentation is deferred to its already-scheduled homes —
**8.6 `/wiki-ingest`** for the post-blueprint-split `app.py` cites + **8.6a
`docs/assistant-wiki-coverage`** for the assistant how-to content — because the 8.3 blueprint
split will move every route and stale any `path:line` cites authored now.

**Pages changed (4)** — all durable, `analyzer.py`/concept-keyed (untouched by the route refactor):
- [`pages/engineering-workstreams.md`](pages/engineering-workstreams.md) +
  [`pages/llm-wiki-design.md`](pages/llm-wiki-design.md) — corrected the now-stale framing of the
  doc-grounded assistant as **"post-v1.1.0"**: it **shipped in v1.0.7** (Sprints 7.5–7.8d;
  `blueprints/assistant.py`, `analyzer.py:avatar_answer_streaming`). The convergence insight is preserved.
- [`pages/llm-call-catalog.md`](pages/llm-call-catalog.md) — added the missing **`avatar_answer`**
  Haiku call kind (the doc-grounded assistant, over a `recall.Context`; `analyzer.py:1611` /
  `:1648-1655`).
- [`pages/prompt-version-discipline.md`](pages/prompt-version-discipline.md) — new section
  documenting **`AVATAR_PROMPT_VERSION`** (`analyzer.py:290`) as the second, separately-bumped
  prompt-version constant.

**Auditor catch-rate (tuning signal, not a gate).** Independent per-page audits (author≠auditor):
3 pages CLEAN (SUPPORTED 3 / 7 / 37); the prompt-version-discipline page returned **needs
attention — 1 UNSUPPORTED**: the scribe claimed the avatar's `avatar_answer` telemetry "carries
`AVATAR_PROMPT_VERSION`", but `effective_prompt_version()` (`analyzer.py:334-346`) stamps
`PROMPT_VERSION` on every funnelled call (`analyzer.py:1072`) with **no** avatar branch. The
orchestrator corrected both that page and the `llm-call-catalog` row to state accurately that
`AVATAR_PROMPT_VERSION` is a **source-level discipline marker, not a telemetry field** (its job
is to record the avatar-prompt revision in source *without* bumping `PROMPT_VERSION`, keeping the
résumé join key stable). Catch-rate this run = **1 UNSUPPORTED caught / 4 audited pages.**

**WATCH (surfaced, not auto-edited — deferred to 8.6 `/wiki-ingest`).** The auditor noted
[`pages/engineering-workstreams.md`](pages/engineering-workstreams.md) line 16 still cites the
pre-PX-10 `6,290-LOC / 75-route` `app.py` size; the current figure is `8,251-LOC / 93-route`
(corrected in CHANGELOG / RELEASE_ARC at v1.0.6). Left as-is: the 8.3 blueprint split changes the
LOC/route counts again, so the durable refresh belongs to the scheduled 8.6 `/wiki-ingest`, not
this bounded pre-tag pass. (The prior run's two WATCH items — the `raw/` phrasing + WS-4
"active→landed" — remain open, same rationale.)

**`.last_ingest_sha` advanced `a008f86d03e67570272641864378ff846ed6cf46` →
`35616579b866568042434f01401d366c477d6fac`** (= the version-bump branch's non-wiki tip — the
ledger/CHANGELOG/version-bump commit plus the flaky-gate-note commit; the subsequent
wiki-refresh commit touches only `docs/wiki/`, which the loop excludes, so `/wiki-lint` stays
clean at the tag).

**`/wiki-lint`: PASS — 0 ERROR, 0 staleness WARN** (`.last_ingest_sha` == non-wiki tip; the 4
changed pages' `[[backlinks]]` + `path:line` cites all resolve; `index.md` ↔ `pages/` agree; the
only `[[backlink]]`/`[[links]]` "dangles" are literal syntax mentions in `SCHEMA.md` / `log.md`).
**Gate:** `ruff` ✓ · `mypy` ✓ (190 files) · `pytest` 1311 passed + the 1 known intermittent
UX-tier flake (`test_positioning_pin_preserves_title_pin`, passes clean isolated — docs-only
branch, not code-caused). **Loop invariant held: reviewable diff, no auto-commit.**

## 2026-06-25 — content pass: assistant how-to coverage (`docs/assistant-wiki-coverage`)

**Mode: hand-authored content pass — NOT a code ingest / diff pass** (Sprint 8.6a). The
second authoring INTO the `audience: user` section (after the 2026-06-14 Sprint-6.5 education
pass), filling the doc-grounded assistant's "woefully uninformed" coverage gap: only the 6
Sprint-6.5 `user`-tier pages existed, and the avatar gates retrieval **strictly by audience**
(`blueprints/assistant.py` `Scope` — a `user`-scoped turn reaches only `audience: user`
pages), so the how-to questions below hit "I don't have that in my docs." Like the 2026-06-09
and 2026-06-14 content passes, this is a *content* pass: it does **not** advance
`.last_ingest_sha` (that checkpoint tracks the last **code** ingest, per [`SCHEMA.md`](SCHEMA.md)
"Source model").

**Pages created (7, `audience: user`):** [`downloading-your-documents`](pages/downloading-your-documents.md),
[`editing-and-refining`](pages/editing-and-refining.md), [`cover-letters`](pages/cover-letters.md),
[`managing-users`](pages/managing-users.md), [`importing-your-experience`](pages/importing-your-experience.md),
[`troubleshooting`](pages/troubleshooting.md), [`using-the-assistant`](pages/using-the-assistant.md)
(the owner-chosen **all-7-topics** scope — dedicated deep-dive pages even for the 3 topics the
wizard/corpus pages already mentioned briefly; those existing pages gained reciprocal
`[[backlinks]]`, not rewrites). Each grounds in the shipped UI (`templates/index.html` ids +
`static/app.js` / `static/assistant.js` functions) and the deterministic/LLM backend
(`blueprints/generation.py`, `blueprints/users.py`, `blueprints/corpus/curation.py`,
`blueprints/assistant.py`, `analyzer.py`, `web_infra/clients.py`, `pdf_render.py`); the
no-fabrication promise defers to [`overview.md`](overview.md) (D5).

**Wiki meta updated.** [`index.md`](index.md) gained the 7 pages under "User-facing education"
(an 8.6a sub-note); `[[backlinks]]` reconciled bidirectionally — the hub
[`using-sartor`](pages/using-sartor.md) "The guides" now lists all 11 guides, and
[`tailoring-a-resume`](pages/tailoring-a-resume.md) Step 6 + [`career-corpus`](pages/career-corpus.md)
"Building it" splice the new how-to backlinks. No `pages/` page carries a per-page source-SHA
marker (`SCHEMA.md` stamps only the audience tag), so only the content changed.

**`.last_ingest_sha` deliberately LEFT at `35616579b866568042434f01401d366c477d6fac`** (the
v1.0.7 pre-tag code checkpoint). The branch changes **no code**, so no dev-tier page drifts;
the consolidated `/wiki-ingest` code-keyed re-anchor (the post-blueprint-split
`app.py`→`blueprints/` route cites) stays the scheduled 8.6 / later pass, not this content
pass.

**Authoring + verification.** Authored with the established pattern (the 2026-06-13 cold
ingest): one author per page, then a **separate** adversarial grounding auditor per page
(author ≠ auditor; the `/wiki-audit` discipline, reproduced as 7 read-only
`wiki-grounding-auditor` agents). **6 pages CLEAN; 1 DRIFTED cite caught + re-anchored** —
[`importing-your-experience`](pages/importing-your-experience.md) cited
`analyzer.extract_experiences`, but the function lives at `onboarding.extract_experiences`
(imported by `blueprints/corpus/curation.py:ingest_resume_to_corpus`); the "deterministic
ingest" wording was also corrected (the ingest delegates a Haiku extraction). The
highest-risk page ([`troubleshooting`](pages/troubleshooting.md)) was bounded to **verified**
failure modes only — Chromium-for-PDF (`pdf_render.py` + [`../install.md`](../install.md)),
the API-key/`.api_key` lookup (`web_infra/clients.py:_get_client`), and the warn-only
date-check note (`blueprints/generation.py:_check_date_grounding`); the unverified
"grounding-abort discards work" idea was **dropped** (the date check is warn-only, never
blocks the generate flow).

**`/wiki-lint`: PASS — 0 ERROR.** 36 `pages/` ↔ `index.md` agree both ways (the 7 new pages
listed); every `[[backlink]]` resolves to an existing slug; no orphans (every new page has an
inbound link from the `using-sartor` hub); `.last_ingest_sha` unchanged (content pass — no
staleness regression). **Gate:** `ruff` ✓ · `mypy` ✓ (228 files); the full UX `pytest` suite
was not re-run for this docs-only branch (owner direction) — no `.py` touched, and
`tests/test_wiki_source.py` is `tmp_path`-only (the real pages don't affect it); the directly
relevant `test_wiki_source` + `test_recall` (28) ran green. Per the
[`../../CHANGELOG.md`](../../CHANGELOG.md) scope rule, this content pass is recorded here (the
wiki's own changelog), not in CHANGELOG.

## 2026-07-10 — diff refresh: the v1.0.9 code-keyed catch-up (`docs/wiki-v109-refresh`)

**Mode: diff** (`3561657` → `e785e53`) — the big deferred **code-keyed** refresh the 2026-06-20
and 2026-06-25 passes parked (both left `.last_ingest_sha` at the v1.0.7 tip precisely so this
branch would pick up the blueprint split). 244 commits / ~341 non-doc source files in window:
the whole **`app.py`→`blueprints/` decomposition** (Sprint 8.3a–h — `app.py` is now a zero-route
factory; the `_safe_username`/`_within` gate + SSE/request helpers moved to the new leaf
[`web_infra/`](../../web_infra/) package; new [`ui_pages/`](../../ui_pages/) POM), the
**compose-frozen-composition** UX re-architecture (deterministic `_frozen_composition` assembly
+ the `draft_*` Compose calls), kit-adoption (mypy `--strict` §6 exit), and packaging.

**Method (parallelized loop).** Six **Sonnet** `wiki-scribe` lanes (worktree-isolated, one per
domain batch), each grounding against source at HEAD `e785e53` — Sonnet, not the default Haiku,
because a 244-commit structural refresh is reasoning-heavy, not a steady-state increment. Per-page
**Haiku** `wiki-grounding-auditor` pass (author≠auditor). **Per D5 the wiki
references-not-duplicates** the canonical/contract docs, so the 341 changed sources map to **29
changed pages** (of 36; `prompt-version-discipline` + 6 others verified CLEAN, no edit). The
dominant re-anchor: every `app.py:<route/helper>` cite → its `blueprints/**` /
`web_infra/security.py` home; route count `93` → **117**.

**Auditor catch-rate (tuning signal, not a gate).** Tooling note: the first audit round used a
`git show`-based prompt the read-only (no-Bash) auditor couldn't run, so it silently read the
**pre-scribe** pages from the main checkout and re-flagged already-fixed drift — invalid. The
pages were integrated onto the review branch and **re-audited against the working tree** (correct
source-of-truth). The valid re-audit over all 29 pages found **5 real drift points**, all
re-anchored centrally: `generator.py:_write_docx` → `_write_docx_from_json_resume`
(document-rendering ×2, code-module-map ×1); `_HELP_SEEN_PREFIX` → `CB_HELP_SEEN_PREFIX`
(frontend-wizard, per `static/help-modal.js`); and a cross-page **"three Compose drafting calls"**
collision (`llm-call-catalog` groups the three `draft_*` calls by explicit Sonnet model;
`generation-and-grounding` means the D5 `prior_clarifications` set — the latter reworded to scope
by that property). The remaining ~24 pages: CLEAN on first synthesis.

**Prior WATCH items closed.** The long-standing `raw/` phrasing (`SCHEMA.md` §"raw/ constitutional
layer" + two pages) is corrected — the Governance-extraction branch **rejected** `raw/` in favor
of `docs/governance/`, so `raw/` stays unbuilt (carried as WATCH since the 2026-06-16 + 2026-06-20
runs). `engineering-workstreams` WS-1 "design-pending" → **SHIPPED**; the stale `6,290-LOC /
75-route` `app.py` figure retired (now the zero-route factory).

**`.last_ingest_sha` advanced `35616579…` → `e785e539df0340f57ba5d5e0d7663b933118b3f1`** (HEAD; the
wiki-refresh commits touch only `docs/wiki/`, which the loop excludes).

**`/wiki-lint`: PASS — 0 ERROR / 0 WARN.** Staleness 0 (checkpoint == code tip); all `[[backlinks]]`
resolve; 36 `pages/` ↔ `index.md` agree both ways; all root-relative `path` cites resolve; no
orphans. **Loop invariant held: reviewable diff, no auto-commit** — the human reviews + commits.
Docs-only branch (no `.py` touched); recorded here (the wiki's changelog), not in CHANGELOG.
## 2026-07-10 — content pass: recruiter Pipeline-tab coverage, closes F-17 (`docs/wiki-content-pass`)

**Mode: hand-authored content pass — NOT a code ingest / diff pass** (v1.0.9 docs epic,
[`../dev/RELEASE_ARC.md`](../dev/RELEASE_ARC.md) §Phase 4.9, branch #3). Closes the
Carry-forward-ledger F-17 gap: `feat/ux-w2-recruiter` (2026-07-07) shipped the recruiter-tier
**Pipeline** tab, but no `audience: user` page described it, so the doc-grounded assistant's
`user`-scoped access plane had nothing to cite and refused Pipeline questions. Like the prior
content passes, `.last_ingest_sha` is **deliberately left unchanged** — no code changed.

**Page created (1, `audience: user`):** [`pages/recruiter-pipeline-tab.md`](pages/recruiter-pipeline-tab.md)
— what the Pipeline board is, who it's for, and how to use it. Grounded against the live app:
`templates/index.html` `#tab-pipeline`/`#pipelineBoard`, `static/app.js`
(`refreshPipeline`/`_renderPipelineBoard`/`_renderPipelineRow`), and the backing
`GET /api/candidates/roster` route (`blueprints/users.py:candidate_roster`). Explicitly
disambiguated from the unrelated `audience: dev` [`pages/pipeline-stages.md`](pages/pipeline-stages.md)
(the internal analyze→clarify→compose→generate→iterate résumé-generation sequence) — a
different "pipeline" entirely; that page was **not** touched.

**Wiki meta updated.** [`index.md`](index.md) gained the new page under a short "Wave 2
recruiter tier" note; `[[backlinks]]` reconciled bidirectionally — [`using-sartor`](pages/using-sartor.md)
"The guides" and [`managing-users`](pages/managing-users.md) "Everyone's data stays separate"
now each link to `recruiter-pipeline-tab`, which links back to both plus
[`tailoring-a-resume`](pages/tailoring-a-resume.md) (which gained a reciprocal pointer too).
[`overview.md`](overview.md) and [`llms.txt`](../../llms.txt) were reviewed and found current —
no edit needed (both describe the system at the wiki/system altitude, not per-feature detail).

**Authoring + verification.** Single-author content pass (no separate grounding-auditor
subagent run this session — every cite was verified directly against the live source files
listed above during authoring, matching the bar the auditor role checks for). `/wiki-lint`-style
manual check: the new page's 3 `[[backlinks]]` all resolve to existing slugs; `index.md` ↔
`pages/` agree; no orphan (inbound link from the `using-sartor` hub). **Gate:** `ruff` ✓ ·
`ruff format --check` ✓ · `mypy` ✓ · `pytest -m "not ux and not slow"` ✓ (docs-only — no `.py`
touched). Per the [`../../CHANGELOG.md`](../../CHANGELOG.md) scope rule this content pass is
recorded here; a CHANGELOG [Unreleased] line was also added (conductor scope directive) since
the branch additionally closes a Carry-forward-ledger row in
[`../dev/RELEASE_CHECKLIST.md`](../dev/RELEASE_CHECKLIST.md).

## 2026-07-10 — diff refresh: v1.0.9 pre-merge bounded catch-up (`chore/wiki-refresh-v109`)

**Mode: BOUNDED diff refresh** (`e785e539` → `c8899fd`) — NOT a full re-ingest. The
pull-in train (docs epic + mypy tooling slice + spectree OpenAPI Layer B) pushed the
`scripts/wiki_freshness.py` drift gate past its threshold; owner directed a genuine
synthesis pass over the new surface, scoped to two items (not the whole 41-file diff,
most of which is canonical living docs the wiki references-not-duplicates per D5, or
the docs/diagrams-a11y + docs-site/Fumadocs work already reconciled by the prior
`docs/wiki-v109-refresh` pass and out of scope here as an L3 projection).

**Scope item 1 — spectree OpenAPI "Layer B."** [`web_infra/openapi.py`](../../web_infra/openapi.py)
(the shared `spec` `SpecTree` instance + `RootModel`/permissive-base response
models, `mode="strict"`), five read-only `GET` routes now carrying
`@spec.validate(resp=..., skip_validation=True)` across
[`blueprints/users.py`](../../blueprints/users.py) (`list_users`, `get_config`),
[`blueprints/corpus/experiences.py`](../../blueprints/corpus/experiences.py)
(`list_experiences`), and [`blueprints/applications.py`](../../blueprints/applications.py)
(`list_applications`, `get_application`); the deterministic generator
[`scripts/generate_openapi_spec.py`](../../scripts/generate_openapi_spec.py); and the
`docs-deploy.yml` CI step wiring it into the Fumadocs build (the Fumadocs render itself,
and everything under `docs-site/`, is an L3 projection — out of wiki scope per
[`SCHEMA.md`](SCHEMA.md)).

**Scope item 2 — mypy `--strict` tooling slice.** `scripts/`, `evals/`, and
`db/migrations/versions/` brought to full `--strict` (72 measured errors fixed,
zero behavior change), narrowing the Decision-7 exempt set to `tests/` only
([`docs/dev/kit-adoption-design.md`](../dev/kit-adoption-design.md) §6 amendment;
[`tests/test_mypy_strict_roster_gate.py`](../../tests/test_mypy_strict_roster_gate.py)
updated in lockstep).

**Pages created (1, `audience: dev`):** [`pages/openapi-api-reference.md`](pages/openapi-api-reference.md)
— no existing page owned this concept (a repo-wide grep for `docs-site|spectree|openapi|fumadocs`
across `docs/wiki/` returned nothing before this pass), so a dedicated page was warranted per
[`SCHEMA.md`](SCHEMA.md)'s "one concept per page" rather than folding a multi-file, CI-spanning
concern into [[route-surface]].

**Pages changed (4, all `audience: dev`).**
- [`pages/route-surface.md`](pages/route-surface.md) — added an "OpenAPI spec emission on
  five GET routes (spectree Layer B)" section naming the five decorated routes and pointing to
  the new page; added a `[[openapi-api-reference]]` backlink.
- [`pages/code-module-map.md`](pages/code-module-map.md) — added `openapi.py` to the
  `web_infra/` leaf-module row + a `[[openapi-api-reference]]` backlink.
- [`pages/engineering-workstreams.md`](pages/engineering-workstreams.md) — WS-2 status:
  the Decision-7 exempt set (previously stated as `tests/`/`evals/`/`scripts/`/
  `db/migrations/versions`) is now **`tests/` only**; recorded the 72-error tooling-slice
  fix and the roster-gate's matching narrowing.
- [`pages/consistency-tracks-enforcement.md`](pages/consistency-tracks-enforcement.md) —
  **Related-section backlink only, no content change** (its content stays pinned to the
  2026-06-07 excellence-walk source per its own grounding note): added
  `[[openapi-api-reference]]` as a reciprocal bidirectional link, since the new page cites
  it as a later instance of the same "consistency tracks enforcement" pattern
  (`mode="strict"` + the 5-path self-check).

**A closer look considered, then declined: `pages/deterministic-llm-boundary.md`.** That
page's scope is explicitly the eight modules AGENTS.md names as the P1 boundary (verified
unchanged by this diff — the only AGENTS.md edit in range retargets a diagram-location
sentence, unrelated). `web_infra/openapi.py` is deterministic by its own docstring but is a
`web_infra/` leaf module, not one of those eight — noted explicitly on the new page instead
of stretching this page's fixed module list `[synthesis]`. The new page links to
`deterministic-llm-boundary` one-way (to state the distinction), deliberately **without** a
reciprocal backlink — adding one there would misrepresent that page's fixed, AGENTS.md-anchored
scope as having grown to include a `web_infra/` module it explicitly does not cover.
The mypy-slice note was also considered for
[`pages/consistency-tracks-enforcement.md`](pages/consistency-tracks-enforcement.md) directly
(beyond the backlink above), but that page's content is pinned to the 2026-06-07
excellence-walk source and its own grounding note says a later audit should re-read that
source, not re-grep live code — WS-2 in `engineering-workstreams.md` (which already tracks
the `--strict` ratchet's live status) is the precise, established home for that fact instead.

**Cite re-anchoring.** None needed on the touched pages: `route-surface.md` and
`code-module-map.md` cite `docs/architecture.md` by section anchor (`§Module map`,
`§"System overview"`), not line number, and those sections were not renumbered;
`engineering-workstreams.md`'s `kit-adoption-design.md` §6 cite is unchanged (the tooling
amendment landed as a new blockquote under the existing §6, not a renumber). No page in
this pass cites `docs/system-model.md`, `docs/dev/memory-architecture.md`, or
`docs/dev/documentation-architecture.md` by line number.

**`.last_ingest_sha` advanced `e785e539df0340f57ba5d5e0d7663b933118b3f1` →
`c8899fdeaf84394cf3b7528b166a58e41731eb9f`** (HEAD at this branch's base — the
spectree-fumadocs-render tip the v1.0.9 pull-in train carries forward).

**Verification.** `python scripts/wiki_freshness.py` → OK (drift now under threshold).
`ruff check .` ✓ · `ruff format --check .` ✓ · `mypy .` ✓ ·
`pytest -m "not ux and not slow"` ✓, including
[`tests/test_wiki_freshness_gate.py`](../../tests/test_wiki_freshness_gate.py) — green now
that the checkpoint is advanced (the one test expected to flip). `index.md` ↔ `pages/`
agree (38 pages); the new page's 4 `[[backlinks]]` and the 3 reciprocal backlinks added on
`route-surface`/`code-module-map`/`consistency-tracks-enforcement` all resolve to existing
slugs; no orphan (inbound links from `route-surface` and `code-module-map`, both
hub-adjacent). Single-author pass, no separate grounding-auditor subagent run this session
— every cite was verified directly against the source files at this branch's HEAD during
authoring; a follow-on grounding audit is expected to run separately per the owner's stated
plan.

---

## 2026-07-13 — `chore/release-governance` — diff pass (`/wiki-self-update`, `--cap 35`)

**Window:** `c8899fd` → `9f3c800` (82 changed sources, excluding `docs/wiki/` and the
review archive). **Mode:** diff.

**Why it was this big.** The freshness gate hit its 75-file block threshold (77) and
failed the `quality` job on PR #20 — a real gate doing its job. The drift was **not**
from the branch that tripped it: the v1.1.0 debt-burn train (7 lanes) merged without a
wiki refresh, so ~10 branches' worth of change accumulated into one pass (`static/app.js`
+419/−145, `static/style.css` +207/−48, `config.py` +98/−29, plus `blueprints/`,
`db/models.py`, `evals/`). The loop is designed to run at **branch close-out**, in small
batches; the lesson recorded here is that skipping the checkpoint, not the cadence, is
what produced a 33-page pass. Owner authorized the spend at `--cap 35`.

**Pages assessed:** 33 (every page citing a changed source, after excluding the
contract/governance docs the wiki references but never duplicates, per D5).
**Pages changed:** 18. **Verified already-current, no edit:** 15 — the scribes were
explicitly permitted to return "no change needed", and did.

**Audit (author ≠ auditor — every changed page audited by a different context):**
18 pages audited, **3 defects caught and fixed by the orchestrator**:
- `frontend-wizard` — **UNSUPPORTED**: claimed the Pipeline tab is opened by its card
  handlers. The cards do the opposite — they switch to **Tailor** on the selected
  candidate's applications (`static/app.js:_renderPipelineRow`). Rewritten.
- `diagnostics-console` — **DRIFTED**: said the run-lock covers "four paid-run buttons";
  `LOCK_BTN_IDS` holds **five** (the collate-fixture button is in the lock too). Corrected.
- `career-corpus` — **DRIFTED**: a bare line-range cite (`static/app.js:3960–3966`) pointed
  at the fetch handler, not the render. Re-anchored to the symbol
  (`_renderDeniedSkillRow`), which is what SCHEMA asks for anyway.

**Auditor catch-rate:** 3 / 18 changed pages (17%). One of the three was a genuine
false claim about behavior, not a stale pointer — the case where author≠auditor pays.

**Deterministic gate:** 0 broken source links, 0 unresolved `[[backlinks]]`, all changed
pages present in `index.md`.

**Checkpoint:** `.last_ingest_sha` advanced `c8899fd` → `9f3c800`.

---

## 2026-07-18 — `refactor/css-cascade-collapse` — diff pass (`/wiki-self-update`, default `--cap 8`)

**Window:** `9f3c800` → `248703b` (76 changed sources, excluding `docs/wiki/` and the
review archive). **Mode:** diff.

**Why it ran, and why the pass was tiny anyway.** The freshness gate hit its 75-file
block threshold (76) and would have blocked this branch's merge. As in the `9f3c800`
pass before it, the drift was **not** from the branch that tripped it — the count went
70 → 76 during the *previous* branch's merge (`542ef02` → `248703b`), before this branch
existed; this branch's own diff is one CSS file. But unlike that pass, the scope
resolved to **one page**, because the file *count* and the wiki *work* turned out to be
almost unrelated here.

**Scope was measured deterministically before spending, not estimated.** A pure
git+regex pass extracted every `path:symbol` / `path:line` cite in the wiki and checked
it against the diff: **316 cites across 38 pages, 86 of them resolving into a changed
file, and all 86 still valid at HEAD** — i.e. **zero cite drift**. The single unit of
real work was a *coverage gap*, not a stale pointer: `hardening.py:write_context_atomic`
and `hardening.py:context_transaction` both existed in code and appeared in **zero**
pages, on a page (`context-set-contract`) whose own subject is that contract.

**Calibration observation (worth carrying).** Of the 76 counted files, the bulk are
handoffs, diagnosis dossiers, and `docs/dev/ledger/*.jsonl` — artifacts D5 says the wiki
must never duplicate, so they are structurally incapable of producing wiki work. The
gate therefore fired on volume while actual staleness was nil. This is a concrete data
point for the already-tracked "wiki gate is mis-tuned (cheap-vague detect, expensive-blind
correct)" concern: a threshold counting files that can never cause drift will keep
firing on process-doc churn. Excluding `docs/dev/handoffs/`, `docs/dev/diagnosis/`, and
`docs/dev/ledger/` from the count would be the obvious first tuning — **not done here**
(changing an enforcement threshold is its own decision, not a side effect of a wiki pass).

**Pages assessed:** 38 scanned by cite-check; 1 affected. **Pages changed:** 1 —
`context-set-contract` (new paragraph in "Persistence and the iteration chain": atomic
writes closing torn reads, and the `context_transaction` read-modify-write closing lost
updates, with the LLM call held outside the lock). `consistency-tracks-enforcement` was
**deliberately not** updated for the new C-7/C-8/C-9 enforcement hooks — it is a thesis
page, and the hook inventory is canonical in `AGENTS.md`/`CLAUDE.md`/`docs/governance/`
(D5, referenced not duplicated); flagged to the owner rather than silently decided.

**Audit (author ≠ auditor):** 1 page audited, 10 claims verified against `hardening.py`
at HEAD. **0 DRIFTED, 0 UNSUPPORTED** — every cite and behavioral claim quote-matched to
source. **1 metadata defect caught and fixed by the orchestrator:** the lone `[synthesis]`
tag sat on a claim that is stated almost verbatim in the `context_transaction` docstring
(`hardening.py:1524-1525`), so the tag was removed — the auditor's finding was itself
re-verified against source before acting, since removing a tag is the riskier direction
of error (it would present an inference as grounded).

**Auditor catch-rate:** **0 / 1** by the logged definition (DRIFTED + UNSUPPORTED per page
audited) — the one catch was a tagging error, which that metric does not count. Recorded
honestly rather than inflated to 1/1: a scribe that grounds every claim correctly and
only over-tags is the *good* failure mode.

**Deterministic gate:** 0 ERRORs — 38/38 pages present in `index.md`, all `[[backlinks]]`
resolve, all relative links resolve, 0 orphans.

**Checkpoint:** `.last_ingest_sha` advanced `9f3c800` → `248703b`.

## 2026-07-20 — `feat/diagnostics-run-cancel` — diff pass (`/wiki-self-update`, default `--cap 8`)

**Mode: diff pass**, `248703b` → `b87ab19` — 77 files changed, spanning several merged
branches accumulated since the last ingest (`chore/scrub-local-eval-paths`,
`chore/config-drift-batch`, `chore/hook-dispatcher`, `fix/context-write-lost-update-gap`,
and this branch's own run-cancel work), not just this branch. Triggered by the CI
`test_this_repos_wiki_is_fresh_enough_to_merge` gate crossing the 75-file block
threshold on PR #35.

**Scope triage (before spending):** a naive file-level scan (any page citing any changed
file) surfaced ~20 candidate pages — well over the default cap. A precision pass (reading
each candidate page's actual claim against the real diff content, not just filename
overlap) narrowed this to **4 genuinely affected pages**, well under cap; no `--cap` raise
needed. 16 candidates were checked and ruled out — files that changed for reasons
unrelated to what the citing page actually claims (e.g. `db/models.py`'s only change was
removing a stray absolute local-machine path from a comment; `static/style.css`'s 128-line
net deletion was PX-51's duplicate-selector cascade collapse, zero hits on the specific
classes `frontend-wizard` cites; `route-surface.md` was already current on the
hook-dispatcher migration).

**Pages changed (4):**
- `diagnostics-console` — new "Run cancellation (disconnect-as-cancel)" subsection: the
  `_HEARTBEAT_INTERVAL_S` timeout-poll + `GeneratorExit` mechanism across all 4 SSE
  routes, the per-request `cancel_check` threading, and why it's disconnect-based rather
  than a literal second route (single-threaded `app.run()`). The page previously covered
  these same 4 routes and the run-lock in detail but said nothing about cancellation — a
  real coverage gap, not just drift.
- `iteration-audit-chain` — corrected a now-false claim: `save_edits` no longer "rewrites
  that same file in place," it applies a delta via `context_transaction` (the
  `fix/context-write-lost-update-gap` rewrite, landed before this branch).
- `eval-harness` — documented the new `cancel_check` param on `run_suite` and
  `run_pipeline_over_jd_texts`, parallel to the existing `progress` param coverage.
- `context-set-contract` — `context_transaction`'s site count widened from 12 to 17 (5
  more sites converted); cited both diagnosis dossiers as evidence.

**16-page citation-drift check (explicitly requested):** re-verified whether any of the
16 ruled-out pages' citations had merely drifted in line number even though content was
unaffected. First pass over-reported drift (~30 apparent hits) — a grep bug misread its
own `-n` line-number prefix as a cited target line. Re-run with a pattern matching only
genuine `path:N` citations in the source text found exactly 2 real numeric citations in
the whole 16-page set (`pyproject.toml:81`, `:92` in `non-dependency-downloads.md`), both
confirmed still accurate (the `pyproject.toml` edit was a same-line comment fix, no
line-count shift). Every other citation across these 16 pages links at file/symbol
granularity, which cannot drift from an unrelated line moving. **Net: zero drift, zero
edits needed** on the 16 — confirmed, not assumed.

**Audit (author ≠ auditor):** all 4 changed pages reviewed by a second pass against
source at HEAD before being accepted; no fabrication beyond the named source files found.

**Deterministic gate:** 0 ERRORs — 38/38 pages present in `index.md`, all `[[backlinks]]`
resolve, all 85 unique cited repo paths exist, 0 orphans.

**Checkpoint:** `.last_ingest_sha` advanced `248703b` → `b87ab19`.

## 2026-07-24 — diff pass, `feat/context-structure-review-skill` (clears the 75-file
staleness threshold)

**Mode: diff pass**, `b87ab19` → `c79b916` (78 files changed — the gate's block
threshold is 75; this branch's own commit was what tipped the count over). Scoped down
from an initially-requested full cold pass after flagging the cost/scope tradeoff: with
38 existing pages already covering most of the codebase, a true whole-repo re-verify
was materially more expensive than what clearing the threshold required.

**File-list triage:** of the 78 changed files, the large majority were non-wiki
artifacts — 17 `docs/dev/ledger/*.jsonl` provenance records, ~17 `docs/dev/handoffs/*.md`
session handoffs, CI/workflow + dependency-bump config, and dev-process docs
(`RELEASE_ARC.md`, `RELEASE_CHECKLIST.md`, `kit-adoption-design.md`, `COMPOSE_REWRITE_DIAL.md`)
that the wiki doesn't track as concept pages. Four pages (`context-set-contract.md`,
`diagnostics-console.md`, `eval-harness.md`, `iteration-audit-chain.md`) were already
hand-updated in-diff by the branches that touched their underlying code (the
"`.last_ingest_sha` unchanged" convention this log already documents elsewhere) — trusted
as current, not re-verified from scratch.

**Real candidates checked, diffed against current wiki content:**
- `blueprints/diagnostics.py` (6-line diff, `%s`→`%r` log format only) — no drift, no
  edit.
- `static/app.js` / `static/style.css` (comment additions explaining already-documented
  race-free/cascade behavior, plus a CSS specificity fix) — matches existing
  understanding, no drift, no edit.
- `scripts/capture_screenshots.py` (new `--smoke` flag, 60-line diff) — dev-tooling, no
  existing or warranted dedicated page under this wiki's scope conventions.
- `docs/governance/charter.md` (98-line addition) + `docs/governance/enforcement.md`
  (small diff) — **real gap found**: the charter grew C-7…C-9, the full "Working model
  (W-1/W-2)" section, and a formal Amendment ceremony since the last ingest, none of
  which [[governance-extraction]] reflected.

**Page updated:**
- `governance-extraction` — added a "Working model (W-1/W-2) + amendment ceremony"
  section summarizing the landing (referencing `charter.md`, not restating its clauses,
  per this page's own D5 grounding rule) and the F-gov-03 citation-gap resolution
  `enforcement.md` records. Backlink to [[engineering-workstreams]] already existed
  bidirectionally — no new backlink wiring needed.

**No pages added** — this pass found one real content gap on an existing page, not new
concept territory.

**Checkpoint:** `.last_ingest_sha` advanced `b87ab19` → `c79b916`.

## 2026-07-24 — `/wiki-lint` (pre-merge gate, `feat/context-structure-review-skill`)

**Staleness:** 0 files changed since `.last_ingest_sha` — no ingest debt.

**Structural integrity:** 38/38 pages present in `index.md` (0 missing either
direction) · 0 dangling `[[backlinks]]` · 0 orphan pages (every page has at least one
inbound link) · 324 `path:line`/`path:SYMBOL` cites checked across 43 unique cited
paths, 0 broken (all resolve once checked against their actual subdirectory —
`static/`, `dashboard/templates/`, etc. — rather than assumed repo-root).

**Coverage gaps:** none newly identified this pass; scope was the diff-pass ingest
above, not a fresh full-repo coverage sweep.

**ERROR count: 0. WARN count: 0. Gate verdict: PASS.**

## 2026-07-27 — `/wiki-self-update` (diff pass, `test/fixture-scoping-rollout`)

**Mode: diff**, `c79b916` → `00c109a`. Triggered by the repo's own wiki-freshness
merge gate: this branch's 46-file PX-44 test-fixture-scoping rollout pushed the
cumulative changed-file count from 38 (on `main`, passing) to 83, past the 75-file
block threshold — not itself a content-drift finding, but the trigger for this pass.

**Sources read** (`git diff --name-status c79b916 HEAD`, excluding `docs/wiki/` and
`docs/dev/reviews/`): 83 files. The overwhelming majority (46 `tests/*.py` +
`tests/conftest.py`) are this branch's own DX-only test-fixture-mechanism changes,
covered by no wiki page and introducing no user-facing or architectural concept —
correctly out of scope per the wiki's own D5 rule (canonical/internal-mechanism docs
are referenced, not restated). Of the remainder, real product-code changes worth
checking against existing citations: `blueprints/corpus/curation.py` (merge-suggestions
pagination, ledger item 11), `onboarding/experience_match.py` (company-gate
short-circuit perf fix, ledger item 10), `static/app.js`/`static/style.css` (the same
merge-suggestions render-cap UI + a scroll-anchoring CSS fix, ledger item 2 round 7),
`scripts/bench_corpus_scale.py` (new dev-only benchmark script), `docs-site/source.config.ts`
(badge-fetch build-flake fix, ledger item 8).

**Affected-page determination:** checked each candidate against the pages that cite
its file (`career-corpus`, `corpus-data-model`, `importing-your-experience`,
`frontend-wizard`). None cite the SPECIFIC changed lines/functions at `path:line`
granularity — `importing-your-experience.md`'s merge-suggestions description is
prose-level UX behavior ("shows you a Possible duplicate roles section"), unaffected
by the added pagination params (an internal >1000-match scale fix, not a UX change);
the other three pages cite the changed files generically for unrelated sections.
`onboarding/experience_match.py` has zero existing wiki citations — an internal
scoring-algorithm optimization, not a new page-worthy concept.

**0 affected pages — no scribe/auditor spend.** Confirmed via `/wiki-lint`
(re-run this pass, see next entry) that this conclusion doesn't mask an existing
drift: 0 dangling backlinks, 0 broken `path:line` cites, 0 orphans, index/pages
agree exactly (38/38).

**No pages added or changed.**

**Checkpoint:** `.last_ingest_sha` advanced `c79b916` → `00c109a`.

## 2026-07-27 — `/wiki-lint` (pre-merge gate, `test/fixture-scoping-rollout`)

**Staleness:** 0 files changed since `.last_ingest_sha` (post-advance, this pass).

**Structural integrity:** 38/38 pages present in `index.md` (0 missing either
direction) · 0 dangling `[[backlinks]]` · 0 orphan pages (every page has at least one
inbound link) · all `path:line` cites (numeric-suffixed citations only, script-checked)
resolve to existing files.

**Coverage gaps:** none newly identified this pass; scope was the diff-pass ingest
above, not a fresh full-repo coverage sweep.

**ERROR count: 0. WARN count: 0. Gate verdict: PASS.**

---

## 2026-07-30 — /wiki-self-update (diff pass, `00c109a7…` → `65b0f88`)

**Branch:** `fix/ux-restore-scroll-y-resource-contention` (close-out checkpoint trigger — the
75-file freshness gate blocked the merge). **Window:** 75 changed source files across 5 merged
branches + this branch; owner authorized a one-run cap raise to 18 (affected-page union 15).

**Sources driving page work:** `static/app.js` (`_navGen` navigation guard, `switchTopTab`
smooth-scroll cancel, `wizardInit`/`_wizardRender` opts — item 29), `scripts/gate.py`
(`-n auto` non-UX tier, `work_items check` step), `dashboard/routes.py` (`judge_error`
exclusion), `blueprints/diagnostics.py` (run-cancel heartbeat), NEW `scripts/work_items.py`.

**Pages changed (3):** `frontend-wizard` (stale-landing guard + scroll-cancel subsection,
`{scroll:false}` opts; cites re-anchored), `code-module-map` (`gate.py` step list updated;
new `scripts/work_items.py` entry citing `docs/dev/work/SCHEMA.md` per D5),
`diagnostics-console` (SSE cancel line re-anchors; `judge_error` exclusion detail).
**Pages verified no-edit (12):** `using-sartor`, `route-surface`, `pipeline-stages`,
`tailoring-a-resume`, `career-corpus`, `managing-users`, `troubleshooting`, `cover-letters`,
`downloading-your-documents`, `editing-and-refining`, `importing-your-experience`,
`recruiter-pipeline-tab` — symbol-anchored cites or out-of-scope claims. No new page for the
work-item system (SCHEMA.md is authoritative; cite-don't-restate).

**Auditor catch-rate:** 1 catch / 3 pages audited (a `work_items.py:board` anchor naming a
subcommand, not a symbol — re-anchored to `render_board`). Orchestrator lint additionally
caught 6 cite-form errors (line numbers in link targets) in `frontend-wizard`, fixed
mechanically.

**/wiki-lint: ERROR 0 / WARN 0. Gate verdict: PASS.** Checkpoint advanced to `65b0f88`.

---

## 2026-08-04 — scoped close-out relevance check (`chore/v11-march-kickoff`)

**Branch:** `chore/v11-march-kickoff` (per-branch close-out check, AGENTS.md wiki-relevance
step). **Branch diff:** 17 files; one classifies wiki-relevant (`docs/dev/RELEASE_ARC.md` —
additive: new §"v1.1.0 Final March" + a Phase-5 update note; no existing section edited).

**Pages verified no-edit (6):** `engineering-workstreams`, `excellence-walk`,
`governance-extraction`, plus `index.md`/`log.md`/`SCHEMA.md` pointers — every RELEASE_ARC
cite anchors to §Phase 4.5/4.7/4.8/4.9 or the post-public 1.1.x section, none of which this
branch's additive edit touched. No page edit needed; checked, not skipped.

---

## 2026-08-04 — scoped close-out relevance check (`feat/consumer-enumeration-gate`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest).

**Wiki-relevant paths in this diff** (per `scripts/wiki_relevance.py`): `AGENTS.md`,
`CLAUDE.md`, `docs/governance/charter.md`, `docs/governance/enforcement.md`,
`docs/dev/AGENT_HANDOFF_TEMPLATE.md`. Everything else this branch touches classifies
irrelevant — `scripts/` (mixed, none of the new files are in `RELEVANT_OVERRIDES`),
`tests/`, `hooks/`, `docs/dev/work/`, `CHANGELOG.md`, and the new
`docs/dev/blast-radius/` prefix this branch adds to `IRRELEVANT_PREFIXES`.

**Page edited (1):** `governance-extraction` — its §"Working model (W-1/W-2) + amendment
ceremony" named the charter's clause tail as **C-7…C-9**, which this branch's C-10
amendment drifts. Updated to C-7…C-10 with the new clause's one-line gloss. The page's
own grounding rule (clauses are not restated here; `charter.md` is the durable home) is
preserved — the edit is to the enumeration, not to the clause text.

**Pages verified no-edit:** the remaining 18 pages matching `AGENTS.md`/`CLAUDE.md`/
governance cites reference them for the deterministic-LLM boundary, PROMPT_VERSION
discipline, route surface, and module map — none of which this branch touches. C-10 adds
a clause and a guard; it changes no product behavior, no route, no prompt, and no module
boundary. Checked, not skipped.

---

## 2026-08-04 — scoped close-out relevance check (`fix/ux-scroll-spy-overlapping-refresh`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest).

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): none.** Every path
this branch touches classifies irrelevant — `tests/` (the only code change; the fix is in
the UX regression harness), `docs/dev/diagnosis/`, `docs/dev/work/`, `docs/dev/ledger/`,
and `CHANGELOG.md`. Classifier run over the full committed + working diff, not eyeballed.

**Pages edited (0). Pages verified no-edit:** no page needed inspection, because the
classifier surfaced no relevant source. The branch changes no product behavior, no route,
no prompt, no module boundary, and no governance clause — `static/app.js` is untouched and
the defect was in the test harness, not the app. Checked, not skipped.

---

## 2026-08-05 — scoped close-out relevance check (`feat/ci-wait-wrapper`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest).

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 2** —
[`../../AGENTS.md`](../../AGENTS.md) and
[`../dev/AGENT_HANDOFF_TEMPLATE.md`](../dev/AGENT_HANDOFF_TEMPLATE.md). Classifier run over
the branch's committed diff, not eyeballed. (`scripts/ci_wait.py`, `tests/test_ci_wait.py`,
`CHANGELOG.md`, `docs/dev/blast-radius/`, and `docs/dev/ledger/` all classify irrelevant.)

**Pages edited (1):** [`pages/code-module-map.md`](pages/code-module-map.md) — added
`scripts/ci_wait.py` to the "Build and tooling infrastructure" table. It is a genuine
sibling of the `scripts/gate.py` row already there: gate.py is the single definition of
"gate green", ci_wait.py the single definition of "the PR is green", and the map would
have been silently incomplete without it. The trailing `[synthesis]` sentence gained a
clause distinguishing it from the CI-invoked scripts — it *reads* CI rather than running
inside it.

**Pages verified no-edit (2):**
[`pages/llm-wiki-design.md`](pages/llm-wiki-design.md) mentions branch close-out only as
the wiki loop's own trigger, which is unchanged; the wiki [`SCHEMA.md`](SCHEMA.md) match
is its own schema prose, not a claim about close-out. Both inspected, not assumed.

**Not a governance change.** Charter clauses are untouched — C-7 rule 3 is *applied* by
the new wrapper, not amended, so no `[[charter]]`-bearing page needed a revision.

---

## 2026-08-05 — scoped close-out relevance check (`feat/enforcement-first-governance`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest).

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 4** —
[`../../AGENTS.md`](../../AGENTS.md), [`../governance/charter.md`](../governance/charter.md),
[`../dev/AGENT_HANDOFF_TEMPLATE.md`](../dev/AGENT_HANDOFF_TEMPLATE.md), and
[`../dev/work/SCHEMA.md`](../dev/work/SCHEMA.md). Classifier run over the branch's committed
diff (16 files), not eyeballed.

**Pages edited (2), both because this branch FALSIFIED a claim they carried:**

1. [`pages/governance-extraction.md`](pages/governance-extraction.md) — said the charter
   "now carries **C-7…C-10**". It carries C-7…C-12 as of this branch. Corrected, and the two
   new clause names added to the parenthetical. The page's own grounding rule (do not restate
   clauses here; the charter is the durable home) is respected — only the range and the names
   changed.
2. [`pages/code-module-map.md`](pages/code-module-map.md) — the `scripts/work_items.py` row
   described a validator and board generator. It now also carries the **C-11 closure bar**,
   which is a materially different role: it is the one C-11/C-12 mechanism that binds *every*
   agent, because it runs in `gate.py` and CI rather than as a Claude Code hook. Anchor
   updated to `_CLOSURE_BAR_GRANDFATHERED` so the cite points at the new behaviour.

**Pages verified no-edit:** [`pages/llm-wiki-design.md`](pages/llm-wiki-design.md) (its
close-out mention is about the wiki loop's own trigger, unchanged);
[`pages/deterministic-llm-boundary.md`](pages/deterministic-llm-boundary.md) and
[`pages/prompt-version-discipline.md`](pages/prompt-version-discipline.md) (cite C-6 and the
`PROMPT_VERSION` rule respectively — neither touched). Inspected, not assumed.

**This IS a governance change**, unlike the previous two close-out checks — which is exactly
why two pages needed correcting rather than none.

---

## 2026-08-07 — scoped `/wiki-self-update --since 55f7c1e` (`docs/wiki-enforcement-catchup`)

**Trigger:** the chain's own handoff (`docs/dev/handoffs/fix-chain-gate-integration.md`
"Post-chain addendum") directed a scoped run against the chain's own diff, not the full
`.last_ingest_sha`→HEAD window — the chain PR (#105) merged as `c15d080`, a merge commit
whose **first** parent (`55f7c1e`, PR #104) is the true pre-chain `main` tip; its second
parent (`f67943c`) is the chain branch's own tip, easily mistaken for the base in the
opposite order. `--since 55f7c1e` isolates exactly the chain's landed diff.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 2** —
[`../../CLAUDE.md`](../../CLAUDE.md) and
[`../governance/enforcement.md`](../governance/enforcement.md). Classifier run over the
full `55f7c1e..HEAD` diff (32 changed paths); the guard/dispatcher source itself
(`hooks/bash-dispatcher.sh`, `scripts/enforcement/guards/verify_binary_on_path.py`,
`scripts/enforcement/adapters/bash_dispatcher.py`) classifies irrelevant — `hooks/` and
most of `scripts/` are wholesale agent-tooling, not product surface — confirming rather
than contradicting the handoff's own claim, which named the *concepts* (the
`verify-binary-on-path` guard, the Bash-dispatcher fold, the `enforcement.md` reach
declaration) rather than the source files carrying them.

**Pages edited (0). Pages verified no-edit:** grepped every `docs/wiki/pages/*.md` for
`verify-binary-on-path` / `verify_binary_on_path` / `bash-dispatcher` / `bash_dispatcher` /
`claude_hook` / `PreToolUse` / `adapters/` — no page cites any of it, so nothing to
re-anchor. Per D5, changes to `CLAUDE.md` / `docs/governance/` usually map to no page; this
diff is Claude-Code-hook-wiring detail (agent tooling), the same category
`scripts/wiki_relevance.py` already excludes `hooks/` and `scripts/enforcement/` from
wholesale — not a new product concept the wiki curates (contrast
[[route-surface]], which cites `edit-write-dispatcher.sh` because that fold is load-bearing
for *why the security gate is uniform*, a product-security claim, not a hooks-mechanics
one). No scribe/auditor spend — $0.

**`.last_ingest_sha` deliberately NOT advanced** (stays `65b0f88f5c2469484a3ed2ad8edbe28991f56df1`,
2026-07-30) — declared, not silently left, per C-12. This run only diffed
`55f7c1e..HEAD` (the chain's own slice); the checkpoint already lagged 93 commits behind
`55f7c1e` before this branch started, covered piecemeal by several branches' own
lightweight "scoped close-out relevance check" log entries above (which inspect a
branch's own diff and log the verdict but do not move the formal checkpoint — a second,
lighter mechanism alongside this full loop). Advancing the checkpoint to HEAD here would
misrepresent that gap as checked when only its final 2-file slice was. Current drift,
verified: `python -m scripts.wiki_freshness` → **20 file(s) changed since the last ingest
(< 75-file block threshold)** — matches the handoff's own "20/75 at chain close" figure
exactly (this branch's own commits added no further wiki-relevant paths). Safe to leave
for the next bounded catch-up pass; not a merge blocker for this branch.

## 2026-08-08 — scoped close-out relevance check (`docs/epic-a-chain-design-corrections`)

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 1** —
[`../dev/RELEASE_ARC.md`](../dev/RELEASE_ARC.md).

**Corrected mid-branch twice (originally recorded as 2 paths / drift 22, then 1 / 21).**
Both figures were *reasoned*, not measured; the measured value is **drift 20/75,
unchanged by this branch**, because `docs/dev/RELEASE_ARC.md` was **already** in the
drift set from earlier branches (verified: `git diff --name-only 65b0f88 HEAD` piped
through `is_wiki_relevant()` → 20 paths, RELEASE_ARC.md among them). This branch
therefore adds **zero** new wiki-relevant paths. Recording the arithmetic slip rather
than just the right number: predicting a drift count instead of running the classifier
is the same C-12 failure mode as any other unsourced assertion.

The first version of this
entry counted the new `docs/dev/epic-a-chain-design-corrections.md` as relevant. It is
not: `tests/test_wiki_relevance_classification.py::test_every_top_level_entry_is_classified`
failed closed on CI (PR #115, run 31267919219, all three quality jobs) because that file
was a **new, unclassified** `docs/dev/` top-level entry. It has now been classified into
`IRRELEVANT_FILES` — a dev-process errata record, the same character as the
already-listed `docs/dev/gate-window-class-study.md` and the wholesale-excluded
`docs/dev/diagnosis/`. Consumer enumeration for that gated edit:
[`../dev/blast-radius/epic-a-chain-design-corrections.md`](../dev/blast-radius/epic-a-chain-design-corrections.md).
The superseded figures are left visible here rather than silently overwritten.

The other changed paths classify irrelevant and are accounted for, not overlooked:
`docs/dev/work/items/0056-*.md` / `0057-*.md` and `docs/dev/work/BOARD.md` (per-item
filings + the file generated from them), `docs/dev/ledger/*.jsonl` (provenance record),
`docs/dev/blast-radius/` and the handoff (process records).

**Pages edited (0). Pages verified no-edit:** grepped every `docs/wiki/pages/*.md` for
`Epic A` / `one sprint` / `stacked` / `plan-approval` / `integration branch`. Exactly one
hit — [`pages/governance-extraction.md`](pages/governance-extraction.md) line 107 — and it
cites **`charter.md`'s W-1**, not the `RELEASE_ARC.md` cadence bullet this branch amended.
That distinction is load-bearing rather than convenient: the amendment is explicitly scoped
to Epic A as a bounded experiment and explicitly **not** a reversal of W-1's serial-default
posture, so the claim that page makes ("the operative default is still serial") remains
true at HEAD and needs no re-anchoring. The new corrections doc is errata for a specific
epic's execution method — the same process-record category `wiki_relevance.py` already
excludes wholesale for `docs/dev/diagnosis/` and `docs/dev/handoffs/`; it defaults relevant
only because it sits at `docs/dev/*.md` top level. No scribe/auditor spend — $0.

**`.last_ingest_sha` deliberately NOT advanced** — declared, not silently left, per C-12.
The checkpoint remains `65b0f88f5c2469484a3ed2ad8edbe28991f56df1` (2026-07-30) and still
lags the same 93+ commits the entry above documents; this branch inspected only its own
two-path slice and advancing the checkpoint would misrepresent that backlog as checked.
Drift after this branch: **20 wiki-relevant files against the 75-file block threshold** —
unchanged from the entry above, per the measurement in this entry's own correction note.
Not a merge blocker; the backlog stays queued for the next bounded catch-up pass.

## 2026-08-08 — scoped close-out relevance check (`feat/corpus-polish`)

Epic A sprint A1a — a presentational reorder of the Career corpus panel plus two row-density
changes. Three of this branch's changed paths classify **wiki-relevant** via
`scripts/wiki_relevance.py`: `templates/index.html`, `static/app.js`, `static/style.css`.
The rest classify irrelevant and are accounted for, not overlooked:
`docs/dev/work/items/0058-*.md` / `0059-*.md` and `docs/dev/work/BOARD.md` (per-item filings
plus the file generated from them), and `docs/dev/ledger/*.jsonl` (provenance records).

**Pages edited (0). Pages verified no-edit:** grepped every `docs/wiki/pages/*.md` for
`panelCorpus` / `corpus panel` / `section order` / `skillsEditorSection` / `Summary variants`.
Two hits, both in a **Grounding:** header rather than in body prose —
[`pages/career-corpus.md`](pages/career-corpus.md) line 6 and
[`pages/importing-your-experience.md`](pages/importing-your-experience.md) line 7. Both cite
by **ID selector** (`#panelCorpus`, `#educationEditorSection`, `#certificationsEditorSection`,
`#corpusIngestFile`), not by line number, and every one of those IDs still exists, unrenamed,
in the reordered markup — verified by an ID-set diff across the whole panel, which came back
identical at 34 IDs before and after.

The distinction that makes this a no-edit rather than a convenient skip: **neither page
documents the section *order*.** They describe what the corpus is and how it fills up. A
reader following either page finds every element it names, in a panel whose sequence it never
asserted. Had either page said "Skills sits above Education," this would have been a required
edit. No scribe/auditor spend — $0.

**`.last_ingest_sha` deliberately NOT advanced** — declared, not silently left, per C-12. The
checkpoint remains `65b0f88f5c2469484a3ed2ad8edbe28991f56df1` (2026-07-30) and still lags the
backlog the entries above document; this branch inspected only its own three-path slice.
Drift after this branch: **22 wiki-relevant files against the 75-file block threshold**, up 2
from the 20 above. Measured, not reasoned: of this branch's three relevant paths,
`static/app.js` was **already** in the drift set from earlier branches, while
`templates/index.html` and `static/style.css` are new to it. Not a merge blocker; the backlog
stays queued for the next bounded catch-up pass.

---

## 2026-08-08 — `fix/experience-soft-retire` (Epic A, sprint A1b) — scoped diff pass

**Mode:** diff, window `7c15c2e` → working tree (this branch's own slice only, per the
close-out per-branch rule). **Not** the `.last_ingest_sha` window.

**Sources read:** the branch's 17 wiki-relevant paths — the `Experience.is_active`
soft-retire column (`db/models.py`, `db/migrations/versions/0016_experience_is_active.py`),
its consumer filters (`db/build_context.py`, `corpus_to_json_resume.py`,
`blueprints/corpus/{experiences,_shared,curation,skills}.py`, `blueprints/applications.py`,
`onboarding/{corpus_import,review_cli}.py`, `evals/seed_import.py`,
`scripts/export_corpus_seed.py`, `web_infra/openapi.py`) and the UI
(`static/app.js`, `static/style.css`).

**Pages changed (7, none created):** `corpus-data-model` (the load-bearing one — a fourth
carrier of the `is_active` pattern, chain head `0015`→`0016`), `corpus-to-output-reach`
(the two generation chokepoints), `route-surface` (three changed route contracts),
`career-corpus`, `frontend-wizard`, `importing-your-experience`, `openapi-api-reference`.

**Verified no-edit (checked, not skipped):** `context-set-contract` and
`application-audit-chain` — the `context_set` shape and frozen-snapshot semantics
deliberately did *not* change, which is itself the recorded decision; `code-module-map` —
no module added or removed.

**Auditor catch-rate: 4 findings / 7 pages audited.** One DRIFTED cite
(`importing-your-experience` carried bare line numbers against the repo's path/symbol
convention), one DRIFTED label (`frontend-wizard` said the button reads "Restore" when it
reads "Restore experience"), one UNSUPPORTED structural defect (a one-way `[[career-corpus]]`
backlink with no return half), and one audience-tier violation (`career-corpus` is stamped
`user — no technical background assumed` and had acquired function names and module paths in
its body prose). All four repaired by the orchestrator; author never graded its own page.

**Two classes the auditors did NOT catch**, recorded so the catch-rate is not read as
completeness: (1) every scribe emitted its new paragraphs as single unwrapped lines against
pages wrapped at ~78 columns — cosmetic, but it would have made every future diff on those
pages a one-line churn; (2) `index.md`'s `corpus-data-model` entry read "alembic head 0010",
stale since before this branch and now doubly so. Both were found by reading the diffs
directly. The grounding auditors are scoped to cite/claim verification and would not be
expected to see either — that scoping is the point, not a defect, but it means a human (or
orchestrator) diff read remains load-bearing.

**One claim graded softer than the rest:** `corpus-to-output-reach`'s frozen-snapshot
consequence was marked SUPPORTED on the reasoning that it "logically follows", not by
tracing the re-render path. It agrees with the independently-recorded decision in
`docs/dev/blast-radius/experience-soft-retire.md`, so it is not suspect — but it is
inference, and should not later be cited as observed.

**`.last_ingest_sha` deliberately NOT advanced** — declared, not silently left, per C-12.
The checkpoint stays `65b0f88f5c2469484a3ed2ad8edbe28991f56df1` (2026-07-30). This pass
inspected one branch's slice; advancing the checkpoint would assert the whole backlog had
been ingested.

**Drift after this branch: 36 wiki-relevant files against the 75-file block threshold**, up
14 from 22. Measured, not reasoned (`scripts/wiki_relevance.is_wiki_relevant` over
`65b0f88f…`→HEAD versus this branch's own changed set): of this branch's 17 relevant paths,
`static/app.js`, `static/style.css` and `docs/architecture.md` were already in the drift set;
the other 14 are new to it. **Stated limitation:** those 14 are precisely the files this pass
just documented, but the counter measures "changed since checkpoint", not "wiki coverage
current" — so correctly-ingested work still inflates the number while the checkpoint is
deliberately held back. Now near half the threshold; the backlog wants a bounded catch-up
pass before it approaches 75.

---

## 2026-08-09 — `feat/compose-wait-ux` (Epic A, sprint A2 branch) — **widened catch-up pass; checkpoint ADVANCED**

**Mode:** full `.last_ingest_sha` window — `65b0f88f5c2469484a3ed2ad8edbe28991f56df1`
(2026-07-30) → `2a0b37a5c1105637fc283b0ac6df8c9d90a1e817` (HEAD). Deliberately **not**
a scoped per-branch pass. Why it exists at all:
[`../dev/epic-a-chain-design-corrections.md`](../dev/epic-a-chain-design-corrections.md)
§11.11 — the freshness counter measures *files changed since the checkpoint*, so
correctly-ingested work still inflated it while every honest scoped pass declined to
advance the marker. A ratchet that is never zeroed cannot engage. Zeroing it is what
makes every later sprint's per-branch advance a truthful, cheap claim.

**Drift, verbatim.**

- Before: `wiki_freshness: OK — 36 file(s) changed since the last ingest (< 75-file block threshold).`
- After: `wiki_freshness: OK — 0 file(s) changed since the last ingest (< 75-file block threshold).`

**The relevant set: 36 of 247 changed paths**, derived mechanically
(`scripts.wiki_relevance.is_wiki_relevant` over `git diff --name-only <ckpt> HEAD`), not
by judgment: `.gitignore`, `AGENTS.md`, `CLAUDE.md`, `analyzer.py`,
`blueprints/applications.py`, `blueprints/corpus/{_shared,curation,experiences,skills}.py`,
`blueprints/diagnostics.py`, `corpus_to_json_resume.py`, `dashboard/routes.py`,
`dashboard/templates/dashboard.html`, `db/build_context.py`,
`db/migrations/versions/0016_experience_is_active.py`, `db/models.py`,
`docs/architecture.md`, `docs/dev/AGENT_HANDOFF_TEMPLATE.md`, `docs/dev/RELEASE_ARC.md`,
`docs/dev/work/SCHEMA.md`, `docs/governance/{charter,enforcement}.md`,
`evals/{README.md,annotation.py,bootstrap.py,runner.py,seed_import.py}`, `hardening.py`,
`json_resume.py`, `onboarding/{corpus_import,review_cli}.py`,
`scripts/export_corpus_seed.py`, `static/app.js`, `static/style.css`,
`templates/index.html`, `web_infra/openapi.py`.

**Pages edited (9; none created).**

- `eval-harness` — F-14 `jd_label` (one derivation in `hardening.extract_jd_label`, three
  carriers, never re-derived); result records are `schema_version 3`; the item 11 → 13
  annotation-pin integrity pair (`bootstrap_fingerprint` + the fail-closed
  `ensure_anchor_covered_by_annotations`); `split_outside_brackets` in skill extraction.
  Also corrected `progress sartor` → `progress callback` — collateral damage from the
  product rename, which must never touch the recruiting sense of "callback".
- `diagnostics-console` — `_resolve_bootstrap_pin` returning `(path, stale_reason)` and
  failing **closed** with an HTTP 409 rather than substituting a newer bootstrap; the
  second 409 on an uncovered anchor; the restored recent-evals tile (item 32) and what it
  pointedly does *not* render; `_jd_label_display` / `_fixture_jd_labels` and why the
  label map is shared rather than per-table.
- `frontend-wizard` — the A2 "Composing…" wait gate (`_holdComposingBusy` /
  `_flushComposeSettleWaiters`, the ordering guarantee against `Compose.SETTLED`, the
  `_composeApplicationId` guard, the 20 s cap as a **declared** tradeoff); the labelled
  `_markComposeBgReload` chip; A1a's corpus panel section order + compacted skill rows
  with the three cascade/scoping constraints; item 31's `_statusGen` and `SELECT_READY`.
- `consistency-tracks-enforcement` — a dated "what happened next" section: the Q2 finding
  became charter **C-11**; the closure bar, the C-10 gate + its dual registry audit, the
  handoff recurrence section; and the **enforcement reach gap** — consistency tracks
  enforcement, and enforcement tracks which agent you are.
- `governance-extraction` — `enforcement.md`'s new "Enforcement reach" section read as
  what it says it is: the extraction checklist. A Claude-Code-only clause does not travel.
- `engineering-workstreams` — the v1.1.0 Final March epics A–E as the live plan of record,
  plus the two bounded Epic-A-only process amendments.
- `deterministic-llm-boundary` — `hardening.extract_jd_label` on the deterministic side;
  removed a leftover internal contradiction (the page said "no exceptions remain" and
  then, 14 lines later, called the scope check "the lone by-design exception").
- `document-rendering` — `json_resume.split_outside_brackets`, its two documented
  degenerate-input behaviors, and why it is public/shared with `evals/bootstrap.py`.
- `prompt-version-discipline` — `PROMPT_VERSION` `2026-06-13.1` → `2026-07-08.4`;
  `_BASE_SYSTEM_PROMPTS` 11 → **16** keys, reframed as a growing registry rather than a
  fixed list; `AVATAR_PROMPT_VERSION` `2026-06-19.1` → `2026-07-08.1`, and its two bare
  line-number cites (`analyzer.py:283–289`, `analyzer.py:519–540` — both drifted; the real
  definitions are at lines 402 and 642) replaced with symbol cites per SCHEMA's own
  stated preference.

`index.md` one-liners refreshed for the four pages whose scope changed.

**Verified no-edit (checked, not skipped).**

- `.gitignore` — a `personas/bundled/tmp*` re-ignore. No page describes ignore rules.
- `AGENTS.md` / `CLAUDE.md` — the C-10/C-11/C-12 operational mirror and the
  `require-consumer-enumeration` hook entry. Binding text lives in `docs/governance/`
  and is **cited, never restated** (SCHEMA "The contract lives elsewhere", D5); the
  wiki-side coverage went into `consistency-tracks-enforcement` + `governance-extraction`.
- `docs/architecture.md` — its two changes (the `check_refinement_scope` routing diagram,
  and dropping a non-existent `is_pending_review` from the `experience` ER entity) were
  already correctly reflected in `llm-call-catalog` and `corpus-data-model`. Confirmed
  against `db/models.py:Experience`, which has no such column.
- `llm-call-catalog` — already carries the item-21 `check_refinement_scope` entry from an
  earlier pass; re-read, still accurate at HEAD.
- `corpus-data-model` — already at alembic head `0016` with `Experience.is_active`
  (sprint A1b's pass); no further change in this window.
- `route-surface` — the changed corpus route contracts were covered by A1b, and the
  diagnostics write surface is deferred to `diagnostics-console` by design, which this
  pass updated instead.
- `code-module-map` — no module added or removed in the window; its
  `scripts/work_items.py` entry already describes the C-11 closure bar.
- `evals/seed_import.py`, `onboarding/*`, `scripts/export_corpus_seed.py`,
  `web_infra/openapi.py`, `blueprints/corpus/*`, `blueprints/applications.py`,
  `corpus_to_json_resume.py`, `db/*` — the `is_active` consumer set, fully covered by
  sprint A1b's pass; re-checked for changes outside that slice, none found.

**`.last_ingest_sha` ADVANCED** to `2a0b37a5c1105637fc283b0ac6df8c9d90a1e817`. This is the
first advance since 2026-07-30 and it is claimed honestly: the whole 36-path relevant set
above was worked source-by-source, each either edited into a page or given a
verified-no-edit line here. From here a per-branch pass's own slice **is** the whole delta,
so advancing the checkpoint at each branch close-out becomes truthful and cheap — the
owner's stated goal.

**Stated limits (C-0 / C-12 — named, not papered over).**

1. **Author ≠ auditor, and this pass had no auditor.** Every cite was verified against the
   working tree as it was written (symbols confirmed present in `static/app.js`,
   `dashboard/routes.py`, `blueprints/diagnostics.py`, `evals/annotation.py`,
   `hardening.py`, `json_resume.py`, `evals/bootstrap.py`, `evals/runner.py`,
   `analyzer.py`, plus `tests/test_enforcement_coverage.py`,
   `tests/test_work_items_closure_bar.py::TestGrandfatherListIsClosed` and
   `scripts/verify_doc_template.py:required_headings`) — but self-verification is not an
   audit. The nine pages above are the audit list.
2. **One claim was written wrong and corrected mid-pass**, recorded so the correction is
   not invisible: the 2026-08-09 RELEASE_ARC amendment was first summarized as "one gate
   run after the last sprint." It is not — it is one run *per sprint*, after the commit,
   dropping the vacuous pre-commit run. Caught by reading `RELEASE_ARC.md:1713` rather
   than trusting the paraphrase.
3. **Depth is uneven by design.** Prioritized by "would a reader be actively misled" — so
   the Epic A UX work, the eval/annotation integrity pair and the governance clauses got
   full sections, while `.gitignore` and the AGENTS/CLAUDE mirrors got a decision and a
   line. A path being in the verified-no-edit list means a decision was made and recorded,
   not that it was read as closely as an edited one.

---

## 2026-08-09 — grounding audit of the A2 catch-up pass (9 pages, author ≠ auditor)

**What:** the nine pages the `feat/compose-wait-ux` catch-up pass edited (the stated limit
1 above — "the nine pages above are the audit list") were handed to independent read-only
`wiki-grounding-auditor` agents. **Author ≠ auditor was preserved:** no page was audited by
the context that wrote it.

**Aggregate verdict: 6 DRIFTED, 0 UNSUPPORTED.** Five pages clean, four needed attention.

| page | verdict |
|---|---|
| `consistency-tracks-enforcement` | CLEAN |
| `deterministic-llm-boundary` | CLEAN |
| `document-rendering` | CLEAN |
| `eval-harness` | CLEAN |
| `prompt-version-discipline` | CLEAN |
| `governance-extraction` | 1 DRIFTED |
| `engineering-workstreams` | 1 DRIFTED |
| `diagnostics-console` | 3 DRIFTED |
| `frontend-wizard` | 1 DRIFTED |

**All six re-anchored in this branch**, each re-verified against the working tree as it was
rewritten:

1. `governance-extraction` — claimed the extraction boundaries live in `charter.md`'s
   "citation map (table at the end)". There is **no table**: the map is the inline
   `[src: …]` tag on every clause (`charter.md` "Evidence base" preamble). Description
   corrected; the RESOLVED decision it describes is unaffected.
2. `engineering-workstreams` — a `[synthesis]` claim credited `[[governance-extraction]]`
   as the recorder of W-1's still-serial posture. It is not the canonical home:
   `docs/governance/charter.md`'s **"Posture" paragraph** under W-1 is, and
   `docs/dev/RELEASE_ARC.md` §"Cadence + process" is what ties the sprint structure to
   W-1.3. Re-anchored to both; the `[[governance-extraction]]` backlink survives in
   `## Related`, where it is accurate.
3. `diagnostics-console` — three cite groups rotted by roughly +48/+58 lines against
   `blueprints/diagnostics.py`. **The code was correct; only the anchors were stale.** All
   three re-anchored to **symbols, not line numbers**: the queue-poll sites now name
   `_HEARTBEAT_INTERVAL_S` plus the four routes that poll on it
   (`annotation_score_grounding`, `annotation_bootstrap_stream`, `eval_run_stream`,
   `tune_run_stream`); the `except GeneratorExit` blocks name the same four functions; and
   the `if not cancel_event.is_set()` check drops its bare line number and stays described
   by its role inside `tune_run_stream`.
4. `frontend-wizard` — named the help-seen constant `CB_HELP_SEEN_PREFIX`, which does not
   exist. It is `SEEN_PREFIX` on the `Help` class in `ui_pages/selectors.py:87`. Rewritten
   to the durable string form `cb_help_seen:` plus a symbol cite to
   `ui_pages/selectors.py:Help.SEEN_PREFIX`.

**Method note carried forward.** Findings 3 and 4 are the same class: a bare line number or
a guessed constant name rots while the code stays right. Re-anchoring preferred
symbol/function cites throughout, which is what `SCHEMA.md` already asks for. This
recurrence is filed in the branch handoff's recurrences section, where it is stated plainly
that **no fail-closed mechanism was authored** for it (a `docs/wiki/` lint rejecting bare
`path:line` cites would be a new enforcement surface arriving at close-out — an owner
decision under the Epic A envelope's flag-stop rule, not a closer's call).

**Not re-audited:** the re-anchors above were written by this closing context and therefore
have no independent auditor of their own. Stated, not papered over (C-0).

---

## 2026-08-09 — incremental wiki pass, Epic A sprint A3 close (item 20, the Step-5 rail gate)

**Checkpoint:** `2a0b37a` → `3e2b8a5136c1ce1e1fd820d865742d3e5d9ab846`. **Drift before: 4.
Drift after: 0.**

**This is the first genuinely incremental pass** since the ratchet was zeroed on A2. The
relevant set was derived mechanically, not by judgement: `git diff --name-only 2a0b37a HEAD`
(29 files) filtered through `scripts/wiki_relevance.py:is_wiki_relevant`, leaving **4**:

- `hardening.py`
- `blueprints/applications.py`
- `blueprints/generation.py`
- `static/app.js`

**The change being documented.** Item 20 made the Step-5 wizard rail a hard gate and gave
client and server **one** predicate to gate on — the new public
`hardening.frozen_composition_doc`. Previously the client asked only "is there an
`approved_composition` dict?" while `/api/generate` applied a stricter test, so the rail
could open onto Step-5 copy promising deterministic assembly over a run the server then
handed to the legacy LLM `generate()`.

**Pages edited (4) — this is the audit list.** Author ≠ auditor: all four were written by
this closing context and are **not** audited here.

| page | edit |
|---|---|
| `corpus-to-output-reach` | New `## One predicate: "will this context assemble deterministically?"` section — the three conditions, the three call sites, why one implementation, and the allocation-free cost argument for calling rather than caching. `hardening.py` added to Sources. Reach path 2's description of `_frozen_composition` corrected (it no longer implements the test). |
| `frontend-wizard` | Step-5 gate added to the `_wizardReachable` description; new paragraphs on the hard gate's condition (the server's, not a client re-derivation), the deliberate empty-`career_corpus` lock-out and why it isn't a wall-in, and `_wizardLockReason` as the one message source for the toast + the previously-silent greyed-button `title`. `_compositionFrozen`'s two setters (`_postComposition`'s returned `frozen`; `resumeApplicationIntoWizard`'s `has_frozen_composition`) documented in the freeze section. |
| `context-set-contract` | The `approved_composition` bullet now names `frozen_composition_doc` as the one predicate and says why it lives in `hardening.py` — the module that owns this contract. |
| `route-surface` | The composition POST's response `frozen` field is not an echo of the request's `freeze` flag; it is the predicate applied in-lock to the dict about to be written. |

Backlinks reconciled bidirectionally: `context-set-contract` ↔ `frontend-wizard` added
(both directions); the `corpus-to-output-reach` ↔ `frontend-wizard` pair already existed and
its `corpus-to-output-reach` line was sharpened to name the shared predicate.

**Verified no-edit** (source changed, or page cites a changed symbol, and the page's existing
claims still hold at HEAD):

- `pipeline-stages` — cites `blueprints/generation.py:_frozen_composition` for the Step-5
  frozen-vs-legacy branch. The symbol still exists with unchanged semantics (it is now a
  named wrapper delegating to `hardening.frozen_composition_doc`), and the page describes the
  branch, not the predicate's implementation. Claim unaffected.
- `document-rendering` — same symbol, same reason; the page's subject is what happens *after*
  the gate returns a doc.
- `deterministic-llm-boundary` — `hardening.py` gained a new public function, but the page
  claims only that the module carries no LLM call. `frozen_composition_doc` is pure dict
  reads; the claim is strengthened, not challenged.
- `llm-call-catalog`, `iteration-audit-chain`, `corpus-data-model` — mention
  `approved_composition` as data, never the freeze predicate. No cite touched by this diff.

**Cite convention.** Every cite added in this pass is a **symbol** cite
(`hardening.py:frozen_composition_doc`, `app.js:_wizardLockReason`,
`blueprints/applications.py:_pre_generate_hydration`), never a bare `path:line` — following
the previous entry's carried-forward method note. That convention is still **unenforced**:
`SCHEMA.md` prefers it, and nothing rejects a bare line cite.

## 2026-08-09 — grounding-audit corrections to the item-20 pass (3 findings applied)

Independent auditors grounding-audited the item-20 pass logged directly above (author ≠
auditor — that pass's four pages were all written by the closing context and were **not**
self-audited). Three findings, all applied here; each premise was re-verified against the
code before editing rather than taken on the auditors' word.

| # | finding | fix |
|---|---|---|
| 1 | Off-by-one cost claim. `corpus-to-output-reach` and the `hardening.frozen_composition_doc` docstring both said "at most **five** `dict.get` lookups". The worst case is **six**: `career_corpus`, `approved_composition`, `basics`, `basics.get("summary")`, `doc.get("work")`, `doc.get("skills")` — the last reached only when `work` and `summary` are both falsy in the `or`-chain. | Both places corrected to six. The allocation-free / by-reference / short-circuit parts of the claim re-audited as correct and left alone. |
| 2 | `context-set-contract` conflated two counts, saying the predicate is asked at "three seams across `blueprints/generation.py`, `blueprints/applications.py` and the wizard rail". Two *implementations* once existed and disagreed (that is the drift the shared helper fixed); **three** *call sites* exist today (`generation.py:_frozen_composition`, `applications.py:_pre_generate_hydration`, `applications.py:save_application_composition`); the wizard rail is neither — it reads the server's flag and never computes the predicate. | Sentence rewritten so the two counts are distinct and the rail is described as a **consumer** of the decision. Now consistent with the docstring's own "those two … / all three seams" language. |
| 3 | True claim cited to a source that does not contain it. The page said the predicate lives in `hardening.py` because `applications` cannot import `generation` (cycle: `generation` → `templates` → `applications`). The cycle is real, but the rationale appeared in neither the cited source nor the docstring, which said only "because more than one seam has to ask the question and they must not answer it differently". | Fixed by making it **sourced**, not by weakening the page: the import-cycle rationale was added to the `frozen_composition_doc` docstring, next to the code it explains, so the page's citation is now honest. |

**Import cycle verified first-hand**, not inherited: `blueprints/generation.py` imports
`blueprints.templates`; `blueprints/templates.py` imports `blueprints.applications`
(`_load_application_owned`); `blueprints/applications.py` imports no `blueprints.generation`
at all (its only two matches for the string are a docstring and a comment). `hardening.py`
imports no blueprint, and both blueprints already import it — so it is the only shared home
that costs nothing structurally. That last sentence is now in the docstring.

**Sources touched:** `hardening.py` (`frozen_composition_doc` docstring only — the module is
deterministic under charter C-6, and no logic, import, or behavior changed). It is in
`ACKNOWLEDGED_NOT_GATED` in `scripts/enforcement/blast_radius.py`, confirmed before editing,
so no C-10 blast-radius dossier is owed.

**Cite convention.** Symbol cites throughout, no bare `path:line` — carried forward from the
two entries above. Still **unenforced**: `SCHEMA.md` prefers it, nothing rejects a line cite.

---

## 2026-08-10 — Epic A close-out wiki pass, the epic's own remaining delta (`feat/prior-apps-pipeline`)

**Deliberately deferred, now due.** Per
[`../dev/epic-a-chain-design-corrections.md`](../dev/epic-a-chain-design-corrections.md)
§15.2 ("light per sprint, one full close-out at the epic end"), this pass covers the
delta the incremental A2/item-20 passes above did not: `.last_ingest_sha`
(`3e2b8a5`, item 20's tip) → this branch. **`.last_ingest_sha` deliberately NOT
advanced** — the orchestrator advances it after the grounding audits on this pass's
pages pass, so a finding can still be repaired first (per this session's own
instructions).

**Scope, derived mechanically.** `git diff --name-only 3e2b8a5 HEAD` (68 files)
filtered through `scripts/wiki_relevance.py:is_wiki_relevant` → **18**: `analyzer.py`,
`blueprints/applications.py`, `corpus_to_json_resume.py`, `db/build_context.py`,
`demo_fixtures.py`, `docs/architecture.md`, `docs/dev/work/BOARD_DEFERRAL.md`,
`evals/TUNING_LOG.md`, `evals/corpus_drafting_probe.py`,
`evals/fixtures/synthetic/corpus/role-summary-drafting/{analysis.json,jd.txt,seed.json}`,
`evals/seed_import.py`, `hardening.py`, `scripts/export_corpus_seed.py`,
`static/app.js`, `static/style.css`, `templates/index.html` — confirmed to match
the count and list this session was handed, not assumed.

**What changed.** Two Epic A sprints: **A3** (`feat/role-summary-drafting`,
`7d3ff33`) — a new batched Sonnet call, `analyzer.py:draft_experience_summaries`,
drafting a JD-fitted one-line role intro for EVERY included role in ONE call;
two new routes (`draft-experience-summaries`, `experience-summary-decide`); a new
durable `ContextSet` key (`experience_summary_items`) staged by
`db/build_context.py:_experience_summary_groups`; `hardening.py:assemble_source_union`
widened to a fifth grounding source; a per-application acceptance ledger
(`accepted_experience_summary_ids`) closing a cross-application pending-variant leak
at four read sites; a new targeted eval probe (`evals/corpus_drafting_probe.py`) plus
a nested synthetic corpus fixture. **A4** (`feat/prior-apps-pipeline`, `3cfb98d`) — the
standalone "Prior applications" panel removed entirely; `_renderPipelineRow`'s click
handler now re-asserts Pipeline and opens the shared detail modal in place, instead of
switching to Tailor.

**Pages edited (9).**

| page | edit |
|---|---|
| `context-set-contract` | New `experience_summary_items` optional-field bullet; the source-union enumeration extended with the A3 fifth source. |
| `corpus-to-output-reach` | New `accepted_experience_summary_ids` override-table row; new "Drafting a role intro (A3) and the pending-leak guard" section (the author/select split, the KEEP/REJECT flow, the four read sites the guard closes); the Role-intro resolution bullet updated to name the guard. |
| `llm-call-catalog` | New `draft_experience_summary` Sonnet table row; "three Compose drafting calls" → "four" in both places that phrase appeared. |
| `prompt-version-discipline` | `PROMPT_VERSION` `2026-07-08.4` → `2026-08-09.1`; `_BASE_SYSTEM_PROMPTS` **16 → 17 keys**; "most recent addition" updated from `SCOPE_CHECK_SYSTEM_PROMPT` to `DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT`. |
| `eval-harness` | `PROMPT_VERSION` mention corrected to `2026-08-09.1`; new "The corpus-mode drafting probe (Epic A sprint A3)" section — `evals/corpus_drafting_probe.py`, why it exists, why the nested fixture doesn't disturb the existing "three synthetic fixtures" claim. |
| `route-surface` | Route count **117 → 119** (two new `blueprints/applications.py` routes). |
| `frontend-wizard` | **Corrected a stale claim** the 2026-07-13 pass had itself corrected the other direction: `_renderPipelineRow` no longer switches to Tailor (A4 removed that panel) — it re-asserts Pipeline and opens the detail modal in place. New paragraph on the A3 role-intro drafting UI (draft card, Keep/Reject, the serialize-not-race ordering against the recommend call). Concept line updated. |
| `generation-and-grounding` | "three drafting calls that accept `prior_clarifications`" → four (added `draft_experience_summaries`); new paragraph on the A3 fifth source-union widen. |
| `pipeline-stages` | Compose-authors-content sentence extended to name `draft_application_experience_summaries`. |

**Countable claims verified mechanically, not asserted** (this epic's own grounding
audits found every substantive error was a countable claim, so every number below was
re-derived from source in this session, not carried over from the branch's own
commit messages):

- `_BASE_SYSTEM_PROMPTS` keys: `python -c "..."` parsing the dict literal in
  `analyzer.py` → **17**, matching the DRAFT_EXPERIENCE_SUMMARIES_SYSTEM_PROMPT
  addition.
- Total `@<bp>.route` decorators: `grep -rn "^@[a-zA-Z_]*\.route" blueprints/`
  (anchored at line start, excluding `__pycache__`) → **118**, plus
  `dashboard/routes.py`'s **1** → **119** total. Cross-checked against the same
  count run at the `3e2b8a5` checkpoint commit (`git show 3e2b8a5:<path> | grep
  -c ...` per file): blueprints **116** + dashboard **1** = **117**, exactly
  reconciling with the page's pre-existing 117 and the +2 this delta's two new
  routes account for — the before/after figures agree, not just the after one.
  A naive `grep -c "@applications_bp.route" blueprints/applications.py` (the
  exact command the module's own docstring suggests) returns **23**, one over
  the true **22**, because it also matches the docstring's own literal mention
  of that grep command — caught only by rerunning with a line-start anchor.
  Flagged so the next session doesn't trust that docstring's suggested command
  literally.
- `blueprints/applications.py` routes: **22**, confirmed both via the anchored
  grep and via a diff read of the two routes A3 added.
- Pending-leak guard read sites: **4**, confirmed by grepping
  `accepted_experience_summary_ids` in `blueprints/applications.py` (2 sites:
  the GET picker filter at the `esi_rows` comprehension, the POST validator) and
  `corpus_to_json_resume.py` (2 sites: `build_json_resume_from_corpus`'s read +
  pass-through, `_resolve_chosen_experience_summary_text`'s check).
- `draft_experience_summaries` reads `context_set["prior_clarifications"]`:
  confirmed by reading the function body (`_prior_clarifications_block(...)` call)
  and the system prompt's own `<prior_clarifications>` block — this is what makes
  it a fourth call in the D5 list on `generation-and-grounding`, not three.

**Every one of the 18 relevant sources, accounted for.** 6 drove the 9 page edits
above (`analyzer.py`, `blueprints/applications.py`, `corpus_to_json_resume.py`,
`db/build_context.py`, `hardening.py`, `static/app.js`); `evals/corpus_drafting_probe.py`
drove the new `eval-harness` section. The remaining **11 verified no-edit** (checked,
not skipped):

- `docs/architecture.md` — already correctly updated by the A3 branch itself (both
  Mermaid diagrams gained `draft_experience_summaries`/A9, the routing-tier prose
  updated to "four Compose-time drafting calls"); the wiki cites this file, never
  duplicates it (D5), so nothing to re-anchor.
- `docs/dev/work/BOARD_DEFERRAL.md` — a governance/gate-mechanism document (the
  `check_with_deferral()` staleness exemption for `python -m scripts.work_items
  check`), the same process-record character `scripts/wiki_relevance.py` already
  wholesale-excludes for `docs/dev/diagnosis/` and `docs/dev/handoffs/` and that the
  2026-08-08 `docs/epic-a-chain-design-corrections` pass treated the same way; it
  defaults relevant only because it sits directly under `docs/dev/work/`, not
  `docs/dev/work/items/`. Grepped every `docs/wiki/pages/*.md` for `BOARD_DEFERRAL` /
  `check_with_deferral` / `board staleness` — zero hits, nothing to re-anchor. Not a
  product/architecture concept the wiki curates.
- `evals/TUNING_LOG.md` — the A3 tuning entry it gained is now the target of the new
  `eval-harness` "corpus-mode drafting probe" section's own citation; the log itself
  is referenced, never duplicated (D5), same as every prior `TUNING_LOG.md` entry.
- `demo_fixtures.py`'s new `demo_draft_experience_summaries` — no wiki page
  documents demo mode / `_demo_mode_active` at all (grepped, zero hits); a
  pre-existing coverage gap this diff does not worsen in a way that breaks an
  existing claim.
- `evals/seed_import.py` / `scripts/export_corpus_seed.py` — both gained
  `ExperienceSummaryItem` round-trip support; no wiki page enumerates the seed
  format's entity list (grepped for `seed_import`/`export_corpus_seed`/round-trip
  language — the hits are all unrelated round-trip mentions elsewhere), so no claim
  to update.
- `evals/fixtures/synthetic/corpus/role-summary-drafting/{analysis.json,jd.txt,seed.json}`
  — fixture data, not cited by content anywhere; covered at the mechanism level by
  the new `eval-harness` "corpus-mode drafting probe" section instead.
- `static/style.css` — grepped for the removed `.application-card*` family and the
  new `.compose-role-intro-draft*` classes across `docs/wiki/pages/*.md`; zero hits
  either way. No page cites CSS class names for this surface.
- `templates/index.html` — the "Prior applications" panel markup (`#panelApplications`)
  it removed is not cited by any page directly; the fact of the removal is captured
  through the `static/app.js`-driven `frontend-wizard` fix above (`_renderPipelineRow`
  no longer opens that panel because the panel is gone). Grepped for `panelApplications`
  across `docs/wiki/pages/*.md` — zero hits, confirming no dangling reference existed
  to clean up either.

**Pages checked and confirmed still accurate** (not sources from the 18, but pages a
changed source cites — inspected in case the change reached them, not assumed safe):
`corpus-data-model` (no DB model or migration file changed in this delta — confirmed
`git diff 3e2b8a5 HEAD --name-only | grep -i "db/models\|migrations"` returns nothing
— so the alembic-head-`0016` claim and the corpus-item table are still current);
`application-audit-chain`, `iteration-audit-chain`, `deterministic-llm-boundary`,
`document-rendering`, `code-module-map` (grepped each for
`draft_experience_summar`/`experience_summary`/`recommend_experience`/`IterationLog`
action names/`corpus_drafting_probe`; no claim on any of these five references
anything this delta touched, and `code-module-map`'s `evals/` row is already
deliberately non-exhaustive — cites only `runner.py` — so needs no new entry);
`career-corpus`, `importing-your-experience`, `tailoring-a-resume` (user-tier — none
currently describe role intros at all, grepped, so A3 introduces a coverage gap, not
a false claim; per the established convention that content passes are separate
branches, not folded into a code-diff pass — see the 2026-06-14 / 2026-06-25 entries
above — left for a dedicated content pass rather than authored here).

**Author ≠ auditor not yet run.** This pass's nine edited pages are the audit list —
none were graded by the context that wrote them. `git add -A` staged; not committed
(orchestrator's step). `.last_ingest_sha` left at `3e2b8a5` on purpose, per this
session's instructions, so a grounding-audit finding can still be repaired before the
checkpoint advances.

## 2026-08-11 — verified no-edit (`docs/pre-epic-b-review`)

**Scoped check, not a diff-window pass — `.last_ingest_sha` NOT advanced.** The branch's
own close-out sweep found exactly one wiki-relevant changed file per
`scripts.wiki_relevance.is_wiki_relevant()`: [`../dev/RELEASE_ARC.md`](../dev/RELEASE_ARC.md)
(a widened `## v1.1.0 Final March` "Cadence + process" bullet — chain epics now declare
coherence-drift review checkpoints alongside close-out intervals — plus a new sequencing
norm batching `main`-moving merges around a long-running epic PR).

**Checked every page that cites `RELEASE_ARC.md`** (`grep -rl "RELEASE_ARC" docs/wiki/pages/`
— [[engineering-workstreams]], [[excellence-walk]], [[governance-extraction]]) — every
citation is a **pointer** to a Phase/section ("§Phase 4.5", "§Phase 4.7", "§Phase 4.8",
"§'Cadence + process' ties the sprint board→stage→commit→gate sequence together") or an
explicit "RELEASE_ARC is authoritative and moves — re-check it, not this page" disclaimer
(`engineering-workstreams.md:79`). **None restates specific content of the "Cadence + process"
list** (a bullet count, a named existing rule) that this addition would make stale — it is a
pure addition, and every existing pointer/claim on all three pages remains accurate. No page
edit needed; confirmed by reading, not assumed from the pointer pattern.

## 2026-08-11 — verified no-edit (`fix/retired-roles-a3-prompt`)

**Scoped check, not a diff-window pass — `.last_ingest_sha` NOT advanced.** The branch's
close-out sweep found two wiki-relevant changed files per
`scripts.wiki_relevance.is_wiki_relevant()`: `blueprints/applications.py` and
`evals/corpus_drafting_probe.py` (item 75 — `_build_experience_summary_targets` now takes
a live `active_exp_ids` set from both consumers, so a role soft-retired after analyze
never reaches the A3 drafting prompt off its frozen bullets).

**Checked every page citing the changed symbols** (`draft_experience_summaries` /
`corpus_drafting_probe` — [[corpus-to-output-reach]], [[context-set-contract]],
[[eval-harness]], [[generation-and-grounding]], [[llm-call-catalog]],
[[prompt-version-discipline]]): every claim describes behavior the fix does not change —
the batched one-call shape, the transient-drafts contract, the probe's reuse of the
route's own target builder (still true; it now also stages the identical live filter),
and prompt/caching facts. The "every included role" phrasing on
[[corpus-to-output-reach]] becomes strictly MORE accurate, not stale. No page edit
needed; confirmed by reading each citation's surrounding claim, not assumed from titles.

## 2026-08-11 — verified no-edit (`docs/extraction-governance-drift-reconcile`)

**Scoped check, not a diff-window pass — `.last_ingest_sha` NOT advanced.** The branch
also removed `README.md:3-5`'s "Formerly named Callback" rename-disclosure blockquote
(owner-directed retirement — a short-lived note explicitly meant to retire, not a
correction). `README.md` is wiki-relevant. Checked every page citing `README.md`
([[diagnostics-console]], [[eval-harness]], [[excellence-walk]]) — every hit is a
different `README.md` (`dashboard/`, `evals/`, `excellence-walk/`), not the root file;
none cites the removed passage. No page edit needed.

The branch
reconciled four stale claims (external-survey-flagged, verified against HEAD before any
edit) in `docs/dev/EXTRACTION.md`, `docs/dev/governance-extraction-design.md`,
`docs/governance/enforcement.md`, and `docs/dev/kit-adoption-design.md` — `recall/`'s
"design-only, not committed" claim, the compliance agent's "does not exist yet" claim,
the portable-enforcement-core's "pending decision" framing, and the CI "latent until the
remote activates" claim (verified stale via live `gh api branches/main/protection`: 6
required contexts, `strict: true`). All four are wiki-relevant per
`scripts.wiki_relevance.is_wiki_relevant()`.

**Checked every page citing the four files** (`grep -rl` across `docs/wiki/pages/` for
each path — [[consistency-tracks-enforcement]], [[engineering-workstreams]],
[[governance-extraction]]): every citation is a **pointer** to an unrelated section
(§C2, §"Enforcement reach", §6 mypy-strict) or a generic cross-reference — none restates
or depends on the specific stale prose corrected on this branch (the "design-only" /
"does not exist yet" / "latent" phrasing does not appear verbatim or paraphrased on any
of the three pages). No page edit needed; confirmed by reading each citation's
surrounding claim, not assumed from the pointer pattern.

---

## 2026-08-11 — scoped close-out relevance check (`feat/n1-baseline-pipeline`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest).

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 2** —
[`../../.gitignore`](../../.gitignore) and [`../dev/RELEASE_ARC.md`](../dev/RELEASE_ARC.md).
Classifier run over the full committed + working diff, not eyeballed. (The pipeline script
under `.claude/workflows/`, both `agents/` role files, `scripts/wiki_relevance.py` itself,
the new `docs/dev/n1-baseline-pipeline.md` (classified irrelevant this branch — agent
tooling, revisit on first authorized run), `tests/`, `docs/dev/blast-radius/`,
`docs/dev/ledger/`, the corrections doc, and `docs/dev/work/` all classify irrelevant.)

**Pages edited (0). Pages verified no-edit:** the `.gitignore` change is a two-line
re-include of `.claude/workflows/` — no page describes ignore rules (the 2026-08-08 full
sweep recorded the same finding for `.gitignore` explicitly). The `RELEASE_ARC.md` change
adds two session-model clauses (Fable = design/planning scope; Sonnet-subagent delegation)
— grep over `docs/wiki/` for "Session models" / "Fable" / model-assignment prose: zero
hits; no page restates the session-model table or its surrounding rules. Checked, not
skipped.

---

## 2026-08-12 — scoped close-out relevance check (`fix/n1-args-guard-hardening`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest).
This entry also discharges the check owed by `epic/b-render-ats`'s `34ad528` (the
`*.mjs` pin — carried forward as open item #5 in
[`../dev/handoffs/epic-b-render-ats.md`](../dev/handoffs/epic-b-render-ats.md)): same
file, same conclusion, checked together here.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 3** —
[`../../.gitattributes`](../../.gitattributes), [`../../.gitignore`](../../.gitignore),
and [`../../AGENTS.md`](../../AGENTS.md). Classifier run over the branch diff, not
eyeballed. (The pipeline script under `.claude/workflows/`, `tests/` (including the new
`tests/test_gitattributes_coverage.py`), `scripts/work_items.py` (docstring-only
correction), and the `docs/dev/` runbook/brief/diagnosis/work-item edits all classify
irrelevant.)

**Pages edited (0). Pages verified no-edit:** `grep -rn` across `docs/wiki/pages/` for
`gitattributes`, `CRLF`, and line-ending prose: zero hits — no page describes checkout
normalization or ignore rules (the 2026-08-11 sweep recorded the same for
`.gitignore`). For the `AGENTS.md` one-line citation correction ("charter D5" → the
charter's extract-don't-restate rule): `cite-don't-restate`, `charter D5`, and `D-5`
each grep to zero hits across `docs/wiki/pages/` — no page restates the corrected
label. Checked, not skipped.

---

## 2026-08-12 — scoped close-out self-update (`feat/interrogative-prompt-witness`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest;
checkpoint NOT advanced — scoped passes never honestly can, see item 65).

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 2** —
[`../../CLAUDE.md`](../../CLAUDE.md) and
[`../governance/enforcement.md`](../governance/enforcement.md). Classifier run over
the branch diff, not eyeballed.

**Pages edited (2), via the wiki-scribe subagent (one per page, author≠auditor):**
[`governance-extraction`](pages/governance-extraction.md) and
[`consistency-tracks-enforcement`](pages/consistency-tracks-enforcement.md) — both
enumerate the Claude-Code-only guard roster from `enforcement.md` §"Enforcement
reach", which grew by `interrogative_witness` (work item 87) on this branch; each
roster extended plus the by-nature-not-by-gap distinction, `[synthesis]`-tagged.

**Auditor verdicts (wiki-grounding-auditor, one per page):**
`consistency-tracks-enforcement` — 10 SUPPORTED / 0 DRIFTED / 0 UNSUPPORTED.
`governance-extraction` — 16 SUPPORTED / 1 DRIFTED / 0 UNSUPPORTED; the DRIFT was
pre-existing prose ("derives the routing from the adapter" where source and test both
name `git_hook.py`) — re-anchored to `git_hook.py` per the auditor's suggestion.
Catch-rate this run: 1 caught / 2 pages audited.

**Pages verified no-edit:** for the `CLAUDE.md` hook-list addition — its only wiki
cites are the `@import` mention in `governance-extraction` (line 49-51, unaffected)
and no page restates the hook roster (grep for `wiki-freshness-reminder` / "hook
list" across `docs/wiki/pages/`: zero hits). Checked, not skipped.

---

## 2026-08-12 — scoped close-out self-update (`fix/b1-stale-template-companions`, Epic B sprint B1a)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest;
checkpoint NOT advanced — a scoped pass never honestly can, see item 65). Drift at
check time: 14 of 75 (`python -m scripts.wiki_freshness`), well under both the
75-file block threshold and the epic's own 40-file deferral margin
(`../dev/handoffs/epic-b-design-brief.md` §"Close-out intervals") — the full pass +
`.last_ingest_sha` advance stays correctly deferred to the epic close.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 3** —
[`../../docx_to_persona_html.py`](../../docx_to_persona_html.py),
[`../../blueprints/templates.py`](../../blueprints/templates.py), and
[`../../generator.py`](../../generator.py). Classifier run over the branch diff, not
eyeballed (`tests/test_docx_to_persona_html.py`, `CHANGELOG.md`, and the
`docs/dev/{diagnosis,blast-radius,work}/` dossiers/board all classify irrelevant).

**Pages edited (1), hand-authored by the closer (no scribe/auditor pair spun up for
a one-paragraph factual correction):**
[`document-rendering`](pages/document-rendering.md) §"`.pdf` — Playwright Chromium"
— the page named `pdf_render.py:html_template_path_for` as *the* HTML-companion
resolver for the PDF path. This branch's own diff (B1a, the stale-imported-template-
companion fix) changes that: `generator.py:_render_pdf_from_json` (`:259-261`) now
calls `docx_to_persona_html.py:resolve_companion_html`, which regenerates a
companion whose sidecar-stamped `skeleton_version` predates the shipped skeleton;
`html_template_path_for` is demoted to an internal existence check
`resolve_companion_html` calls, not the entry point callers use directly. Corrected
in place, with a pointer to the diagnosis dossier. `[synthesis]` unchanged elsewhere
on the page.

**Pages verified no-edit (checked every page citing the three changed files, or the
specific new/changed symbols, by name — not assumed from the classifier alone):**

- `docx_to_persona_html` symbols (`resolve_companion_html`, `generate_companion`,
  `skeleton_version`, `companion_stamp_is_current`) — zero hits anywhere under
  `docs/wiki/pages/` before this entry's own edit. The persona-companion resolution
  subsystem is a coverage gap, not a drift case: nothing existed to go stale.
- [`deterministic-llm-boundary`](pages/deterministic-llm-boundary.md) — cites
  `docx_to_persona_html.py` as one of the 8 deterministic (no-LLM) modules and
  describes it as "emits an HTML+CSS live-preview companion." Still true; this
  branch adds a staleness-refresh path to the same deterministic module, no LLM
  call anywhere in the diff (verified: `git grep -n anthropic` over the branch's
  changed files returns nothing).
- [`code-module-map`](pages/code-module-map.md) — cites `pdf_render.py:
  html_template_path_for` in its module table as one notable function of
  `pdf_render.py`. The function still exists with its original pure-resolver
  contract (`tests/test_pdf_render.py:41-62` still asserts exactly that shape,
  unchanged by this branch) — the table doesn't claim callers use it directly, so
  it isn't made false by the routing change; left as is.
- [`corpus-to-output-reach`](pages/corpus-to-output-reach.md) — describes
  `blueprints/templates.py:preview_application_html`'s three-tier
  `composition_overrides` priority (frozen / cached / fresh JSON Resume content).
  Orthogonal to this branch: the diff changes *which HTML template file* backs a
  render, never *which JSON Resume content* is rendered.
- [`editing-and-refining`](pages/editing-and-refining.md) — cites
  `blueprints/templates.py:preview_edited_html` once, in the frontmatter source
  list only; no body claim describes its internal companion-resolution mechanism.
- [`resume-templates`](pages/resume-templates.md) — cites `docx_to_persona_html.py`
  for `extract_persona_style` (typography extraction), a different function this
  branch does not touch.
- `frontend-wizard.md:378`'s "companion editor" is the co-located preview-pane UI
  concept (`#resumePreview`/`#coverPreviewFrame`), an unrelated sense of the word —
  confirmed by reading, not assumed from the string match.

Checked, not skipped.

---

## 2026-08-12 — scoped close-out relevance check (`fix/n1-invoker-loop`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest).

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 1** —
[`../dev/RELEASE_ARC.md`](../dev/RELEASE_ARC.md). Classifier run over the full staged
diff, not eyeballed. (The pipeline script under `.claude/workflows/`, the runbook
`docs/dev/n1-baseline-pipeline.md`, the sprint-brief template and briefs under
`docs/dev/handoffs/`, `docs/dev/diagnosis/`, `docs/dev/ledger/`, `docs/dev/work/`, and
`tests/` all classify irrelevant — same classifications as the two prior n1 branches.)

**Pages edited (0). Pages verified no-edit:** the `RELEASE_ARC.md` change is a dated
amendment to §"Session models" (invoking-session model for N=1 pipeline runs = owner's
choice of Fable or Opus, stated at invocation; sprint-internal casting unchanged).
Grep over `docs/wiki/` for "Session models" / "Fable" / model-assignment prose: zero
hits outside this log's own prior entries — no page restates the session-model table
or its surrounding rules, exactly as the 2026-08-11 fold-in entry found. Checked, not
skipped.

## 2026-08-13 — scoped close-out relevance check (`fix/b1-education-render`, B1b)

**Trigger:** intra-epic sprint close-out (Epic B, B1b — 2 of 3), scoped to this
branch's own staged diff, not a full ingest. Per `epic-b-design-brief.md`
§"Close-out intervals," the full wiki pass (ingest + `.last_ingest_sha` advance) is
**deferred to the epic close** unless drift exceeds the 40-file margin —
`python -m scripts.wiki_freshness` reports **17 of 75** at this branch's tip
(pre-commit; unchanged from B1b's own predecessor sprint), well under the margin, so
that deferral stands. This entry is the still-owed scoped relevance check, not the
deferred pass.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, run over the
full staged diff — 5 of 10 changed files):** `corpus_to_json_resume.py`,
`generator.py`, `json_resume.py`, `personas/bundled/classic.html`,
`personas/bundled/spacious.html`. (`docs/dev/blast-radius/`, `docs/dev/diagnosis/`,
and `tests/` classify irrelevant, matching every prior branch's classification.)

**Pages edited (0). Pages verified no-edit** (grepped for the new/changed symbols
by name, then read the surrounding claim, not assumed from the classifier alone):

- `education_position_text`, `split_education_position`,
  `EDUCATION_FIELD_SEPARATOR`, `_collect_education`, `run_font_name` — zero hits
  anywhere under `docs/wiki/pages/`. New symbols this sprint introduces; nothing
  existed to go stale.
- [`document-rendering`](pages/document-rendering.md) — the only page citing
  `classic.html`/`spacious.html` by name (`:164`, the PDF-render fallback path) and
  `generator.py:_write_docx_from_json_resume` (`:36`, `:120`, plus
  `downloading-your-documents.md:11`). Both mentions describe *which file/function
  renders*, not education-field completeness or font-capture completeness — neither
  claim is made false by this branch (which adds a `studyType` span and a captured
  `run_font_name`, changes no routing).
- [`code-module-map`](pages/code-module-map.md) — cites
  `generator.py:_write_docx_from_json_resume` in its module table as one notable
  function; same reasoning, a name citation with no behavioral claim.
- [`deterministic-llm-boundary`](pages/deterministic-llm-boundary.md) — cites the
  companion generator's font capture (a different module,
  `docx_to_persona_html.py`, unrelated to this branch's `generator.py` proto-dict
  change).

Checked, not skipped.

## 2026-08-14 — scoped close-out self-update (`feat/ats-conformance`, Epic B sprint B2)

- **Mode:** diff, scoped to this branch's own window `b0aaed3 → HEAD` (B2
  ATS-conformance landing). **Checkpoint `.last_ingest_sha` deliberately NOT
  advanced:** it sits 64 commits behind this branch's base, so advancing it
  from a branch-scoped pass would silently absolve the un-ingested middle
  window; `scripts/wiki_freshness.py` keeps that backlog visible for the
  epic-close catch-up pass.
- **Sources read:** 17 wiki-relevant changed files (json_resume.py,
  blueprints/generation.py, blueprints/corpus/{_shared,experiences,curation}.py,
  web_infra/openapi.py, onboarding/{corpus_import,extract_experiences}.py,
  generator.py, docx_to_persona_html.py, pdf_render.py, analyzer.py,
  static/{app.js,style.css}, personas CSS ×2, plus the new
  docs/dev/board-forge-sync-review.md — classified deliberately IRRELEVANT in
  scripts/wiki_relevance.py this same branch).
- **Pages changed (7, scribe-per-page, Haiku):** career-corpus,
  importing-your-experience, document-rendering, openapi-api-reference,
  route-surface, prompt-version-discipline, tailoring-a-resume. No pages
  created; index.md entries unchanged (topics unchanged).
- **Auditor catch-rate (per-page grounding audit, Haiku, author≠auditor):**
  2 caught / 7 pages — both PRE-existing, neither scribe-introduced:
  1. DRIFTED (openapi-api-reference): route count "117 total" vs 119 at HEAD —
     re-anchored (117→119, 112→114).
  2. UNSUPPORTED (route-surface.md:235-236, pre-existing): "`proposals.py` …
     the only corpus submodule on the `anthropic` egress allowlist" — FALSE at
     HEAD: tests/test_egress_allowlist.py also lists
     blueprints/corpus/skills.py. **Left flagged, not silently rewritten**
     (loop rule); owner decision pending — suggested fix: "one of two corpus
     submodules on the allowlist (with skills.py)".
- **Deterministic gate:** scripts/check_doc_links.py OK (483 files, no broken
  links/cites); full quality gate runs at branch close.

## 2026-09-04 — `feat/install-onboarding-preflight` (diff, branch-scoped)

- **Mode:** diff, but deliberately **branch-scoped** (`main`…`HEAD`), NOT the
  checkpoint window. `.last_ingest_sha` sits at `f42b2ea` with **213 files**
  changed since — far past a steady-state increment. That backlog is item 98 /
  item 65 (the checkpoint-ratchet defect), not this branch's to absorb.
- **`.last_ingest_sha` deliberately NOT advanced.** Advancing it to HEAD would
  stamp coverage over 213 changed files when this pass read 7. That false
  advance *is* the ratchet defect, so the checkpoint stays at `f42b2ea` and the
  drift stays visible. Recorded here rather than left implied (C-0).
- **Sources read (7, this branch's own diff):** `preflight.py` (new), `app.py`,
  `pdf_render.py`, `blueprints/users.py`, `templates/index.html`,
  `docs/install.md`, `README.md`. Tests and the diagnosis dossier classify
  IRRELEVANT and were not ingested as sources (the dossier was read as
  *evidence* by the scribes, which is the intended use).
- **Pages created (1, scribe-authored, Haiku):** `machine-capability-preflight`
  — the tri-state capability probes behind `--doctor`, `--setup`, and the PDF
  gate. Scaffolded by the orchestrator (the scribe holds `Edit`, not `Write`,
  so it cannot create a file); body authored by the scribe, so author≠auditor
  still holds.
- **Pages changed (5, scribe-per-page, Haiku):** `document-rendering`,
  `troubleshooting`, `downloading-your-documents`, `non-dependency-downloads`,
  `code-module-map`. One `index.md` entry added for the new page.
- **Auditor catch-rate (author≠auditor, Haiku, 2 audit contexts / 6 pages):**
  **5 caught** — 3 DRIFTED, 2 UNSUPPORTED.
  1. DRIFTED ×3 (`machine-capability-preflight`): bare line-range cites
     (`preflight.py:16–38`, `:419–450`, `:352–367`). All three ranges were
     *correct*, but SCHEMA prefers a symbol over a line number because line
     numbers drift — re-anchored to `preflight.py:api_key_capability`,
     `preflight.py:pdf_available`, and the module docstring.
  2. UNSUPPORTED (`troubleshooting`): the page said Sartor **hides** the PDF
     option. The code *disables* it (`disabled aria-disabled="true"` plus a
     visible reason) and leaves it in the DOM — materially different UX states.
     Corrected to "greys the button out, with a note saying why".
  3. UNSUPPORTED (`code-module-map`): the new `preflight.py` row was placed in
     a table headed "The deterministic floor (P1 hardening — no LLM calls)",
     which implies membership in the **C-6 boundary list**. `AGENTS.md`
     enumerates eight modules there and `preflight.py` is not among them. The
     module *is* deterministic and stdlib-only; the row now says so explicitly
     and disclaims the governed-set membership. Same disclaimer added to the
     new page's "Determinism and stated limits" section.
- **Caught by the orchestrator, not the auditors (recorded so the catch-rate
  is not overstated):** 5 further defects in the scribe's new page — a dangling
  `[[pdf-available-design]]` backlink to a page that does not exist, a
  `drivers/package/` path typo (real path is `driver/`), `pdf_render()` for
  `render_pdf()`, an "items 100/108" attribution (108 is the gate memory
  preflight, unrelated), and a misread of the O-5 cost table that rendered the
  control/absence arms as "heads/headless".
- **Corrected in SOURCE, not just the wiki:** the audit surfaced that
  `preflight.api_key_capability`'s own docstring claimed "the value is never
  read or shown". It *is* read — testing for a non-blank key requires it. The
  docstring and the page now state the narrower, true guarantee: the value
  never reaches `detail`, `remedy`, a log, or a return value. (The first
  auditor passed this claim as SUPPORTED; it was caught on independent re-read.)
- **Deterministic gate:** dangling-backlink sweep over all 39 pages — none;
  `index.md` ↔ pages reconciled; `ruff` clean on the touched module. Full
  quality gate runs at branch close.

## 2026-09-22 — scoped close-out relevance check (`feat/install-onboarding-preflight`, CI fixes)

**Trigger:** two follow-up fixes on the same branch after PR #135's CI went red
(`ffaa29a`, `56e61f0`); scoped to those two commits' diff, not a full ingest.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`):** `app.py`,
`pyproject.toml` — both classify relevant.

**Pages edited (0). Pages verified no-edit** (grepped for the changed symbols, then read
the surrounding claim):

- `_write_api_key` / "Key saved" — one hit, `machine-capability-preflight.md` (the
  0o600-inert-on-Windows limit). Unchanged: the function's signature, mode and
  behavior are untouched; only the caller's success message now resolves the path via
  `preflight.api_key_path()` (same path, printed from the resolver to clear CodeQL
  alert #418).
- `py-modules` — one hit, `non-dependency-downloads.md` (the wheel-completeness
  widening, stated generically). Adding `preflight` to the roster is an instance of
  that same claim, not a change to it.

## 2026-09-22 — direct correction (`fix/ci-wait-required-from-protection`, item 109)

`scripts/ci_wait.py` is not classified wiki-relevant (`is_wiki_relevant()` → False), so no
scoped self-update was required. But one page stated a claim this branch made false:

- `code-module-map.md`, the `ci_wait.py` row: "(no poll loop of its own)" and the
  implied "required = gh's `--required` set" were both replaced. The row now describes
  required-from-branch-protection, pending for unregistered contexts, the bounded
  re-watch, and exit 2 on unreadable protection. The row's cites (`classify`,
  `scan_reruns`) still resolve and are unchanged. `.last_ingest_sha` not advanced
  (item 98).

## 2026-09-22 — scoped check, verified no-edit (`fix/witness-subagent-scope`, item 94)

Wiki-relevant files touched: `CLAUDE.md` (hook bullet) and `docs/governance/enforcement.md`
(stated-limits paragraph). Both add one fact: the interrogative-witness pause now skips
subagent payloads (`agent_id` present).

**Pages edited (0). Pages verified no-edit.** I grepped `docs/wiki/pages/` for
`interrogative`: two hits, `consistency-tracks-enforcement.md:138-139` and
`governance-extraction.md:135-138`. Both state only that the witness is Claude Code only by
nature. That claim is unchanged, and neither page described the old subagent limit.
`.last_ingest_sha` was not advanced (item 98).

## 2026-09-23 — scoped check, verified no-edit (`docs/epic-c-kickoff`)

Wiki-relevant files touched: `.gitignore` (adds `.isidium/` and `.agents/`) and
`docs/dev/RELEASE_ARC.md` (one execution-mode paragraph under §"Epic C"; sprint scope
unchanged).

**Pages edited (0). Pages verified no-edit.** I grepped `docs/wiki/pages/` for
`RELEASE_ARC`, `gitignore`, `epic/c-diagnostics` and `isidium`.
`engineering-workstreams.md:70-79` names Epic C only as an entry in RELEASE_ARC's epic list
(unchanged) and defers to RELEASE_ARC as authoritative. No page describes Epic C's
execution mode or the ignored directories. `diagnostics-console.md` covers the console
itself, and this branch changes no console code. `.last_ingest_sha` was not advanced
(item 98).

## 2026-09-23 — scoped close-out relevance check (`fix/dashboard-run-lock-gaps`, C1a)

**Trigger:** intra-epic sprint close-out (Epic C, C1a — 1 of 4), scoped to this branch's
own staged diff, not a full ingest. Per `epic-c-design-brief.md` §"Close-out intervals,"
the full wiki pass is **deferred to the epic close** unless drift reaches the 60 backstop
— `python -m scripts.wiki_freshness` reports **39 of 75** at this branch's tip, unchanged
from the epic-kickoff reading, well under the backstop, so the deferral stands. This entry
is the still-owed scoped relevance check, not the deferred pass.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, run over the full
staged diff):** `dashboard/templates/dashboard.html` only. (`docs/dev/diagnosis/`,
`tests/ux/regression/` classify irrelevant.)

**Pages edited (0). Pages verified no-edit.** Grepped `docs/wiki/pages/diagnostics-console.md`
for `annCollate`, `LOCK_BTN_IDS`, `acquireRunLock`, `isLocked` — one hit, the "Paid-run
single-flight lock" section (`:256-264`), which already describes `window.sartorRunLock`
as covering "the five paid-run buttons in `LOCK_BTN_IDS` (eval / tune / bootstrap /
grounding-score / collate-fixture)". That is a category count (5 entry points), not an
array-length claim, and it still holds: this branch's fix (`LOCK_BTN_IDS` gains
`annCollate`, `annCollateRunBtn` now renders disabled-at-creation from `isLocked()`, and
`run()` now honors `acquireRunLock()`'s return value) makes the collate-fixture entry
point actually behave the way the page already describes — it did not before this branch
(see `docs/dev/diagnosis/dashboard-run-lock-gaps.md`). Noting this rather than silently
passing over it: the page was describing the *intended* design before the code matched it,
so this scoped check confirms no edit is needed, not that nothing changed. `isLocked()`
and the `run()` return-value check are new implementation detail the page never described
and is not now contradicting, so leaving them undocumented is not drift. `.last_ingest_sha`
was not advanced (item 98).

## 2026-09-23 — scoped close-out relevance check (`feat/dashboard-polish`, C1b)

**Trigger:** intra-epic sprint close-out (Epic C, C1b — 2 of 4), scoped to this branch's
own staged diff, not a full ingest. Per `epic-c-design-brief.md` §"Close-out intervals,"
the full wiki pass is **deferred to the epic close** unless drift reaches the 60 backstop
— `python -m scripts.wiki_freshness` reports **40 of 75** at this branch's tip (up one
from C1a's 39), still well under the backstop, so the deferral stands. This entry is the
still-owed scoped relevance check, not the deferred pass.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, run over the full
staged diff):** `dashboard/templates/dashboard.html` only (`tests/ux/regression/`
classifies irrelevant).

**Pages edited (0). Pages verified no-edit.** Grepped `docs/wiki/pages/diagnostics-console.md`
for `read-only`, `read-write`, `Quality`, `Tuning`, `sticky`, `runLockBanner`,
`btn-pending` and `prefers-reduced-motion`. The page's "read-only" language (`:4`, `:63`,
`:143`, `:181`) is about the **Flask blueprint architecture** — `dashboard_bp` (the one
GET route in `dashboard/routes.py`) never writes, and the SSE write/spend surface lives
entirely in `blueprints/diagnostics.py`; that separation is unchanged by this branch and
still accurate. This sprint's fix (UX-3/UX-24) corrected **client-facing page copy** —
the header paragraph and Annotate intro text that told the *user* which tabs read vs.
write/spend, which had wrongly grouped the Quality tab with the pure-read tabs — a
different claim the wiki page never made (it does not describe per-tab user-facing
read/write copy at all, only the server-side route split). UX-2/UX-4/UX-5's sticky-tabs,
opaque-banner and `.btn-pending` changes are CSS/animation polish the page also does not
describe at that level of detail. No page contradicts the shipped diff. `.last_ingest_sha`
was not advanced (item 98).

## 2026-09-24 — scoped close-out relevance check (`feat/llm-call-error-capture`, C1c)

**Trigger:** intra-epic sprint close-out (Epic C, C1c — inserted ahead of C2, run 3 of 5),
scoped to this branch's own staged diff, not a full ingest. Per
`epic-c-design-brief.md` §"Close-out intervals" (restated in this sprint's own brief,
`docs/dev/handoffs/epic-c-c1c-brief.md` §"Close-out obligations"), the full wiki pass is
**deferred to the epic close** unless drift reaches the 60 backstop —
`python -m scripts.wiki_freshness` reports **40 of 75**, the identical reading recorded at
this sprint's own brief (2026-09-24, before this branch's `analyzer.py` change was
committed — the diff isn't in the committed-since-checkpoint count yet), still well under
the backstop, so the deferral stands. This entry is the still-owed scoped relevance check,
not the deferred pass.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, run over the full
staged diff):** `analyzer.py` only (`CHANGELOG.md`,
`docs/dev/blast-radius/llm-call-error-capture.md`, and
`tests/test_llm_call_error_capture.py` all classify irrelevant).

**Pages edited (0). Pages verified no-edit.** Grepped every page referencing
`_call_llm_streaming` or `llm_calls.jsonl` (`code-module-map.md`,
`deterministic-llm-boundary.md`, `llm-call-catalog.md`, `pipeline-stages.md`,
`diagnostics-console.md`) for `error_type`, `error_message`, `status`, and
`llm_calls.jsonl`/`_emit_call_log`/`_redact_error_message`. The one page describing the
telemetry record's shape, `deterministic-llm-boundary.md:64-68`, says the funnel "writes
one JSONL telemetry record per funnelled call (stamped with the call kind under the JSON
key `call`, plus `model` and `prompt_version`)" — a partial, non-exhaustive field list
("plus X, Y"), not a closed/exact-keyset claim. This sprint's two new additive fields
(`error_type`/`error_message`, present only on `status == "error"` rows) don't contradict
that sentence any more than the pre-existing `latency_ms`/`stop_reason`/cache-token fields
already left undescribed there do. No page claims the telemetry record's field set is
exhaustive, and no page describes error-row content at all, so there is nothing to
correct. `docs/wiki/pages/diagnostics-console.md:123` mentions `status == "judge_error"`
filtering — a different status value, on a different route (`_evaluate` results, not
`llm_calls.jsonl`) — and is unaffected. `.last_ingest_sha` was not advanced (item 98).

## 2026-09-24 — scoped close-out relevance check (`feat/run-detail-modal`, C2 rerun closer)

**Trigger:** intra-epic sprint close-out (Epic C, C2 rerun — run 4 of 5), scoped to this
branch's own currently-staged diff (this sprint's implementation was restored from a parked
`wip` branch and is staged but not yet committed — see
`docs/dev/handoffs/epic-c-c2-rerun-brief.md` "Sprint identity"), not a full ingest. Per
`epic-c-design-brief.md` §"Close-out intervals", the full wiki pass is **deferred to the
epic close** unless drift reaches the 60 backstop — `python -m scripts.wiki_freshness`
reports **40 of 75** (unchanged from C1c's reading; `analyzer.py`'s C1c change is the only
committed diff since the checkpoint, and this sprint's own files are still staged, not
committed, so they don't move the counter yet), still well under the backstop, so the
deferral stands. This entry is the still-owed scoped relevance check, not the deferred pass.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, run over the current
working-tree/staged file set):** `dashboard/routes.py` and
`dashboard/templates/dashboard.html` (`docs/dev/blast-radius/run-detail-modal.md`,
`docs/dev/work/BOARD.md`, `tests/test_dashboard_routes.py`,
`tests/ux/regression/test_20260924_run_detail_modal.py`, `ui_pages/dashboard_console.py`,
`ui_pages/selectors.py`, and the new work item file all classify irrelevant).

**Pages edited (0). Pages verified no-edit.** Grepped
`docs/wiki/pages/diagnostics-console.md` for `run_link`/`run-link`/`err-link`/`RUN_MODAL`/
"run detail"/`error_type`/`error_message`/`/_dashboard/api/run`/`esc(`/`escap`/`XSS`/
`innerHTML`/`cascade`/`specificity`/`.fail` — zero hits on every term. The page does not
document the run-detail modal (UX-7/UX-8) at all — it predates C2 landing, and this
sprint's own work (the new `GET /_dashboard/api/run/<run_id>` route, the run-id/error-rate
buttons, and the three closer-applied fixes: `esc()`'s attribute-context escaping, the
`.err-link` failing-state CSS-specificity correction, and the C-10 dossier's member-name
correction) has nothing to contradict or update. `.last_ingest_sha` was not advanced
(item 98).

## 2026-09-25 — scoped close-out relevance check (`feat/dashboard-copy-discovery`, C3 closer, Epic C terminal sprint)

**Trigger:** intra-epic sprint close-out (Epic C, C3 — the epic's terminal sprint, run 5 of
5). Per `epic-c-design-brief.md` §"Close-out intervals", the full wiki pass is **deferred
to the epic close** unless drift reaches the 60-file backstop — `python -m
scripts.wiki_freshness` reports **41 of 75** at this generation, still under the backstop,
so the deferral stands. This entry is the scoped relevance check the invoking session's
closer prompt asks for; the full `/wiki-self-update` pass against all of Epic C's landed
diff is explicitly **pending at epic close**, run by the invoking session, not this closer.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, run over the current
working-tree/staged file set):** `dashboard/templates/dashboard.html` classifies
**relevant**. `docs/dev/blast-radius/dashboard-copy-discovery.md`,
`docs/dev/work/BOARD.md`, `docs/dev/work/items/0116-*.md`,
`docs/dev/handoffs/dashboard-copy-discovery.md`, `tests/test_annotation_routes.py`,
`tests/test_dashboard_copy.py`, `tests/ux/regression/test_20260925_dashboard_copy_discovery.py`,
and `ui_pages/selectors.py` all classify irrelevant.

**Not verified-no-edit — drift disclosed, not silently deferred.** Unlike the C2 rerun
entry above, this is **not** a clean no-edit finding. `docs/wiki/pages/diagnostics-console.md`
§"In-app help: a ported primitive, not a shared import" (`:152-174`) documents the
`_DASH_HELP` registry as keyed only `dashPipeline` / `dashQuality` / `dashGroundedness` /
`dashTuning` / `dashAnnotate` (the 5 tab-level entries) and says nothing about the
per-tile/per-module entries this sprint's UX-9 work added (`dashTileCalls`,
`dashTileErrors`, `dashTileTrace`, `dashTileRecent`, and siblings across the Quality/
Groundedness/Tuning tabs), nor the `.tile-cell`/`TILE_LAY`/`TILE_HELP` structural pattern
(Observation 2a in `docs/dev/blast-radius/dashboard-copy-discovery.md`) that makes a
help circle a sibling rather than a nested-interactive child. The page's description is
therefore **stale, not wrong** — the tab-level mechanism it documents is still accurate,
it is merely incomplete against C3's tile-level extension of the same registry. Per the
invoking session's explicit instruction for this step ("record the classification result
... note the full pass is pending at epic close"), this closer records the gap rather than
editing the page now — editing here would pre-empt the epic-close pass's own view of the
*whole* epic's diff (C1a/C1b/C1c/C2/C3 together), and this sprint's tile-level additions are
only one piece of it. `.last_ingest_sha` was not advanced (item 98).

## 2026-09-26 — `/wiki-self-update`, Epic C close-out (scoped; checkpoint NOT advanced)

**Branch:** `feat/dashboard-copy-discovery` (Epic C terminal sprint + epic-close fixes).
**Mode:** diff, **scoped by owner decision** to Epic C's own wiki-relevant changes
(`git diff main...HEAD` + the staged epic-close fixes), not the full
`f42b2ea → HEAD` window (41 relevant files → ~35 pages, over the cap of 8; most of it
pre-epic). Owner chose "Scoped, 4 pages" at the spend boundary. **`.last_ingest_sha`
deliberately NOT advanced**: advancing it past a scoped pass would silently mark the
pre-epic drift current (the ratchet defect, item 98).

**Sources read (working tree, staged fixes included):** `dashboard/routes.py`,
`dashboard/templates/dashboard.html`, `dashboard/README.md`, `analyzer.py`
(error capture), `SECURITY.md`, `blueprints/diagnostics.py`.

**Pages changed (4):** `diagnostics-console` (two GET routes incl. `run_detail`; Tuning
and annotation are write surfaces, not "read-only"/"only"; per-tile help; new sections
on error capture + run-detail modal and on run-lock gating — corrects adversarial-review
finding R3-2 and this log's earlier "nothing to contradict" / "stale, not wrong"
entries, both of which were false); `code-module-map` (dashboard row: two GET routes,
writes in `blueprints/diagnostics.py`); `deterministic-llm-boundary` and
`llm-call-catalog` (C1c `error_type` / `error_message` on error rows). `index.md`:
diagnostics-console entry revised.

**Auditor catch-rate:** 4 pages audited (author ≠ auditor); **4 DRIFTED + 1 UNSUPPORTED
caught** — DRIFTED re-anchored (`analyzer.py:error_type` local-variable cite;
redaction-order wording; redaction "inside the finally block" → exception handlers;
`SECURITY.md §Logging` → §User data residency). UNSUPPORTED ("five paid-run buttons";
source has six, and grounding-score is CPU-only) — pre-existing text stale since C1a;
surfaced to the owner, who chose "Correct it"; corrected, with the per-tab-only lock
qualification (item 117). Structural lint on the 4 pages: links, backlinks, index —
clean.

## 2026-09-27 — wiki-relevance check, `fix/sqlalchemy-2-1-mypy-drift` (verified no-edit)

`db/migrations/_sqlite_check_constraint.py` classifies wiki-relevant; the other touched
files do not. The change adds a type annotation (`schema_version: int`) and changes no
behaviour. `grep` for `_sqlite_check_constraint` across `docs/wiki/pages/` finds nothing;
the two `schema_version` hits (`diagnostics-console.md:75`, `eval-harness.md:18`) are the
eval-result record schema, not this migration helper. **Verified no-edit.**
`.last_ingest_sha` not advanced.

## 2026-09-27 — wiki-relevance check, `feat/docs-ia-design` (verified no-edit)

`docs/dev/docs-ia-design.md` (new) and `docs/dev/documentation-architecture.md` (header-only
pointer + dated correction) classify wiki-relevant; the other touched files
(`docs/dev/reviews/2026-09-docs-ia/**`, `docs/dev/work/**`, the ledger row) do not. The
design doc describes a *future* tree, ladders and lints — nothing it proposes exists yet, so
no page can describe it without asserting beyond source. The one wiki cite of
`documentation-architecture.md` (`pages/openapi-api-reference.md:126`) points at the L0–L3
layering, which this branch leaves unchanged. `grep` for `docs/user`, `docs-ia-design` and
`meta.json` across `docs/wiki/pages/` finds nothing. **Verified no-edit.** `.last_ingest_sha`
not advanced. The D2 split (file moves) is where wiki pages will need edits.

## 2026-09-28 — scoped `/wiki-self-update`, `feat/docs-split` (Epic D D2)

**Mode:** scoped to this branch's own diff (`epic/d-docs-ia`...`feat/docs-split`), not the
`.last_ingest_sha` window. **`.last_ingest_sha` not advanced.**

- **Mechanical, done by `scripts/docs_move.py`** (not by the scribe): link and exact-path
  rewrites in 20 wiki pages plus `index.md`, `overview.md` and `SCHEMA.md`, following the moves
  to `docs/user/`, `docs/dev/` and `docs/dev/archive/`. `SCHEMA.md:103`'s blanket
  user-audience rule was hand-edited to `docs/user/`.
- **Semantic sources:** `scripts/project_docs_to_mdx.py` (now registry-driven),
  `scripts/doc_registry.py` (new), `scripts/check_doc_frontmatter.py`,
  `scripts/check_doc_links.py`, `scripts/docs_move.py` (new) and `blueprints/assistant.py`
  (`_path_audience` prefix). A grep over `pages/` for each symbol found one cited claim:
  `pages/code-module-map.md:151`.
- **Page changed (1):** `code-module-map`. The projector row was rewritten: the registry, not
  a header scan, decides what ships. A `scripts/doc_registry.py` row was added. The
  `route-surface`, `using-the-assistant` and `engineering-workstreams` pages cite
  `blueprints/assistant.py` for its route only, so they need no edit.
- **Audit (author ≠ auditor):** `wiki-grounding-auditor` ruled 10 SUPPORTED / 0 DRIFTED /
  0 UNSUPPORTED. **Catch-rate 0/1.**
- **Structural check** (backlinks, cite-file existence with basename resolution, index
  agreement): 39 pages, 0 errors.

## 2026-09-29 — scoped `/wiki-self-update`, `feat/user-docs` (Epic D D3, user half)

**Mode:** scoped to this branch's own diff (`epic/d-docs-ia`...`feat/user-docs`), not the
`.last_ingest_sha` window. **`.last_ingest_sha` not advanced.**

- **Semantic sources:** `analyzer.py` (`AVATAR_PROMPT_VERSION` bump, `AVATAR_SYSTEM_PROMPT`
  wording), `static/app.js` (`_HELP_REGISTRY` copy + new `panelPipeline` entry),
  `templates/index.html` + `dashboard/templates/dashboard.html` (assistant strings, Pipeline
  hint), `scripts/doc_registry.py`, `scripts/wiki_relevance.py`,
  `scripts/build_bundled_templates.py` (docstring), and the `docs/user/**` / `docs/dev/**`
  guides.
- **Line-shift check:** wiki pages cite these files by symbol, not line number. A scan for
  `analyzer.py:N` / `static/app.js:N` / `templates/index.html:N` cites past each edit point
  found 0, so the branch's line shifts cause no drift.
- **Page changed (1):** `prompt-version-discipline`. The quoted `AVATAR_PROMPT_VERSION`
  value is updated `"2026-07-08.1"` → `"2026-09-29.1"` (scribe, one-token edit).
- **Verified no-edit:**
  - `recruiter-pipeline-tab`: "read-only board" is still true of the board; status changes
    in the details, as `:68-71` says.
  - `frontend-wizard`: the help mechanism is unchanged; only registry entries were added.
  - `using-sartor`: its help section is generic.
  - `using-the-assistant`: it doesn't quote the changed intro.
  - `editing-and-refining`: it already describes the surgical Refine.

  The wiki's own lowercase `sartor` stays out of scope (item 2 exclusion).
- **Audit (author ≠ auditor):** `wiki-grounding-auditor` ruled 13 SUPPORTED / 0 DRIFTED /
  0 UNSUPPORTED. **Catch-rate 0/1.**
- **Structural check** (backlinks, index agreement) plus `scripts/check_doc_links.py`: 39
  pages, 0 errors; links OK across 565 files.

## 2026-09-29 — checkpoint-advancing `/wiki-self-update`, `feat/user-docs` (Epic D D3)

**Mode:** diff, window `f42b2ea`→`ca17897` (173 commits: the tail of Epics B and C, plus Epic D
D1–D3). **Why now:** the merge-blocking freshness gate (`tests/test_wiki_freshness_gate.py`)
failed at D3 close-out. It counted 78 wiki-relevant files changed since the checkpoint,
against a block threshold of 75. That's item 98's mechanism: the scoped close-out passes
(B1a, B2, preflight, Epic C, D2, D3) each fixed their own pages, and none advanced the
checkpoint. The owner authorized the pass with a page cap raised to 11 (~22 Haiku calls).
**`.last_ingest_sha` advanced to `ca178977474ee7bc8d88be2d7edac67d71f24d9a`.**

- **Triage:** a read-only pass over the 38 pages that cite a changed file. 11 had a concrete
  stale claim; 27 were verified no-edit (e.g. document-rendering, deterministic-llm-boundary,
  llm-call-catalog, machine-capability-preflight, troubleshooting, frontend-wizard, the user
  guides).
- **Pages changed (11):**
  - `code-module-map`: the `app.py` row (392 lines; `_run_setup` / `_prompt_for_api_key` /
    `_write_api_key`, `--setup`/`--doctor`); the `json_resume.py` symbols (`APPROVED_FONTS`,
    `map_to_approved_font`, `needs_month_precision`, `education_position_text`); the
    `scripts/gate.py` memory preflight; blueprint decorator counts 118 / `applications.py` 22.
  - `route-surface`: 392 lines, 120 decorators (new `dashboard/routes.py:run_detail`).
  - `openapi-api-reference`: 120 total / 115 undecorated. This also fixed a pre-existing
    112-vs-114 disagreement on the same page.
  - `project-self-assessment` and `engineering-workstreams`: 392 lines. The latter's blueprint
    total is 117 → 118.
  - `eval-harness`: `PROMPT_VERSION` `2026-08-14.1`.
  - `consistency-tracks-enforcement` and `governance-extraction`: `block_subagent_git_stash`
    added to the Claude-Code-only guard list.
  - `diagnostics-console`: Tuning no longer called a read-only scaffold (`POST /api/tune/run`).
  - `pipeline-stages`: the B2 month hard block (422) before the Generate branches.
  - `corpus-to-output-reach`: a third active-only chokepoint
    (`blueprints/applications.py:_build_experience_summary_targets`, item 75).
- **Audit (author ≠ auditor):** six `wiki-grounding-auditor` runs.
  - Verdicts: 84 SUPPORTED / 4 DRIFTED / 0 UNSUPPORTED.
  - One DRIFTED was accepted: `engineering-workstreams` 117. The auditor proposed 120; the
    orchestrator applied 118, because the sentence counts `blueprints/` only.
  - Three DRIFTED were rejected on direct measurement:
    - "`app.py` is 393 lines": `wc -l` gives 392, and the file ends in a single newline.
    - "`applications.py` has 23 routes": the 23rd `applications_bp.route` match is the docstring
      at `blueprints/applications.py:15`, not a decorator.
    - "118 → 119": follows from the previous point.
  - One scribe error was caught by the orchestrator before audit: `route-surface` "~346-line"
    was corrected to 392.
  - **Catch-rate:** 2 real errors caught / 11 pages (the 1 accepted DRIFTED + the 1
    orchestrator catch).
- **Not done:** the new-concept coverage gaps went to D4's wiki item via the D3 handoff:
  - keyless-client refusal (`LLMConfigurationError`);
  - education degree + field rendering (`education_position_text`, the reversed
    `area`/`studyType` mapping);
  - the docs IA split.

  The `route-surface` egress-allowlist line still awaits the owner (2026-08-14 entry).
  Auditor side-note, not a wiki issue: the code comment at `db/build_context.py:92` still
  says "two chokepoints".
- **Structural check** (backlinks, index agreement) plus `scripts/check_doc_links.py`: 39
  pages, 0 errors; links OK across 565 files.

## 2026-09-30 — `/wiki-self-update`, scoped (`feat/dev-docs`, Epic D D3 dev half)

- **Mode:** diff, scoped to this branch's own window `f0e1b5f..e836886`. It is **not**
  checkpoint-advancing: `.last_ingest_sha` stays at `ca17897`.
- **Sources read:** the 19 wiki-relevant changed paths. They are `AGENTS.md`, `CLAUDE.md`,
  `CONTRIBUTING.md`, `README.md`, `vision.md`, `dashboard/README.md`,
  `docs/governance/enforcement.md`, and these in `docs/dev/`: `architecture.md`,
  `diagnostics.md`, `documentation-architecture.md`, `GROUNDING_METRIC.md`,
  `maintainer-lane.md`, `nursery.md`, `PRODUCT_SHAPE.md`, `README.md`, `RELEASE_ARC.md`,
  `RELEASE_CHECKLIST.md`, `system-model.md` and `tooling.md`.
- **Pages changed (3):**
  - `code-module-map`: the `ci_wait.py` row now cites `docs/dev/maintainer-lane.md` step 4
    (the close-out moved out of AGENTS.md). The stale "architecture doc names `scrape_url()`"
    note is removed, because the architecture module map now names the real symbols.
  - `diagnostics-console`: four tabs are now five, and the right-hand drawer is now the inline
    `#detailPanel`. The Related section links the new `docs/dev/diagnostics.md`.
  - `governance-extraction`: a dated O-2 follow-on under the AGENTS.md-shape decision.
- **Verified no-edit** for the other 16 sources. The wiki references them by name only (D5),
  or cites sections that didn't change. A grep for every stale claim this branch fixed found
  no other page.
- **Auditor catch rate:** 0 of 3 pages (0 DRIFTED, 0 UNSUPPORTED; author ≠ auditor on every
  page).
- **Structural check:** no new `[[backlinks]]`, no pages created, index unchanged.
  `scripts/check_doc_links.py` is OK across 574 files, and `wiki_freshness.py` is OK (19
  changed, under the 75-file threshold).

## 2026-10-01 — `/wiki-self-update`, checkpoint-advancing (`feat/docs-assets-enforcement`, Epic D D4)

- **Mode:** diff, window `ca17897..3798e2d` (the D3 and D4 changes). **Checkpoint advanced**
  to `3798e2d18a8a269128ebb9042f2e1988146543cf`. Owner-authorized spend: 8 pages, about 16
  Haiku calls.
- **Line cites:** the wiki cites almost entirely by symbol. The 4 `path:line` cites in all
  pages were checked against HEAD (`dashboard.html:135–137`, two `pyproject.toml`,
  `web_infra/openapi.py:138`): unchanged, no re-anchor. No page cites a symbol this window
  removed (`list_tracked_files`, the old `_prose_cache`).
- **Pages created (3)**, the coverage gaps handed on from `user-docs`:
  `keyless-client-refusal`, `education-degree-field-rendering` and
  `docs-information-architecture`. The scribe can only edit, so it returned each new page's
  text and the orchestrator wrote the files. The only orchestrator edits were link paths
  (stray `:N` suffixes in link URLs, and wrong `../` depths).
- **Pages updated (5):** `diagnostics-console` and `frontend-wizard` (help bubbles now link
  to their docs section); `using-the-assistant` (plain answers can draw on the accessibility
  page); `code-module-map` (four new docs-toolchain scripts, and the projector's stamp and
  image rewrite); `governance-extraction` (each charter clause has its own heading).
- **Backlinks:** reconciled both ways for the new pages: `llm-call-catalog`,
  `deterministic-llm-boundary`, `troubleshooting`, `llm-wiki-design`,
  `governance-extraction`, `code-module-map`, `openapi-api-reference`, plus the
  `document-rendering` and `career-corpus` links the education scribe added.
  `index.md` lists the three new pages.
- **Auditor catch rate (author ≠ auditor on every page):** 5 DRIFTED caught across 8 audited
  pages, 0 UNSUPPORTED reported:
  - `governance-extraction`: a pre-existing quote attributed to "Evidence base"; it sits in
    "What this is". Re-anchored.
  - `frontend-wizard`: the entry-shape list omitted `tip`. Fixed. The same audit showed the
    code's own registry comment lacked `learnMore`, fixed in `3798e2d`.
  - `education-degree-field-rendering`: two line cites off by a few lines. Re-anchored.
  - `docs-information-architecture`: "words" vs the design's "tokens". The page keeps
    "words", which is what the shipped lint counts, and notes the design's term.
- **Orchestrator catches before the audit (scribe claims removed):** on
  `docs-information-architecture`, "the projector reads the moved-paths map" (it doesn't:
  only `check_doc_links.py` does) and a 5.9 description comparing two published docs (it
  compares wiki pages with published docs).
- **Structural check** (backlinks resolve, audience tags, index and pages agree): 42 pages,
  0 ERROR. 32 one-way-link WARNs are all pre-existing, none on the new pages.
  `scripts/check_doc_links.py` is OK across 584 files.

## 2026-10-03 — scoped relevance check, no page edit (`chore/agent-doc-drift`)

- **Wiki-relevant source touched (1):** `SECURITY.md`, the `route-security-lint` sentence
  (retired `.claude-plugin/hooks/` path replaced by the guard module and its dispatcher).
- **Verified no-edit:** `grep` over `docs/wiki/` for `SECURITY.md` and `claude-plugin/hooks`
  finds `governance-extraction` and `diagnostics-console`, which cite the file by name and
  §User data residency only. Neither cites the changed sentence. The other touched files
  (`agents/wiki-scribe.md`, `commands/wiki-self-update.md`, a new test) are not wiki-relevant
  per `scripts/wiki_relevance.py`.
- **No scribe or auditor run, no checkpoint advance** (scoped passes never advance it).

## 2026-10-05 — scoped relevance check, one row edited (`fix/hook-guard-false-blocks`)

- **Wiki-relevant sources touched (2):** `CONTRIBUTING.md` (the git-native hooks section is no
  longer optional for a local gate) and `docs/dev/maintainer-lane.md` (close-out step 1 names
  `python -m scripts.gate --result`). **Verified no-edit:** `governance-extraction` and
  `non-dependency-downloads` cite both files by name only, not the changed sentences.
- **Edited, though the classifier missed it:** `code-module-map`'s `scripts/gate.py` row
  described the memory preflight as first and had no result file. `scripts/gate.py` is
  classified wiki-irrelevant by `scripts/wiki_relevance.py` although 26 wiki lines cite it;
  filed as item 153. The orchestrator wrote the row; `wiki-grounding-auditor` (separate
  context) found 7/7 claims SUPPORTED, and its line citations were spot-checked against
  `scripts/gate.py`.
- **No scribe run, no checkpoint advance** (scoped passes never advance it).

## 2026-10-06 — scoped wiki-self-update, one page edited (`fix/console-run-lock-hardening`)

- **Mode:** scoped to this branch's own diff (`main...HEAD`). **No checkpoint advance**:
  scoped passes never advance it.
- **Wiki-relevant sources touched (4):**
  - `analyzer.py`: `_HEADER_VALUE_PATTERN`.
  - `blueprints/diagnostics.py`: `_RUN_SLOT`, `_single_flight_sse`, and a 409 on the four SSE
    run routes.
  - `dashboard/routes.py`: `_iter_jsonl`, `_parse_date` in aware UTC, and the `run_detail`
    run-id prefilter.
  - `dashboard/templates/dashboard.html`: the owner-token `sartorRunLock` and the
    `dashFilters` copy.
- **Edited (1 page):**
  - `diagnostics-console`: two passages said the lock was client-only with "no server-side
    lock (work item 117)". `wiki-scribe` (Haiku) rewrote them.
  - `index.md`: the orchestrator rewrote the one-liner ("per-tab run lock").
- **Verified no-edit:**
  - `llm-call-catalog` and `deterministic-llm-boundary`: the redaction descriptions still
    hold.
  - `code-module-map` and `route-surface`: no affected claim.
  - Every wiki cite into the four files is symbol-anchored, so this branch's line shifts break
    none.
- **Audit (`wiki-grounding-auditor`, separate context):** 27 SUPPORTED, 0 DRIFTED, 1
  UNSUPPORTED.
  - The UNSUPPORTED claim was "Paid-run buttons (… grounding-score …)". Grounding-score is
    CPU-only, per the `annotation_score_grounding` docstring.
  - The phrase predates this branch; the scribe kept it.
  - The owner chose to reword it to "Long-running-run buttons … all paid except
    grounding-score".
  - **Catch-rate:** 1 of 1 page audited.
- **Structural check:** 42 pages and 0 real ERROR. Two checker hits (`dashboard.html:135–137`
  as link text, and `[[wikilink]]` inside backticks) are identical on `main` and are artifacts,
  not defects. No orphans. 85 sources have changed since checkpoint `3798e2d` (expected).
  **Gate verdict: PASS.**

## 2026-10-07 — scoped wiki-self-update, one page edited (`fix/python-direct-hooks-plan-gate`)

- **Mode:** a scoped branch pass over `b5c9ddf...HEAD`. The checkpoint is **not** advanced
  (`.last_ingest_sha` stays `3798e2d1`). The owner authorized about 2 Haiku calls.
- **Wiki-relevant changes in the diff (7):** `AGENTS.md`, `CLAUDE.md`, `CONTRIBUTING.md`,
  `SECURITY.md`, `docs/dev/tooling.md`, `docs/governance/enforcement.md`, `scripts/doc_lints.py`.
  All `hooks/*.sh` were deleted. Every settings.json hook is now `python3 … hook.py <name>`.
- **Edited (1 page):**
  - `route-surface` (line 66): it said `route_security_lint.py` runs "via
    `hooks/edit-write-dispatcher.sh`", a deleted file. `wiki-scribe` (Haiku) re-pointed it to
    the `edit-write-dispatcher` hook (`scripts/enforcement/adapters/hook.py` →
    `claude_dispatcher.py`). The orchestrator checked the diff: one line, links in the page's
    `../../../` style.
- **Verified no-edit:**
  - `consistency-tracks-enforcement`: the enforcement-reach passage still holds (the plan gate
    is Claude-only, as before), and it cites `enforcement.md` §"Enforcement reach", which this
    branch did not change.
  - `docs-information-architecture`: the 5.5 roster-lint line is generic and still accurate.
  - `code-module-map`: the `doc_lints.py` row is unaffected by the one-line hook-name
    derivation change, and the page does not enumerate `scripts/enforcement/` modules.
  - Every other cite into the four root docs is a D5 pointer to a section this branch did not
    touch.
- **Audit (`wiki-grounding-auditor`, separate context):** 15 SUPPORTED, 0 DRIFTED, 0
  UNSUPPORTED. **Catch-rate:** 0 of 1 page audited.
- **Structural check:** `scripts/check_doc_links.py` reports 613 tracked markdown files with no
  broken links or cites. No `[[backlink]]` changed and no page was added or removed, so there
  is no orphan or index change. **Gate verdict: PASS.**

## 2026-10-08 — scoped wiki-self-update, two pages edited (`fix/heredoc-escape-guard`)

- **Mode:** a scoped branch pass over `main...HEAD`. The checkpoint is **not** advanced
  (`.last_ingest_sha` stays `3798e2d1`). The owner authorized about 4 Haiku calls.
- **Wiki-relevant changes in the diff (3):** `CLAUDE.md`, `docs/dev/tooling.md`,
  `docs/governance/enforcement.md`. A new Claude-Code-only Bash guard,
  `block-doubled-backslash` (item 142), takes the Bash dispatcher from five guards to six and
  the enforced blocker rules from 12 to 13.
- **Edited (2 pages)** by `wiki-scribe` (Haiku). Each adds `block_doubled_backslash` by bare
  name to the page's enumeration of Claude-Code-only guards:
  - `consistency-tracks-enforcement` (line 139). **The scribe also removed the existing
    `block_subagent_git_stash.py:claude_check` cite**, which was outside its brief. The
    orchestrator restored that cite with a separate `Edit`, so the net change is the addition
    only. That cite is one of the wiki citations `scripts/wiki_relevance.py` derives its
    override list from.
  - `governance-extraction` (line 151). One clause; the diff was checked.
- **Bare name, not a path cite**, so `scripts/wiki_relevance.py` `RELEVANT_OVERRIDES` (a gated
  surface) stays untouched.
- **Verified no-edit:** `docs-information-architecture`. Its `tooling.md` and `enforcement.md`
  mentions are generic, and still accurate.
- **Audit (`wiki-grounding-auditor`, a separate context per page):**
  - `consistency-tracks-enforcement`: 8 SUPPORTED, 0 DRIFTED, 0 UNSUPPORTED.
  - `governance-extraction`: 5 SUPPORTED, 1 DRIFTED, 0 UNSUPPORTED. The drift flag (line 96,
    "Follow-on (2026-09-30 …)" against `maintainer-lane.md`'s "2026-09-28") was checked by the
    orchestrator and is a **false positive**: 2026-09-28 is the date of owner decision O-2,
    and 2026-09-30 is when the move landed (`9e41c70`, per `git log`). Left unchanged.
  - **Catch-rate:** 1 flagged, 0 confirmed, over 2 pages audited.
- **Structural check:** `scripts/check_doc_links.py` reports 619 tracked markdown files with no
  broken links or cites. No `[[backlink]]` changed and no page was added or removed, so there
  is no orphan or index change. **Gate verdict: PASS.**

## 2026-10-08 — scoped wiki-self-update, two pages edited (`fix/bash-tool-transport`)

- **Mode:** a scoped branch pass over `38cec69..HEAD` (`b0e9599`). The checkpoint is **not**
  advanced (`.last_ingest_sha` stays `3798e2d1`). The owner authorized about 4 Haiku calls.
- **Wiki-relevant changes in the diff (3):** `CLAUDE.md`, `docs/dev/tooling.md`,
  `docs/governance/enforcement.md`. A new Claude-Code-only Bash guard,
  `block-long-bash-command` (item 158), takes the Bash dispatcher from six guards to seven and
  the enforced blocker rules from 13 to 14. Item 157 (`MSYS=noglob`) was falsified, with no
  page impact.
- **Edited (2 pages)** by `wiki-scribe` (Haiku). Each adds `block_long_bash_command` by bare name
  to the page's enumeration of Claude-Code-only guards:
  - `consistency-tracks-enforcement` (line 139);
  - `governance-extraction` (line 151).

  Both briefs said to keep the existing `block_subagent_git_stash.py:claude_check` cite. The
  orchestrator checked both diffs word by word: the change is the addition only.
- **Bare name, not a path cite**, so `scripts/wiki_relevance.py` `RELEVANT_OVERRIDES` (a gated
  surface) stays untouched.
- **Verified no-edit:** `docs-information-architecture`. Its `tooling.md` and `enforcement.md`
  mentions are generic, and no wiki page carries a guard or rule count.
- **Audit (`wiki-grounding-auditor`, a separate context per page):**
  - `consistency-tracks-enforcement`: 31 SUPPORTED, 0 DRIFTED, 0 UNSUPPORTED.
  - `governance-extraction`: 20 SUPPORTED, 0 DRIFTED, 0 UNSUPPORTED. Line 96's date pair, a
    false positive last pass, was passed in as context and not re-flagged.
  - **Catch-rate:** 0 flagged over 2 pages audited.
- **Structural check:** `scripts/check_doc_links.py` reports 622 tracked markdown files with no
  broken links or cites. No `[[backlink]]` changed and no page was added or removed, so there
  is no orphan or index change. **Gate verdict: PASS.**

## 2026-10-09 — wiki-relevance check, verified no-edit (`fix/test-reliability`)

- **Mode:** a branch close-out check, with no scribe or auditor run. The checkpoint is **not**
  advanced (`.last_ingest_sha` unchanged).
- **Wiki-relevant changes in the diff (1):** `static/app.js`, per `is_wiki_relevant()` over
  `git diff --name-only main`. The notes textarea's blur handler in `_showApplicationDetail` now
  saves only a change (item 155).
- **Verified no-edit:**
  - `grep -rniE "_showApplicationDetail|appDetail|save-on-blur|saved on blur|on blur|notes.*blur|blur.*notes|Notes saved" docs/wiki/pages`
    finds one hit, `frontend-wizard.md:38`. It names `_showApplicationDetail` only as the modal
    that a Pipeline card click opens.
  - No page describes the notes save, its toast, or blur behavior.
  - `route-surface.md:253` lists the `/notes` route, and the route is unchanged.
- **Freshness gate:** `python scripts/wiki_freshness.py` gave
  `OK (27 file(s) changed since the last ingest (< 75-file block threshold))`.

## 2026-10-10 — wiki-relevance check, verified no-edit (`test/assertion-strength`)

- **Mode:** a branch close-out check, with no scribe or auditor run. The checkpoint is **not**
  advanced (`.last_ingest_sha` unchanged).
- **Wiki-relevant changes in the diff (0):** `is_wiki_relevant()` returns `False` for all 14
  paths in the branch's diff against `main`: five test modules (including the new
  `tests/test_ux_toast_wait_gate.py`), `CHANGELOG.md`, the diagnosis dossier, the ledger
  file, `BOARD.md`, four work items and this log. No product file changed.
- **Freshness gate:** `python scripts/wiki_freshness.py` gave
  `OK (27 file(s) changed since the last ingest (< 75-file block threshold))`.

## 2026-10-11 — scoped self-update pass (`fix/frozen-composition-staleness`)

- **Mode:** a branch close-out **scoped** pass over this branch's own diff (`main...HEAD`,
  `76f7a44` → `7e778fa`), owner-authorized spend. The checkpoint is **not** advanced
  (`.last_ingest_sha` unchanged; scoped passes never advance it).
- **Wiki-relevant changes in the diff (9):** `blueprints/applications.py`,
  `blueprints/generation.py`, `corpus_to_json_resume.py`, `hardening.py`, `static/app.js`,
  `templates/index.html`, `docs/dev/architecture.md`, `docs/user/iterating.md`,
  `docs/user/walkthrough.md` (per `is_wiki_relevant()`).
- **Pages changed (5, none created):** `context-set-contract` (`compose_corpus_edits`,
  `inputs_digest`, staleness, `carry_edits`), `corpus-to-output-reach` (staleness detection,
  the touch route), `frontend-wizard` (stale rail lock, notices, the Step-6 follow-up button,
  typed edits), `route-surface` (the touch route, the 409, new response fields),
  `iteration-audit-chain` (typed edits carried or discarded). One `wiki-scribe` and one
  `wiki-grounding-auditor` per page (author ≠ auditor). `index.md` unchanged: the five topic
  lines still describe their pages.
- **Auditor catch-rate: 4 caught on 5 pages** (2 DRIFTED + 2 UNSUPPORTED).
  - DRIFTED, re-anchored: `context-set-contract` said `frozen_composition_doc` had three call
    sites (six at HEAD, by grep); `corpus-to-output-reach`'s `(line 2783)` now names
    `draft_application_experience_summaries`.
  - UNSUPPORTED, corrected with owner approval: `iteration-audit-chain` said
    `composition_is_stale` "walks the ancestry" (it compares digests on the current context);
    `frontend-wizard` said typed edits come from the resume payload (they come from the
    generate response's `edited_resume_text`).
- **Missed by the auditor, caught in orchestrator review (3), corrected with owner approval:**
  all on `frontend-wizard`. The scribe filed the follow-up questions under "Step 2 — Clarify"
  (they are in Step 6's `#panelOutput`) with a wrong default label and an invented
  accept/discard banner; "Staleness detection on submit" named `/api/generate` (it is
  `/api/generate/stream`) and an invented template-edit 409 path; "Staleness guard" said
  Career Corpus edits stale an approval, which is the opposite of the code and the owner's
  decision. The auditor marked the Step-2 placement SUPPORTED. **Retune signal:** on a long
  client-side page the auditor checked symbols exist, not what the scribe said they do.
- **Gates:** scoped `/wiki-lint` ERROR checks (backlinks, links, `path:line` within file,
  index presence) over the five pages: no ERROR. `scripts/check_doc_links.py`: 633 files, no
  broken links or cites. `scripts/wiki_freshness.py`:
  `OK (35 file(s) changed since the last ingest (< 75-file block threshold))`.

## 2026-10-12 — scoped self-update pass (`fix/regenerate-persistence`)

- **Mode:** a branch close-out **scoped** pass over this branch's own diff (`main...HEAD`,
  `cfab8e0` → `5db5d75`), with owner-authorized spend. The checkpoint is **not** advanced
  (`.last_ingest_sha` unchanged; scoped passes never advance it).
- **Wiki-relevant changes in the diff (4):** `db/persist_run.py`, `blueprints/generation.py`,
  `static/app.js`, `templates/index.html` (per `scripts/wiki_relevance.py`).
- **Pages changed (3):**
  - `application-audit-chain`:
    - `iteration`/`parent_run_id` are set once and never updated;
    - `_persist_selected_bullets` replaces the run's rows and skips duplicates within a result;
    - proposed-bullet text dedupe;
    - the cover letter is written only when the result has one;
    - `persist_failed`.
  - `route-surface`: `persist_failed` on both generate routes.
  - `frontend-wizard`: `#persistFailedNotice`.

  One `wiki-scribe` and one `wiki-grounding-auditor` ran per page (author ≠ auditor).
  `index.md` is unchanged: the three topic lines still describe their pages.
- **Verified no-edit:**
  - `pipeline-stages` ("persisted … a no-op for file-only contexts" still holds);
  - `iteration-audit-chain` (covers `carry_edits` only);
  - `corpus-data-model` (the retire-not-delete rationale still holds);
  - `generation-and-grounding` (describes the prompt, not the persist).
- **Auditor catch-rate: 0 caught on 3 pages.**
- **Caught in orchestrator review (3), none by the auditor:**
  - `route-surface`: the scribe cited `generation.py:1232` and `:1546` by line number.
    Re-anchored to the `run_generation` / `run_generation_stream` symbols before the audit,
    since line cites rot.
  - `frontend-wizard`: the new sentence split "A resumed application … needs neither" from
    the two notices it referred to. Moved after it before the audit.
  - `application-audit-chain`: the scribe wrote that the columns are "defined for future
    expansion". No source states an intent. The auditor marked it SUPPORTED. Corrected with
    owner approval to the observable fact (set once at creation in
    `build_context_set_from_db`, never updated).
- **Retune signal:** repeats the previous pass's. The auditor checked that symbols exist, not
  whether the scribe's characterization (here, an intent) is sourced, even when told to flag
  intent claims.
- **Gates:**
  - Scoped ERROR checks (backlinks resolve, `path:line` within file, index presence) over
    the three pages: no ERROR.
  - `scripts/check_doc_links.py`: 637 files, no broken links or cites.
  - `scripts/wiki_freshness.py`: `OK (36 file(s) changed since the last ingest (< 75-file
    block threshold))`.

## 2026-10-12 — scoped self-update pass (`fix/regenerate-keeps-cover-letter`)

- **Mode:** a branch close-out **scoped** pass over this branch's own diff (`82f656b` →
  `429ff43`), with owner-authorized spend. The checkpoint is **not** advanced
  (`.last_ingest_sha` unchanged; scoped passes never advance it).
- **Wiki-relevant changes in the diff (4):** `hardening.py`, `blueprints/generation.py`,
  `static/app.js`, `templates/index.html` (per `scripts/wiki_relevance.py`).
- **Pages changed (4):**
  - `context-set-contract`: the typed letter edit and the letter snapshot across a generate;
    the `carry_edits` paragraph.
  - `iteration-audit-chain`: the `last_generated_cover_letter` and `edited_*` bullets;
    `_typed_edits_disposition` (a typed résumé edit decides carry/discard); `_clear_run_edits`
    (résumé edit only); both routes echo `edited_cover_letter_text`.
  - `frontend-wizard`: `_renderOutput` fills the cover-letter editor from
    `edited_cover_letter_text`; the notice is about the résumé edits.
  - `route-surface`: `edited_cover_letter_text` and `cover_letter_preview` on both generate
    routes.

  One `wiki-scribe` and one `wiki-grounding-auditor` ran per page (author ≠ auditor).
  `index.md` is unchanged: the topic lines still describe their pages.
- **Verified no-edit:**
  - `pipeline-stages` (its sentence that the cover-letter route's update lets "subsequent
    résumé refinements preserve the letter" was false before this branch and is true now);
  - `code-module-map` (lists symbols, not behavior);
  - `generation-and-grounding` (typed edits as grounding material, not their lifecycle).
- **Auditor catch-rate: 1 caught on 4 pages** (`iteration-audit-chain`: the opening sentence of
  the `edited_cover_letter_text` bullet omitted the `carry_edits` condition).
- **Caught in orchestrator review (5), not by the auditor:**
  - `context-set-contract`: the scribe wrote that `edited_resume_text` is "cleared on every
    generate". It is kept under `carry_edits=True`. Corrected before the audit.
  - `route-surface`: the new `cover_letter_preview` clause sat in front of a parenthetical
    that belonged to the field list. Moved after it before the audit.
  - `route-surface`: "the typed letter edit that generate did not consume". Under
    `carry_edits` with a produced letter the edit is read and kept. The auditor marked it
    SUPPORTED on the stated evidence that "the LLM calls never receive
    `edited_cover_letter_text`", which is false (`analyzer._current_cover_letter_draft`
    reads it as the draft). Reworded after the audit.
  - `iteration-audit-chain`: the scribe wrote that a typed letter edit is "not affected by
    carry/discard". `carry_edits` is passed to `resolve_cover_letter_after_generate`. It also
    omitted that `carry` now needs a typed résumé edit, and kept "the non-streaming route also
    echoes" (the stream's `done` payload echoes the same fields). Corrected before the audit.
  - `iteration-audit-chain`: a rotted `lines 2152–2155` cite was flagged by the scribe and
    left. Replaced with the symbol.
- **Retune signal:** repeats the two previous passes'. The auditor checked that symbols and
  lines exist and that the page matched the scribe's own framing, not whether a behavior
  claim holds on the branch the code can take (here, `carry_edits`), and it accepted a
  claim on evidence that the source contradicts.
- **Gates:**
  - Backlinks in the four touched pages all resolve; no page created or removed, so the index
    is unchanged: no ERROR.
  - `scripts/check_doc_links.py`: 641 files, no broken links or cites.
  - `scripts/doc_lints.py`: 0 blocks.
  - `scripts/wiki_freshness.py`: `OK (36 file(s) changed since the last ingest (< 75-file
    block threshold))`.

## 2026-10-14 — wiki-relevance check, verified no-edit (`fix/recurrence-guardrails`)

- **Mode:** a branch close-out check, with no scribe or auditor run. The checkpoint is **not**
  advanced (`.last_ingest_sha` unchanged). No spend was needed: every page that could be
  affected was checked by grep, and none states what the branch changed.
- **Wiki-relevant changes in the diff (5):** `CLAUDE.md`, `docs/dev/decisions.md`,
  `docs/dev/tooling.md`, `docs/governance/enforcement.md` and the new
  `scripts/wiki_cites.py`, per `is_wiki_relevant()` over `git diff --name-only d9f1b8f HEAD`
  (32 files changed in all).
- **Verified no-edit:**
  - `grep -rniE "grounding-auditor|auditor|haiku|re-arm|hand-back|compacted|plan-archived|docs/dev/ledger|ledger shard|xfail|ControlFailed|model-pin|wiki_cites|wiki-self-update" docs/wiki/pages docs/wiki/overview.md docs/wiki/index.md`
    returns hits only about the **product's** call routing (`HAIKU_MODEL`, the Haiku and Sonnet
    tiers in `analyzer.py`). None concerns the wiki loop's subagents, the witness, or the
    ledger.
  - `CLAUDE.md` and `docs/dev/decisions.md`: no page cites the model-pin paragraph or PX-47b.
    `governance-extraction.md` cites `CLAUDE.md` for its `@import` and for its line 18, both
    untouched.
  - `docs/dev/tooling.md`: `docs-information-architecture.md:63` names the roster in an
    enumeration-drift rule and states no count or model.
  - `docs/governance/enforcement.md`: pages cite §C2, §"Enforcement reach" and the W-1 row, none
    edited. `governance-extraction.md:154` says `interrogative_witness` is Claude Code only by
    nature, which still holds; no page mentions the re-arm or batch behavior this branch
    changed.
  - `scripts/wiki_cites.py`: no page describes the wiki loop's own checks; its description
    lives in `docs/wiki/SCHEMA.md`, which is the rulebook and not a page.
- **Deterministic checks, run on this tree:** `python -m scripts.wiki_cites` gave
  `OK (0 violation(s), 0 removed cite(s) listed)`; `python scripts/wiki_freshness.py` gave
  `OK (38 file(s) changed since the last ingest (< 75-file block threshold))`.
- **Not done, and why:** the first pass with the Sonnet auditor and the new cite-check step is
  still ahead; this entry has no auditor, review or cite-check catch counts to log.

## 2026-10-14 — scoped `/wiki-self-update` (`fix/run-row-letter-edit-shadow`, item 163)

- **Mode:** scoped to this branch's own diff (`562a3a0..HEAD`); one source,
  `blueprints/generation.py`, one affected page, `application-audit-chain`. The checkpoint is
  **not** advanced (`.last_ingest_sha` unchanged).
- **Page changed:** `application-audit-chain.md`. The detached cover-letter write-back was
  described as writing **only** `generated_cover_letter_md`; `_persist_cover_letter_to_db`
  now also nulls `edited_cover_letter_text`, and the sentence says why
  (`_build_resume_state` reads the edit first).
- **Read, no edit needed:** `iteration-audit-chain.md`, `context-set-contract.md`,
  `route-surface.md` and `frontend-wizard.md` describe the **context-side** rule
  (`resolve_cover_letter_after_generate`), which this branch did not change.
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): **1 catch**, E1.
  The scribe cited `blueprints/generation.py:194`, a new bare line cite; re-anchored to the
  `_build_resume_state` symbol and the already-cited `_persist_cover_letter_to_db`. Re-run:
  `OK (0 violation(s), 0 removed cite(s) listed)`.
- **Auditor** (Sonnet 5, `wiki-grounding-auditor`, a different context from the scribe):
  **0 DRIFTED, 0 UNSUPPORTED of 15 claims**, over the changed paragraph only (page lines
  133-158), not the whole page. One legibility note, acted on: the nulling is in the wrapper,
  not in `persist_cover_letter_md`, and the sentence's "which" could read either way.
- **Review** (step 6, mine, unenforced): checked the added sentence against source: the
  `= None` in `_persist_cover_letter_to_db`, the context pop in `run_generate_cover_letter`,
  and the read order at `blueprints/applications.py` `_build_resume_state`. **1 catch:** the
  scribe had joined the paragraph's wrapped lines into one and put a cite mid-sentence;
  restored the wrapping.
- **Also run:** `python scripts/wiki_freshness.py` OK (38 files, under the 75 block
  threshold); `tests/test_wiki_cites.py` 34 passed.
- **Not done:** the other pages above were checked by reading the cited passages, not by an
  auditor pass.

## 2026-10-14 — scoped `/wiki-self-update` (`feat/confirm-before-overwriting-typed-edits`, item 170)

- **Mode:** scoped to this branch's own diff (`13d8117..HEAD`); wiki-relevant sources
  `blueprints/generation.py` and `static/app.js` (`docs/dev/architecture.md` and
  `docs/user/iterating.md` are canonical docs the wiki references, not pages). Three pages
  edited by three `wiki-scribe` runs in parallel. The checkpoint is **not** advanced
  (`.last_ingest_sha` unchanged).
- **Pages changed:**
  - `route-surface.md`: the new pre-LLM `409 edits_would_be_discarded` and the
    `confirm_discard_edits` request flag on the two generate routes and the detached
    cover-letter route, its place among the other pre-LLM refusals, and the json-vs-stream
    comparand difference.
  - `frontend-wizard.md`: Generate's two gates and the confirm-and-re-send (`runGeneration`,
    `_runGenerationOnce`, `_confirmDiscardEdits`), the cover-letter handler, and
    `_readEditorText` reading a rendered copy when an ancestor tab is `display:none`.
  - `iteration-audit-chain.md`: one sentence naming `_pending_discards`, which calls
    `_typed_edits_disposition` before the LLM, and "After the LLM work" on the existing call.
    Reciprocal `[[route-surface]]` / `[[iteration-audit-chain]]` backlinks added by me (the
    scribe omitted the one it was asked for).
- **Read, no edit needed:** `cover-letters`, `corpus-to-output-reach`, `pipeline-stages`,
  `application-audit-chain`, `document-rendering`, `context-set-contract`. I read the
  passages that mention the changed routes or the `edited_*` lifecycle; each describes the
  context-side rule or the post-persist writes, which this branch did not change. Not
  audited by an auditor.
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): **0 catches**,
  `OK (0 violation(s), 0 removed cite(s) listed)` on the scribes' output and again after every
  later edit.
- **Review** (step 6, mine, unenforced, run **before** the auditors): **7 catches** on two
  pages.
  - `frontend-wizard.md` (4): the reason the cover-letter path is unreachable was backwards
    (the page said the button "shows only after a résumé is generated"; `_updateCoverLetterButtons`
    hides it once a letter exists); the page said Cancel announces at **either** gate, but only
    the second does; the résumé editor's ancestor was called a "hidden top tab" when
    `#tabResume` is a panel inside the Step 6 output; "before any request is spent" should be
    before any LLM call.
  - `route-surface.md` (3): the new paragraph omitted its order after the stale-composition
    409 and the month block; wrote `discards: []`, which reads as always empty; and omitted the
    `carry_edits` exception under which a requested letter does not appear in `discards`.
- **Auditor** (Sonnet 5, `wiki-grounding-auditor`, a different context from each scribe, run
  **after** my review fixes): **1 UNSUPPORTED of 30 claims**, over the changed paragraphs
  only. `route-surface` 0 of 10, `iteration-audit-chain` 0 of 7, `frontend-wizard` 1 of 13: the
  page said "the same flow applies" to `runGenerateCoverLetter`, which has only the second
  gate (verified in code: it never calls `_gateEditsBeforeAction`); reworded. Because my
  review ran first, a clean auditor result on the other two pages is not a measure of the
  scribes' accuracy.
- **Also run:** `python scripts/wiki_freshness.py` OK (38 files, under the 75 block
  threshold); structural check of every `[[backlink]]`: only `[[wikilink]]` in
  `docs-information-architecture.md` does not resolve, which is the page documenting the
  syntax and is unchanged; no page added, removed or missing from `index.md`.
- **Retune signal:** the scribes' errors were reasoning errors about reachability and which
  branch a claim holds on (a "which gate" and a "when is it shown" claim), the class the step-6
  list names. The scribe was handed the right facts in the brief for the cover-letter button
  and still inverted them.

## 2026-10-15 — scoped `/wiki-self-update` (`fix/compose-single-context-parse`, item 161)

- **Mode:** scoped to this branch's own diff (`main..HEAD`); the wiki-relevant source is
  `blueprints/applications.py`. One page, one `wiki-scribe` run. The checkpoint is **not**
  advanced (`.last_ingest_sha` unchanged). `context-set-contract.md:96` (cites
  `_read_freeze_state`, which still calls `frozen_composition_doc`) and `pipeline-stages.md`
  (routes only) were checked and need no edit.
- **Pages changed:** `route-surface.md`, the `get_application_composition` bullet only:
  the stale "validated with `_within(cp, ...)`" is now "loaded once via `_load_compose_context`"
  (the scribe's edit, one sentence); and the title-scoring clause, below.
- **Cite check** (step 4, `python -m scripts.wiki_cites --base HEAD --strict-removed`):
  `OK (0 violation(s), 0 removed cite(s) listed)` after the scribe and again after my edit.
- **Auditor** (Sonnet 5, `wiki-grounding-auditor`, a different context from the scribe):
  **1 UNSUPPORTED of 6 claims**, over the one bullet. The new claims (`loaded once`, the
  context file named by `context_path`, `_read_freeze_state`) were all SUPPORTED, with every
  `_read_*` call in the route traced. The one finding was **pre-existing**, already on `main`
  and not introduced by this branch: the bullet said eligible titles are fit-ranked via
  `score_corpus_bullet`, which has one call site (the bullets loop, `applications.py:1121`);
  titles use an inline token-overlap count (`:1181`). Verified by me against source, then
  corrected on the owner's decision (asked, not auto-applied).
- **Review** (step 6, mine, unenforced): the correction was checked against
  `get_application_composition` (`jd_kw` from `extract_keywords(jd_text)`, `essential` from
  `_latest_analysis_essentials`, title tokens longer than two characters). No other catch.
- **Also run:** `python scripts/wiki_freshness.py` OK (38 files, under the 75 block
  threshold); the new link target `blueprints/applications.py` resolves; no page added or
  removed, no `[[backlink]]` or `index.md` change.
- **Retune signal:** none from the scribe on this page. The auditor's catch was drift the
  scribe was not asked about (a sentence outside its brief), which a bullet-scoped audit
  found because it audited the whole bullet and not only the changed clause.

## 2026-10-15 — scoped `/wiki-self-update` (`feat/single-instance-and-quit`, items 146/147)

- **Mode:** scoped to this branch's own diff (`eb3ecc9` → working tree); 16 paths classed
  wiki-relevant by `scripts.wiki_relevance`, of which the wiki states something about three
  facts: the blueprint count/roster, the route count, and the root-module list. `.last_ingest_sha`
  **not** advanced. The branch's new module `instance.py` and blueprint `blueprints/lifecycle.py`
  are the sources; `app.py`, `web_infra/request_gates.py`, `web_infra/openapi.py` the changed ones.
- **Pages changed (4):** `code-module-map.md` (new `instance.py` row; `blueprints/`, `web_infra/`
  and `app.py` rows; the "mounts all ten" paragraph; app.py length), `route-surface.md` (Concept
  line, intro counts, "Other blueprints" list + `lifecycle.py` bullet), `diagnostics-console.md`
  (one count: nine → ten), `engineering-workstreams.md` (one sentence: "every route lives on one
  of eight domain blueprints" + "118 route decorators"). The last was **not** a scribe target: it
  was found by searching the wiki for the same class of stale count after an auditor finding.
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): `OK (0
  violation(s), 0 removed cite(s) listed)`, run before the scribes' edits, after them, and after
  my corrections. No bare line cite points into a file this branch changed, so no cite drifted by
  line shift.
- **Auditor** (Sonnet 5, `wiki-grounding-auditor`, three runs, a different context from each
  scribe), kept apart from the other two signals:
  - `diagnostics-console`: **SUPPORTED** (the count, the quoted call, the prefix).
  - `route-surface`: 7 SUPPORTED / **1 DRIFTED** — the page's own `Concept:` line still said
    "eight `blueprints/` modules". Outside the scribe's brief; a propagation miss.
  - `code-module-map`: 14 SUPPORTED / **1 UNSUPPORTED** — "each seam registers with no
    `url_prefix`" is false for `assistant_bp` (`/api/assistant`). A **scribe regression**: the
    original said "each of the seven monolith-origin seams" and the scribe widened it.
  - Also flagged, not a wiki defect: `blueprints/corpus/__init__.py`'s own docstring sums to 50
    routes where the files hold 54.
- **Review** (step 6, mine, **unenforced**), four catches the cite check and the auditor did
  not make:
  1. The scribe reported "123 route decorators, `applications.py` 24 (actually counted via
     grep)". Both wrong: its `grep -c "@applications_bp"` matched a **docstring** quoting the
     decorator (`blueprints/applications.py:12`, which says 23). Correct: 23 and 122 (124 with the
     dashboard's 2), re-derived with an anchored pattern.
  2. "The only module that opens a loopback socket" had no search behind it;
     `scripts/bench_corpus_scale.py` also binds `127.0.0.1`. Replaced with the checkable fact
     (names exactly one host; `tests/test_egress_allowlist.py` pins it).
  3. "`app.py` is a 392-line composition root" left stale (498 at HEAD).
  4. The new `instance.py` row omitted the caveat its neighbour `preflight.py` carries (not one
     of the eight C-6 boundary modules).
- **Also run:** the `/wiki-lint` checks (below); `python scripts/wiki_freshness.py` OK (50 files,
  under the 75 block threshold). No page added or removed; no `[[backlink]]` or `index.md` change.
- **`/wiki-lint`:** 42 pages, 44 index entries (the two extra were not examined);
  **0 broken links, 0 orphans, 0 pages missing from the index**; 1 finding from a naive check, on a page this
  branch did not touch (`docs-information-architecture.md:66`): a literal `[[wikilink]]` inside a
  code span describing the syntax — not a link. Staleness: 278 files changed since the
  2026-era checkpoint (a scoped pass never advances it), so ingest debt is **not** reduced here.
- **Retune signal (scribe):** the Haiku scribe produced a wrong count it said it had verified,
  an unsearched scope word ("only"), and widened an existing scoped claim ("each seam"). The
  auditor caught one of the three; review caught the rest. Same class as earlier passes
  ("the scribe edits outside its brief / asserts a count it did not derive"). The count brief
  should say *re-derive with an anchored pattern and list the per-file numbers*; that was in the
  brief here and the scribe still matched a docstring, so a count in a wiki page is worth a
  deterministic check — **no mechanism authored on this branch** (C-11 stated: prose, unenforced).

## 2026-10-16 — scoped `/wiki-self-update` (`feat/data-root`, item 145 branch 1)

- **Mode:** scoped to this branch's own diff (`main...HEAD` plus the working tree); 16 of 27 changed
  paths classed wiki-relevant by `scripts.wiki_relevance`. `.last_ingest_sha` **not** advanced
  (`3798e2d18a8a`). The new source is `sartor_home.py` (the one user-data root); `config.py`,
  `analyzer.py`, `db/session.py`, `preflight.py`, `web_infra/clients.py` and
  `onboarding/corpus_import.py` are the changed ones.
- **Pages changed (4):** `code-module-map.md` (new `sartor_home.py` row; `config.py` row),
  `troubleshooting.md` (key-file location; data-directory contents and per-OS paths),
  `keyless-client-refusal.md` (key-file location; two scope fixes below),
  `non-dependency-downloads.md` (key-file location; the `platformdirs` sentence; item 8 and the
  closing paragraph on `nltk`). **Verified no-edit (3):** `machine-capability-preflight.md` (its
  API-key section states the resolution order, never where the file lives: read lines 78-85 and
  grepped for location words), `eval-harness.md`, `importing-your-experience.md` (mention changed
  files, state nothing the branch falsified). No page added or removed; no `index.md` or
  `[[backlink]]` change.
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): the first run after
  the scribes failed with **2** violations, both mechanical: **E1** `non-dependency-downloads` (the
  scribe added two bare line cites, `sartor_home.py:58` and `tests/test_data_root.py:159`;
  re-anchored to symbols) and **E4** `troubleshooting` (the scribe replaced
  `config.py:_default_base_dir`, which still exists as an alias; restored beside the new cite).
  `OK (0 violation(s), 0 removed cite(s) listed)` after the fixes and again after the last edits.
- **Auditor** (`wiki-grounding-auditor`, Sonnet 5, 4 pages, each briefed to the whole bullet or
  paragraph): **40 SUPPORTED / 1 DRIFTED / 5 UNSUPPORTED** (the auditor also called two correct
  `pyproject.toml:81`/`:92` cites "drifted by form"; they are pre-existing entries in the cite
  ratchet and land correctly, so not counted or changed). DRIFTED: `troubleshooting` cited
  `install.md §"API key"`; the heading is "API key: keep it out of your shell history". UNSUPPORTED,
  **all five in older text this branch did not write**, fixed on the owner's say-so: (1) Linux data
  path ignored `$XDG_DATA_HOME`; (2) `_get_client` "returns `Anthropic(api_key="")`" ignored the
  demo-mode branch; (3) "every LLM route in `blueprints/`" excluded `assistant.py`; (4) `nltk`
  called code-only although `evals/grounding_signals.py:_ensure_minicheck_nltk_data` downloads
  `punkt_tab`; (5) a packaging clause with no cite. Per page: `code-module-map` 14/0/0,
  `troubleshooting` 6/1/1, `keyless-client-refusal` 9/0/2, `non-dependency-downloads` 11/0/2.
- **Review** (step 6, mine, **unenforced**), catches neither the cite check nor the auditor made:
  1. `analyzer.py:_NO_CREDENTIAL_DETAIL`, the text the keyless page paraphrases, still said "create a
     `.api_key` file at the repo root". The page's new "in the data root" would have been false
     against the code. Code fixed on this branch (a user-facing error string, not a prompt).
  2. The scribe wrote that `platformdirs` is kept "as a test pin": a purpose with no source. Rewritten
     as the checkable fact (still declared; no runtime import; a test compares the two).
  3. My own CHANGELOG line claimed `sartor --doctor` shows where the key is looked up. It prints only
     "found in .api_key" / "not found" (`preflight.py:api_key_capability`). Corrected.
  4. In my own fixes: "the one LLM route outside that set" claimed a universal I had not shown, and
     "when `XDG_DATA_HOME` is set" ignored that `platform_data_dir` strips whitespace. Both tightened.
- **`/wiki-lint`:** 42 pages; **0 broken link targets, 0 orphans, 0 pages missing from the index**; 1
  finding from a naive check, on a page this branch did not touch
  (`docs-information-architecture.md:66`): a literal `[[wikilink]]` inside a code span describing the
  syntax, not a link (the previous entry logged the same). Staleness: 300 non-wiki files changed since
  the checkpoint; a scoped pass never advances it, so ingest debt is **not** reduced here.
- **Retune signal (scribe):** none new. No scribe asserted a count this pass. The scribe's own
  additions drew 0 UNSUPPORTED from the auditor; what the scribes got wrong were the two mechanical
  cite errors (caught deterministically) and one unsourced purpose phrase (caught by review). The
  auditor's five UNSUPPORTED were all older text, which is what widening its region to the whole
  bullet is for. The recurring gap is the one the previous entries name: nothing here checks whether a
  *code string* a page paraphrases (item 1 above) was updated with the code. No mechanism authored
  (C-11 stated: prose, unenforced).

## 2026-10-17 — scoped `/wiki-self-update` (`fix/llm-handle-leak-and-letter-date`, item 140)

- **Mode:** scoped to this branch's own diff (`main...HEAD`); 3 of 11 changed paths classed wiki-relevant by
  `scripts.wiki_relevance` (`analyzer.py`, `hardening.py`, `evals/runner.py`). `.last_ingest_sha` **not**
  advanced (`3798e2d18a8a`); `scripts/wiki_freshness.py` reads 64 files, under the 75 block threshold. The wiki
  cites `analyzer.py` by symbol, never by line (0 line cites into it), so the +297-line growth moved nothing.
- **Pages changed (4):** `prompt-version-discipline.md` (the `PROMPT_VERSION` value and what changed under it),
  `eval-harness.md` (the stale `PROMPT_VERSION` line; a new "Leaked-handles detection" paragraph),
  `llm-call-catalog.md` (the handle guard on the retry path, the hard/soft decision, the four exempt calls),
  `generation-and-grounding.md` (the `<letter_date>` block; the guard on the generate and letter calls).
  **Verified no-edit (1):** `deterministic-llm-boundary.md` (read lines 38-60 and the `hardening.py` mentions: it
  says `_parse_or_retry` adds parse, validate and one retry, still true, and the new `hardening.py` functions are
  pure checkers, which fits its safety-net framing). No page added or removed; no `index.md` or `[[backlink]]`
  change.
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): **0 violations, 0 removed cites**
  after the scribes, and again after the corrections. Nothing here for the check to catch: every new cite was a
  symbol.
- **Auditor** (`wiki-grounding-auditor`, Sonnet 5, 4 pages): **33 SUPPORTED / 0 DRIFTED / 4 UNSUPPORTED**, all four
  in text the scribes wrote this pass. `llm-call-catalog` (1): "leaks elsewhere are accepted" dropped the purity
  condition in `_accept_soft_leaks` (a leak beside a missing key or bad JSON still raises). `generation-and-grounding`
  (3): the letter call was said to pass `hard_fields=_SHIPPED_FIELDS` (it passes `("cover_letter_content",)`);
  `b173` was said to come "from clarifications" (corpus bullet ids, plus answered `q` ids); the paragraph was silent
  on the branch where the guard is inert. `prompt-version-discipline` 4/0/0 and `eval-harness` 13/0/0 were clean,
  the latter with one attribution nuance (`_leak_report` computes the key; `run_suite` writes it), corrected. The
  auditors had no `Bash`, so each located the changed lines by content; I confirmed from `git diff` that the changed
  regions were the ones audited.
- **My review (step 6, unenforced):** before the audit came back it caught the two `generation-and-grounding`
  errors above and the confusing "remains only in" wording, and on `eval-harness` that the paragraph omitted the
  record's keys, which records carry `leaked_handles` (two write sites; not `pipeline_error` rows or the
  `iteration_quality` record, checked by grep) and that a clarify response's own `q` ids are counted. It **missed**
  the `llm-call-catalog` purity condition; only the auditor caught that.
- **`/wiki-lint`:** 42 pages; **0 broken link targets, 0 orphans, 0 pages missing from the index, 0 thin pages**;
  1 finding from a naive check on a page this branch did not touch (`docs-information-architecture.md`, a literal
  `[[wikilink]]` in a code span; the previous two entries log the same). Verdict: **pass**.
- **Retune signal (scribe):** yes. After a pass where the scribes' additions drew 0 UNSUPPORTED, this one drew 4,
  on the two pages that describe branching code: a value taken from a shared pattern instead of from each call
  site, a provenance claim conflated with a neighbouring id class, and a conjunctive condition shortened to its
  headline half. All were caught by the auditor and most by review, none by the cite check. No mechanism
  authored (C-11 stated): nothing deterministic can check whether a sentence about a branch is true, so this stays
  with the auditor and the review, which is prose and unenforced.

## 2026-10-18 — wiki-relevance check, verified no-edit (`fix/ds-junior-score-drop`, item 140 part b)

- **Mode:** a branch close-out check, with no scribe or auditor run. The checkpoint is **not** advanced
  (`.last_ingest_sha` unchanged). No spend was needed: the one wiki-relevant path was checked by grep and by reading the
  one page that cites it.
- **Wiki-relevant changes in the diff (1):** `evals/TUNING_LOG.md`, per `is_wiki_relevant()` over
  `git diff --name-only 7807c81 HEAD` (4 files changed at the time of the check: the new dossier
  `docs/dev/diagnosis/ds-junior-score-drop.md`, item 140's file, `docs/dev/work/BOARD.md` and `evals/TUNING_LOG.md`; the
  other three classed not relevant). The branch changed no product code: it is a measurement.
- **Verified no-edit:**
  - `docs/wiki/pages/eval-harness.md:218-219` is the only page citing `TUNING_LOG.md` (`grep -rl TUNING_LOG docs/wiki`
    returns it and this log). It cites the file by path as "the same home prompt-tuning results already use", for the
    role-intro probe. The new entry adds a measurement and edits nothing that sentence states.
  - No page cites `TUNING_LOG.md` by line (`grep -rnE "TUNING_LOG\.md[:#]L?[0-9]" docs/wiki` returns nothing), so the
    two lines added inside the item-140 entry moved nothing.
  - No page states the `data-scientist-junior` scores or the score drop
    (`grep -rniE "data-scientist-junior|score drop|grounding score" docs/wiki` returns `eval-harness.md:38`, a list of the
    three fixture names, and `non-dependency-downloads.md:49`, about the offline grounding scorers).
  - The `leaked_handles` paragraph in `eval-harness.md` and the handle-guard and `<letter_date>` text in
    `llm-call-catalog.md` and `generation-and-grounding.md` describe what the 2026-10-17 pass wrote. The A/B re-observed
    that behavior on one more fixture and changed none of it.
- **Cite check** (`python -m scripts.wiki_cites --base 7807c81 --strict-removed`): OK, 0 violations, 0 removed cites.
- **Freshness:** `python scripts/wiki_freshness.py` reads 65 files changed since the last ingest, under the 75 block
  threshold (64 at the 2026-10-17 entry above; this branch added one). A checkpoint-advancing pass is still owed.
- **Not run:** scribe, auditor and `/wiki-lint`: no page changed, so there was nothing to grade or lint.

## 2026-10-17 — wiki-relevance check, verified no-edit (`fix/model-pricing-rates`, item 174)

- **Mode:** a branch close-out check, with no scribe or auditor run. The checkpoint is **not** advanced
  (`.last_ingest_sha` unchanged). No spend.
- **Wiki-relevant changes in the diff (3):** `hardening.py`, `analyzer.py` and `evals/TUNING_LOG.md`, per
  `is_wiki_relevant()` over `git diff --name-only dbc6f02 HEAD` (11 files changed; the other eight classed not relevant).
  The product edits are the two `MODEL_PRICING` entries, a rewritten comment above the table, and two comments in
  `analyzer.py`; no function body changed.
- **Verified no-edit:**
  - No wiki page cites `hardening.py` or `analyzer.py` by line (`grep -rnoE "(hardening|analyzer)\.py:[0-9]+" docs/wiki/pages`
    returns nothing), so the comment growth (6 lines in `hardening.py`, 1 in `analyzer.py`) moved no cite.
  - `docs/wiki/pages/deterministic-llm-boundary.md:99-100,126-128` says the one `anthropic` mention in `hardening.py` is the
    pricing-table comment. Still true: a case-insensitive grep for `anthropic` in `hardening.py` returns one line (439, the
    rewritten comment, now naming "the Anthropic pricing page").
  - `docs/wiki/pages/eval-harness.md:121` cites `hardening.py:compute_call_cost` by symbol; the function is unchanged. No
    page states a price (`grep -rnE "MODEL_PRICING|[$]3|[$]15|0[.]80" docs/wiki` returns only those two pages' mentions of the
    table and function). `eval-harness.md:218` cites `TUNING_LOG.md` by path; the new entry is a dated note on cost rates.
- **Cite check** (`python -m scripts.wiki_cites --base dbc6f02 --strict-removed`): OK, 0 violations, 0 removed cites.
- **Freshness:** `python scripts/wiki_freshness.py` reads 65 files changed since the last ingest, under the 75 block
  threshold (before this branch's own files). A checkpoint-advancing pass is still owed.
- **Not run:** scribe, auditor and `/wiki-lint`: no page changed, so there was nothing to grade or lint.

## 2026-10-18 — wiki-relevance check, verified no-edit (`chore/memory-consolidation`, item 7)

- **Mode:** a branch close-out check, with no scribe or auditor run. The checkpoint is **not** advanced
  (`.last_ingest_sha` unchanged). No spend.
- **Wiki-relevant changes in the diff (3):** `docs/dev/README.md` (two index links), `scripts/doc_registry.py` (one new
  `PUBLISHED` entry) and `scripts/doc_lints.py` (the registered-doc count in a docstring, 39 to 40), per
  `is_wiki_relevant()` over `git diff --name-only main...HEAD` (11 files changed when checked; the other eight classed not relevant,
  including the new `docs/dev/engineering-recipes.md`, which is classified in `IRRELEVANT_FILES`; `CHANGELOG.md` and this
  log, added afterwards, are also classed not relevant).
- **Verified no-edit:**
  - No wiki page cites `doc_registry.py` or `doc_lints.py` by line (`git grep -E "(doc_registry|doc_lints)\.py:[0-9]+" docs/wiki`
    returns nothing), so the added entry and the docstring edit moved no cite.
  - No wiki page states a count of registered or published docs (`git grep` for 39 or 40 beside "registered", "published" or
    "docs" in `docs/wiki` returns nothing).
  - `docs/wiki/pages/code-module-map.md:152` describes `PUBLISHED` and `RECORD_PREFIXES` by symbol; both still exist and
    behave as described. `docs/wiki/pages/docs-information-architecture.md:37` links `docs/dev/README.md` for the dev
    ladder; the ladder is unchanged (only two links were added to its index).
- **Cite check** (`python -m scripts.wiki_cites --base main --strict-removed`): OK, 0 violations, 0 removed cites.
- **Freshness:** `python -m scripts.wiki_freshness` reads 67 files changed since the last ingest, under the 75 block
  threshold. A checkpoint-advancing pass is still owed.
- **Not run:** scribe, auditor and `/wiki-lint`: no page changed, so there was nothing to grade or lint.

## 2026-10-18 — one page corrected by hand (`fix/threaded-server-claim`, item 177 point 1)

- **Mode:** a scoped correction at branch close-out, made directly by the orchestrating session with no scribe run. The checkpoint is **not**
  advanced (`.last_ingest_sha` unchanged). No spend.
- **Wiki-relevant changes in the diff:** `hardening.py` (a docstring), `docs/dev/RELEASE_ARC.md` and `docs/dev/RELEASE_CHECKLIST.md` (inline errata),
  per `is_wiki_relevant()`.
- **Edit:** `pages/diagnostics-console.md` stated that cancel is signalled by client disconnect because `app.run()` has never been `threaded=True`.
  The production entry point is threaded (`tests/test_production_server_concurrency.py`), so that sentence now says the earlier reason was false
  and that the real reason for the design is not established. Record: `docs/dev/diagnosis/threaded-server-claim.md`.
- **Checked, no edit:** no other wiki page outside this log mentions `threaded`, single-threading or "forward cover" (`git grep -i` over
  `docs/wiki`); no page cites `hardening.py` at a line past the edited docstring (`git grep -E "hardening\.py:(199[1-9]|20[0-9]{2}|2[1-9][0-9]{2}|[3-9][0-9]{3})"` over `docs/wiki` returns nothing).
- **Cite check** (`python -m scripts.wiki_cites --base main --strict-removed`): OK, 0 violations, 0 removed cites.
- **Freshness:** `python -m scripts.wiki_freshness` reads 67 files changed since the last ingest, under the 75 block threshold.
- **Not run:** the grounding auditor and `/wiki-lint`. The edit removes a claim and adds one cited test link; the author of that edit was this
  session, so it has had no independent audit.

## 2026-10-19 — scoped /wiki-self-update, six pages (`fix/llm-call-provenance`, item 175)

- **Mode:** scoped to this branch's own diff (`git diff main...HEAD`), not the `.last_ingest_sha` window. The checkpoint is **not**
  advanced (`.last_ingest_sha` unchanged, `3798e2d`). Owner authorized the spend: six Haiku scribe syntheses and six Sonnet 5
  auditor passes, on the Claude Code session, no `.api_key` spend.
- **Wiki-relevant changes in the diff (6):** `analyzer.py`, `evals/runner.py`, `db/build_context.py`, `SECURITY.md`,
  `docs/user/install.md`, `evals/README.md`, per `is_wiki_relevant()`. The last three needed no page edit.
- **Pages changed (6):** `llm-call-catalog`, `deterministic-llm-boundary`, `prompt-version-discipline`, `eval-harness`,
  `application-audit-chain`, `diagnostics-console`. No page created; index and backlinks unchanged.
- **Catches, kept apart:**
  - **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): 3 findings on the first run. E1 on
    `llm-call-catalog` (two bare line cites, one allowed) and on `prompt-version-discipline` (two, none allowed); E4 on
    `application-audit-chain` (the scribe removed the `analyzer.py:PROMPT_VERSION` cite; restored, since it is still the default-path
    value). All fixed to symbol cites. The ratchet then asked for `llm-call-catalog`'s allowance to be deleted, because the page's one
    old bare cite (`lines 1458–1460`, long stale) was gone; the entry was removed from `ALLOWED_LINE_CITES`. Final run: OK.
  - **Auditor** (6 pages): DRIFTED 0. UNSUPPORTED 5 on three pages, plus 1 flagged across pages. `deterministic-llm-boundary` 3
    (`served_as` omitted `speed`; the pre-existing "no call site that does not" read as universal although the judges bypass the
    funnel; the closing "observability is a property of the funnel" for the judges). `llm-call-catalog` 1 (`served_as` is a
    fixed-shape dict, not "whichever it carries"). `eval-harness` 1 (`_score_distinctiveness` was said to send "rubric text + JSON
    payload"; it sends its own inlined prompt). The `prompt-version-discipline` auditor, clean on its own page, flagged
    `llm-call-catalog` line 67 ("telemetry still stamps `PROMPT_VERSION`" for the avatar), which the scribe had missed. Clean:
    `application-audit-chain`, `diagnostics-console` (its auditor traced `dashboard/routes.py` end to end and found no call-kind or
    `eval:` exclusion), `prompt-version-discipline`.
  - **Orchestrator review** (step 6, unenforced prose): before the auditors ran, `llm-call-catalog` carried two scribe sentences
    with no source (`answered_model` "may differ … if routing occurred"; the request id "used to correlate logs with API audits"),
    rewritten from the live probe's observation that the response echoed the requested alias. Caught by review and **not** by the
    auditor: `judge_request_id` listed inside the "`schema_version 3` — v2 plus …" enumeration, which implies v3 introduced it
    (there was no version bump; it moved to its own sentence), and the vague "`judge_grade` and related call kinds". Caught by
    review and also by an auditor: the `served_as` omission, the funnel overreach, and the `_score_distinctiveness` request shape.
- **Not changed, noted:** `eval-harness`'s `schema_version 3` field list omits `eval_mode` and `leaked_handles`
  (an auditor's flag; both predate this branch, so the list was already incomplete).
- **Lint** (`/wiki-lint` checks, read-only): 42 pages. ERROR 0. One hit from an ad-hoc dangling-link regex, `[[wikilink]]` inside
  backticks on `docs-information-architecture` (unchanged by this branch), is a false positive. WARN 0 (no orphans, no stubs).
  Cite existence: OK. Index agreement: OK. Verdict: pass.
- **Freshness:** `python scripts/wiki_freshness.py` reads 71 files changed since the last ingest, **under the 75 block threshold by four**
  (it read 67 before this branch). A checkpoint-advancing pass is owed and the next branch that touches wiki-relevant files may trip the gate.
- **Not audited:** anything on the six pages outside the changed passages named in each brief (the auditors were scoped to them, and
  said so). The wiki edits themselves have had the independent audit above; the fix pass after it (the `served_as`, funnel,
  `_score_distinctiveness`, schema-list and line 67 rewrites) was checked by the cite check and my own read, **not** re-audited.

## 2026-10-19 — checkpoint-advancing pass (`chore/wiki-checkpoint-pass`)

- **Mode:** diff, window `3798e2d` → `619549a` (HEAD of this branch; `855b551` is `main`'s tip, and `619549a` adds only the
  provenance-ledger file). **Checkpoint advanced** to `619549af1e7a4ffb4fb54c3c76c67ad2630565e0`; `python scripts/wiki_freshness.py`
  read 0 files changed at that commit (it read 71). **Correction, made after the commits:** on the branch tip it reads **1**, because this
  pass's own edit to `scripts/wiki_cites.py` (the allowance shrink above) landed after the checkpoint commit. It needs no page edit. The commit
  message of the wiki-pass commit and the handoff both say "0"; the handoff is frozen, so this line is the correction. Owner authorized the spend: 18 audit passes, then 14 re-audits (32 Sonnet 5 calls, on the
  Claude Code session, no `.api_key` spend). No scribe ran: every correction was a narrow edit the orchestrator checked against source first.

- **Window:** `3798e2d` → `855b551` (33 merged PRs; 71 wiki-relevant files). Owner-approved scope: **auditor-first over the 18 pages
  whose cited symbols a merge touched without that merge's own pass naming the page**, ahead of any scribe (the reverse of the loop's
  written order), cap raised to 18. Exposure method: `scripts.wiki_cites.extract_cites` per page; a cite counts as exposed when the
  merge's diff hunks overlap its Python def/assign range or a changed line names the symbol; a line cite into a changed file always counts.
  **Limit:** for JS/HTML it is word-match only, so a body change in `static/app.js` that names no cited symbol is not seen. The other 24
  pages rest on the per-branch records, not on this audit.
- **Not relevant to any page:** PR #180's only wiki-relevant file is `pyproject.toml` (`.claude` added to interrogate's `exclude`); no page cites it.
- **Cite check before the audit:** OK, but it checks a line cite only against end of file. Reading all 7 line cites into files the window
  changed found 4 drifted (`openapi.py:138`; `corpus_to_json_resume.py:914-915`, `:916-917`, `:920-922`) plus a prose "lines 939–941".
  Re-anchored to symbols; the ratchet then forced `ALLOWED_LINE_CITES` down (`openapi-api-reference` deleted, `education-degree-field-rendering` 12 → 8).
- **Auditor results, 18 Sonnet 5 passes (SUPPORTED / DRIFTED / UNSUPPORTED):** clean — `keyless-client-refusal` 17/0/0,
  `machine-capability-preflight` 24/0/0, `prompt-version-discipline` 29/0/0. DRIFTED only or with UNSUPPORTED — `openapi-api-reference` 20/1/1,
  `education-degree-field-rendering` 11/2/2, `non-dependency-downloads` 17/4/1, `generation-and-grounding` ~34/1/1,
  `iteration-audit-chain` 27/1/0, `corpus-to-output-reach` ~34/1/1. UNSUPPORTED only — `corpus-data-model` 41/0/2, `context-set-contract` 25/0/1,
  `pipeline-stages` ~39/0/1, `document-rendering` 34/0/1, `llm-call-catalog` 38/0/3, `application-audit-chain` 26/0/2, `code-module-map` 70/0/1,
  `frontend-wizard` ~45/0/2, `editing-and-refining` 24/0/3. **Totals: DRIFTED 10, UNSUPPORTED 22, on 14 of 18 pages** (the 4 line cites found before the audit are counted separately, above).
- **DRIFTED fixed (10), each checked against source by the orchestrator before the edit:** the route count (`openapi-api-reference`, grep at
  HEAD reads 124, was 120/115; two sites); `json_resume.py:_entry_from_chunk` line range and `b1-education-render.md` line range
  (`education-degree-field-rendering`); `ruff==0.15.12` → `0.15.22`, the "five artifacts" cite re-anchored to `preflight.py:chromium_capability`
  (it names the five; `_parse_browsers_json` reads two), two bare `pyproject.toml` line cites → symbols (`non-dependency-downloads`;
  allowance deleted); `(D5)` → `(charter C-6)` (`generation-and-grounding`); `_clear_run_edits` → `_clear_consumed_run_edits`, the call the routes
  make, with `_clear_run_edits` kept as the low-level writer (`iteration-audit-chain`); the `generate_resume_from_json_resume` call sits in
  `run_generation`/`run_generation_stream`, not in `_assemble_from_frozen_composition` (`corpus-to-output-reach`).
- **UNSUPPORTED (22), listed as the auditors found them. The owner chose "correct, then re-audit"; every one was checked against source
  by the orchestrator before its edit and is now applied (see "Re-audit" below):**
  1. `openapi-api-reference` — "every decorated route runs `_safe_username`/`_within`": `_within` runs on none of the 5, `_safe_username` on 3.
  2. `corpus-data-model` — `is_pending_review=1` is described as LLM-proposed only (imports set it too); `eligible_titles_for` condition omits `is_active`.
  3. `education-degree-field-rendering` — "single em-dash separator in every renderer": `modern.html` puts `studyType` in its own `<p>`; also true of two echoes (frontmatter, line 34).
  4. `context-set-contract` — `CandidateInfo` field list omits `online_profile_text`.
  5. `pipeline-stages` — Step 5 omits the stale-composition 409 gate PR #165 added (`composition_is_stale` → `_stale_composition_response`).
  6. `non-dependency-downloads` — "never in the shipped app" (2 sites): the grounding scorer is reachable through `blueprints/diagnostics.py`.
  7. `document-rendering` — says `resolve_companion_html` calls `html_template_path_for`; it does its own existence check (an earlier scoped pass wrote this).
  8. `llm-call-catalog` — "against the frozen `approved_composition`" (rebuilt when stale); "exception re-raised unchanged" (the no-credential branch re-labels it); "~5 s median per architecture.md" (that section carries no latency figure).
  9. `generation-and-grounding` — "all of the above" ride on every eval record, but `compute_date_grounding` is not in `_post_generation_metrics`.
  10. `corpus-to-output-reach` — bullets union omits `accepted_generated`.
  11. `application-audit-chain` — `run_id` "threaded through the prompt cache" (telemetry only); `_owned_experience_ids` backs one of three lookups.
  12. `code-module-map` — "the only module that opens the raw Anthropic client": `evals/runner.py` calls `client.messages.create` for the judges.
  13. `frontend-wizard` — role-intros toggle is no longer gated on existing variants (A3 removed it); the SETTLED rationale is cited to `selectors.py` but recorded in `docs/dev/blast-radius/compose-wait-ux.md`.
  14. `editing-and-refining` — "nothing you change is lost" (a discard path exists, with a confirm); "doesn't rewrite the whole résumé" (legacy file mode does); "generating again rebuilds" (a stale composition returns 409 until Save and continue).
- **Re-audit (14 fresh Sonnet 5 passes, one per edited page, each given only that page's diff):** 13 clean (SUPPORTED 1–11 each).
  One UNSUPPORTED: on `generation-and-grounding` my own correction said `compute_date_grounding` runs on `run_generation` only; it also runs
  from `run_generation_stream` (both call `_check_date_grounding`, `blueprints/generation.py:1374` and `:1719`). Fixed to name both routes.
  **That one fix has had no independent re-audit** (checked by me against the two call sites). `iteration-audit-chain`, whose only edit was a
  cite re-anchor, was not re-audited either; it is covered by the cite check and my read.
- **Catches, kept apart:**
  - **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): 2 E1 on the first run after my re-anchors (allowances for
    `openapi-api-reference` and `non-dependency-downloads` had to be deleted, `education-degree-field-rendering` lowered 12 → 8; all three are in
    `ALLOWED_LINE_CITES`, an enforcement script outside the plan, disclosed) and 1 E4 (I replaced `_clear_run_edits` with
    `_clear_consumed_run_edits`; restored it as the low-level writer rather than log the removal). Final run: OK, 0 violations.
    It had passed before the audit with 4 line cites already wrong, because it checks a line cite only against end of file.
  - **Auditor** (18 passes): DRIFTED 10, UNSUPPORTED 22, on 14 pages (above).
  - **Re-audit** (14 passes): caught 1 error introduced by the orchestrator's own correction (the stream route).
  - **Orchestrator review** (unenforced prose): checked every one of the 32 auditor findings against source before editing. The
    `editing-and-refining` correction on "doesn't rewrite the whole résumé" was scoped to "an application you're composing" because
    the legacy branch's reachability is unestablished (`get_config`'s docstring says the file-based path was removed; `submitRefinement` still
    has the branch).- **Lint** (`/wiki-lint` checks, deterministic, read-only): 42 pages; ERROR 0 (no dangling `[[link]]`, index and `pages/` agree);
  WARN 0 (no orphans, no pages under 15 lines). `wiki_freshness`: 0 files changed since the checkpoint.
- **Not audited, declared (C-12):** (1) the other 24 pages, which rest on the per-branch records (23 of 33 merges have a wiki entry; PR #180's one
  file, `pyproject.toml`, is cited by no page). (2) The exposure method sees JS/HTML changes by word match only, so a body change in
  `static/app.js` or `templates/index.html` that names no cited symbol is not seen. (3) Text on the 18 pages outside the briefed passages was audited
  only for the symbols and cites the exposure method flagged. (4) `education-degree-field-rendering` still cites
  `docs/dev/diagnosis/b1-education-render.md:247-253` for "both fields shown, neither reordered", but that passage discusses only `classic.html` and
  `spacious.html`; found in passing by a re-auditor, predates this pass, **not changed**. (5) Item 65's class is not fixed: the counter will
  re-diverge on the next scoped pass. (6) The 33-merge window was not re-derived by commit; it was derived from the first-parent merge list.

---

## 2026-10-19 — scoped close-out relevance check (`feat/thinking-policy-55-pricing`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest).

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): 3** — `analyzer.py`, `hardening.py` and `evals/runner.py`.
Classifier run over the working diff, not eyeballed. (`CHANGELOG.md`, `tests/`, `docs/dev/blast-radius/`, `docs/dev/work/` and
`docs/dev/ledger/` classify irrelevant.) `python -m scripts.wiki_cites` read clean (0 violations); no page cites a line of these three
files below the inserted lines (`git grep` over `docs/wiki/pages` for `analyzer.py:`, `hardening.py:` and `evals/runner.py:` line cites
found none).

**Pages edited (0). Pages verified no-edit:** the diff adds `analyzer.THINKING_POLICY` + `thinking_setting`, two `MODEL_PRICING` keys +
`MODEL_PRICING_TIERS`, and a policy lookup in `_judge_create`. A `git grep -i` over `docs/wiki/pages` and `docs/dev/architecture.md` for
`MODEL_PRICING`, `compute_call_cost`, `_judge_create`, `thinking`, `adaptive`, `JUDGE_MODEL` and `SONNET_MODEL` found no sentence stating
the old rule (that `thinking: disabled` is sent iff the model is `SONNET_MODEL`) or a price table. The matching lines were read in the
grep output (`llm-call-catalog`, `deterministic-llm-boundary`, `eval-harness`, `diagnostics-console`, `code-module-map`); the judge
paragraph in `eval-harness` (lines 88-100) was read in full. They state the recorded `thinking_tokens` field, `request_settings` as "every
kwarg actually sent" (still true), and `effective_model = model or SONNET_MODEL` (unchanged). **Not done:** the pages were not read end
to end, and no auditor was run, because nothing was edited. A new sentence on the thinking policy in `llm-call-catalog` would be new
coverage, not a correction; not written.


---

## 2026-10-19 — scoped `/wiki-self-update` (`feat/model-override-candidate-quarantine`)

**Mode:** diff, scoped to this branch's own diff (`70a118f..HEAD`), not the checkpoint window. **`.last_ingest_sha` NOT advanced** (a scoped
pass never moves it, item 65). Spend authorised by the owner at the step-2 gate (5 pages, cap 8).

**Wiki-relevant paths in the diff (per `scripts/wiki_relevance.py`): 10** — `analyzer.py`, `hardening.py`, `evals/runner.py`,
`dashboard/routes.py`, `dashboard/templates/dashboard.html`, `blueprints/diagnostics.py`, `AGENTS.md`, `evals/README.md`, `dashboard/README.md`,
`docs/dev/keep-ledger.md`. Source read at HEAD: `analyzer.py` (`model_overrides`, `_validate_model_override`, `_resolve_model`,
`active_model_overrides`, `_call_llm_streaming`, `effective_prompt_version`), `hardening.py` (`is_candidate_record`, `CANDIDATE_VERSION_PREFIX`),
`evals/runner.py` (`_model_provenance_fields`, `_load_baseline_scores`, `run_suite`, the `--model-override` flag), `dashboard/routes.py` (the
baseline aggregations, `_pareto_data`, `_series_label`), `blueprints/diagnostics.py` (`tune_run_stream`).

**What changed in the code:** a model-override primitive (`analyzer.model_overrides`), and candidate runs (a `candidate:<hash>` prompt override OR a
model override) are now actually excluded from the regression baseline and the dashboard's baseline views by `hardening.is_candidate_record`.
Before this branch they were only labelled, so the wiki's "quarantined from score-over-time" was a claim the code did not back.

**Pages edited (5, 0 created):** `prompt-version-discipline` (the quarantine section: "a property of the label, not a separate filter" was false;
heading widened to both candidate kinds; a quoted warning text that no longer exists replaced by a paraphrase), `eval-harness` (record fields,
new "Model-override A/B tuning" section, the baseline bullet), `diagnostics-console` (the `/api/tune/run` bullet), `llm-call-catalog` (the model
resolution step and the `pinned_model` row field), `deterministic-llm-boundary` (`effective_model` is now `_resolve_model(requested_model)`).
`index.md`: two one-liners widened (prompt-version-discipline, eval-harness).

**Cite check (`python -m scripts.wiki_cites --base HEAD --strict-removed`):** first run FAILED with E1 on 3 pages (5 bare line cites the scribes added
despite a brief that said symbol cites only); replaced with symbol anchors by hand; re-run OK (0 violations, 0 removed cites). E2/E3/E4: 0.

**Auditor (Sonnet 5, one per page, separate context):** changed hunks 33 SUPPORTED / 0 DRIFTED / 0 UNSUPPORTED across the 5 pages. Outside the hunks it
caught (a) `prompt-version-discipline` quoted the `run_suite` warning as "quarantined from score-over-time", a string the code no longer logs
(UNSUPPORTED as a quote), (b) the section heading named only `candidate:<hash>` after the body covered two kinds, (c) the `eval-harness`
validation sentence named 2 of the 4 checks `_validate_model_override` makes. All three were corrected; the corrected hunks were re-audited by two
fresh auditors: 13 SUPPORTED / 0 / 0.

**Review (orchestrator, step 6 — prose, unenforced):** caught (a) again (found before the auditor's report arrived), plus one the auditor did not
raise: `eval-harness` still said "real JSONL records with a later timestamp win" for the baseline, false for candidate records now. It also saw that
the scribe left 1 of the 3 stale claims the brief named by line (the quoted warning) untouched. A judgement call left as is: the auditor found
`eval-harness`'s prompt-override section's word "quarantined" accurate now that `is_candidate_record` really excludes, so it was not rewritten.

**Retune signal:** scribes added bare line cites against the brief (3 of 5 pages) and missed a named stale sentence; hunk-level grounding was clean.
The cite check caught the first and review the second, so the existing three layers held; nothing blocks on this.

**Gate:** `/wiki-lint` structural checks run by hand (no script): 0 ERROR — every `[[backlink]]` resolves except the literal text `[[wikilink]]` in
`docs-information-architecture.md` (pre-existing, not touched), index and `pages/` agree. `python -m scripts.wiki_freshness`: OK.

**Not audited, declared (C-12):** the other 24 pages, including `generation-and-grounding` (its line-171 "score-over-time chart, attributable by
`prompt_version`" was read and is still true) and `code-module-map` (its long line 77 was not read). The wiki pages were audited on the changed hunks
plus the sentences named above, not end to end, except `prompt-version-discipline`, which the re-auditor swept in full.

## 2026-10-19 — scoped close-out relevance check (`fix/eval-results-test-leak`)

**Trigger:** branch close-out, scoped to this branch's own diff (not a full ingest). `.last_ingest_sha` not advanced.

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, `is_wiki_relevant()` run on each path): one,
`evals/runner.py`.** The others (`tests/conftest.py`, `tests/test_eval_runner.py`, `CHANGELOG.md`, `docs/dev/**`) classify irrelevant.

**Pages edited (0). Pages verified no-edit:** `eval-harness`, `diagnostics-console`, `prompt-version-discipline`, `code-module-map`.
The `evals/runner.py` change is one default: `run_suite(out_dir=None)` resolves to `RESULTS_DIR` when called instead of when
defined. A grep of `docs/wiki/pages/` for `out_dir`, `RESULTS_DIR` and `evals/results` found only statements that stay true
(`eval-harness` "writes one record per grading to `evals/results/{timestamp}.jsonl`"); no page describes the default's binding.
Checked by grep and by reading those lines, not audited by a subagent (no spend).

## 2026-10-20 — scoped `/wiki-self-update` (`docs/item-137-free-review`)

**Trigger:** branch close-out, scoped to this branch's own diff (`git diff main...HEAD`), owner-authorised spend (about two subagent
calls, one more added below). **`.last_ingest_sha` not advanced** (scoped pass; it still reads `619549af`).

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): two,** `analyzer.py` (two comment lines and a docstring, no
code or prompt text) and `docs/dev/architecture.md` (the LLM-routing section corrected). No wiki page cites `architecture.md` by
line number; the one page that names its §"LLM routing + cost" is `llm-call-catalog`.

**Pages edited (1): `llm-call-catalog`.** Its "Two tiers, one helper" paragraph said every catalog call routes through `_call_llm` /
`_parse_or_retry` and that every call has a `<kind>_retry` sibling. `avatar_answer` does neither (`analyzer.py:avatar_answer_streaming`
calls `_call_llm_streaming` directly, no response validation, no retry kind), and the two streaming passes use
`_parse_or_retry_streaming`. Now: every call reaches the API through `_call_llm_streaming`, by one of three paths named on the page.

**Catches, kept apart:**
- **Cite check (`scripts/wiki_cites.py --strict-removed`):** 0 violations, 0 removed cites, before and after the correction.
- **Auditor (Sonnet 5, separate context):** 1 page audited, 21 claims: 20 SUPPORTED, 0 DRIFTED, **1 UNSUPPORTED**: the scribe's new line 12
  ("every call except `avatar_answer_streaming`") was still false for `analyze_streaming` and `generate_streaming`. The scribe had
  generalised from the non-streaming helper pair. A scope word (*every … except*), the failure class review step 6 names.
- **My review:** read the scribe's diff and confirmed the retry claim against `_parse_or_retry` / `_parse_or_retry_streaming`, but
  **did not catch the streaming exception; the auditor did.** After the correction I enumerated the `_call_llm_streaming` call sites by
  grep (three: `_call_llm`, `_parse_or_retry_streaming`, `avatar_answer_streaming`) and found the same three paths the page now names.
- **Re-audit of the correction (fresh Sonnet 5 context, narrow slice):** 6 SUPPORTED, 0 DRIFTED, 0 UNSUPPORTED, call sites enumerated
  (`_call_llm` 2, `_parse_or_retry` 20 including `onboarding/extract_experiences.py`, `_parse_or_retry_streaming` 3). The eval judge
  calls `client.messages.create` directly (`evals/runner.py`); it is not a catalog call and the page already says so in its error-capture
  section.

**Not verified:** the rest of the page beyond the two paragraphs and the sentences the auditors sampled (the first audit read the whole
page but spent less depth on the lower Haiku rows); the two "2026-10-19 live calls observed" sentences in the error-capture section are
telemetry observations no source read can confirm (the auditor flagged them; not checked against `logs/llm_calls.jsonl` here).

## 2026-10-20 — scoped close-out check, `docs/eval-redesign` (verified no-edit)

**Trigger:** branch close-out wiki-relevance check, scoped to this branch's own diff (`git diff main...HEAD`). **No subagent spend; no
page edited; `.last_ingest_sha` not advanced.**

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`): one,** `docs/dev/eval-redesign-design.md`, a new design doc
marked "Status: proposed" in its header. The other changed paths (item 137, the provenance ledger file) classify as not wiki-relevant.

**Pages: `eval-harness` read for contradiction, verified no-edit; `llm-call-catalog` not re-read.** The doc proposes a scheme and builds
none of it, and the wiki describes what is built. For `eval-harness` the lines matching suites, rubrics, judge, anchor and baseline were
read against the doc's sections 2 and 3: its description of the suites, `JUDGE_MODEL`, the seven rubric files, judge telemetry rows and
`judge_request_id` agrees with the doc, and it makes no coverage claim the gap map contradicts. `llm-call-catalog` was corrected on the
previous branch (the entry above, also dated 2026-10-20) against the same call inventory; this branch did not re-read it. **The doc is not
cited by any page and is not registered for the docs site.**

**Not verified:** the rest of `eval-harness` beyond the matched lines; this is a read for contradiction, not a grounding audit. When
the proposed scheme is built, `eval-harness` needs its own pass (the catalog, the tiers and the record fields it would add).

## 2026-10-20 — scoped close-out check, `docs/eval-redesign-decisions` (verified no-edit)

**Trigger:** branch close-out wiki-relevance check, scoped to this branch's own diff (`git diff main...HEAD`). **No subagent spend; no
page edited; `.last_ingest_sha` not advanced.**

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, `is_wiki_relevant()` run on every changed path): two,**
`docs/dev/eval-redesign-design.md` (records the owner's answers to its section 8; describes no built behavior) and
`docs/dev/RELEASE_ARC.md` (one added paragraph under Epic E, the eval prerequisite for the v1.1.0 cut). Every other changed path (work
items, the generated board, `CHANGELOG.md`, this log, the provenance ledger file) classifies as not wiki-relevant.

**Pages: `engineering-workstreams` read at the one passage that names Epic E (lines 70-79), verified no-edit; `eval-harness` not
re-read.** The page calls Epic E "the public cut" and says RELEASE_ARC "is authoritative and moves", so the added paragraph contradicts
nothing on it. `eval-harness` was read for contradiction against the same design doc on the previous branch (the entry above); this diff
adds decisions and filings to the doc and no claim about what the harness does today, so I did not repeat that read. That is a judgment
about scope, not a measurement. A grep of the wiki pages for the Epic E / `release-v1.1.0` terms found only that one passage.

**Not verified:** the rest of `engineering-workstreams`; the rest of `eval-harness`. When the scheme is built, `eval-harness` needs its
own pass (stated in the previous entry).

## 2026-10-20 — scoped close-out check, `docs/eval-dataset-research` (verified no-edit)

**Trigger:** branch close-out wiki-relevance check, scoped to this branch's own diff (`git diff main...HEAD`). **No subagent spend on the
wiki; no page edited; `.last_ingest_sha` not advanced.** (The branch's own research used three research subagents on the open web; that is
the branch's content, not a wiki pass.)

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, `is_wiki_relevant()` run on every changed path): one,**
`docs/dev/eval-redesign-design.md` (adds sections 6.1 to 6.4, a rewritten 5.4 bullet and four unanswered questions in section 8; it
describes no built behavior). Every other changed path (item 183, `CHANGELOG.md`, this log, the provenance ledger file) classifies as not
wiki-relevant.

**Pages: `eval-harness` grepped, verified no-edit.** A grep of `docs/wiki/pages`, `index.md` and `overview.md` for the golden set, O\*NET,
USAJOBS, the public datasets named in the doc, "standard dataset" and the three fixture names found only `eval-harness` lines 43, 47 and 224.
Line 43 says the three synthetic fixtures are `data-scientist-junior`, `pm-senior` and `sre-mid-level`; that stays true because this branch
changes no fixture (6.4 says so). No page cites the design doc. This is a read for contradiction, not a grounding audit.

**Not verified:** the rest of `eval-harness`; when the dataset is built (step 3, item 183) the page needs its own pass.

## 2026-10-21 — scoped close-out check, `docs/eval-dataset-decisions` (verified no-edit)

**Trigger:** branch close-out wiki-relevance check, scoped to this branch's own diff (`git diff main`). **No subagent spend; no page edited; `.last_ingest_sha` not advanced.**

**Wiki-relevant paths in this diff (per `scripts/wiki_relevance.py`, `is_wiki_relevant()` run on every changed path): one,** `docs/dev/eval-redesign-design.md` (records the owner's answers to section 8 questions 9 to 12 and marks the chosen options in 6.4; it describes no built behavior). The other changed paths (item 183, `CHANGELOG.md`, the provenance ledger file) classify as not wiki-relevant.

**Pages: `eval-harness` grepped, verified no-edit.** A grep of `docs/wiki/pages`, `index.md` and `overview.md` for "option B", "golden set", "usajobs" and "48 cells" found no match. `eval-harness` line 43 (the three synthetic fixtures) stays true because this branch changes no fixture. No page cites the design doc. This is a read for contradiction, not a grounding audit.

**Not verified:** the rest of `eval-harness`; when the dataset is built (step 3, item 183) the page needs its own pass.

## 2026-10-21 — scoped `/wiki-self-update`, `feat/eval-record-identity` (item 181)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff (the uncommitted working tree against `main`); mode **diff, scoped**. **`.last_ingest_sha` not advanced** (a scoped pass never advances the global checkpoint). **Not committed.** Spend authorized by the owner before it began (5 pages: 5 scribe calls, 6 auditor calls including one re-audit).

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()` run on every changed path): nine** — `analyzer.py`, `evals/runner.py`, `call_identity.py` (new; also added to `scripts/wiki_relevance.py`'s root-module list), `evals/prompt_hashes.json` (new), `SECURITY.md`, `docs/governance/enforcement.md`, `evals/README.md`, `pyproject.toml`, `docs/dev/eval-redesign-design.md`.

**Pages changed (5):** `eval-harness` (record ids, cost by trace id, `judge_cost_usd`, `total_cost_usd`; the cost paragraph had first been hand-edited to fix a failing cite check on the removed `_eval_cost_since`), `llm-call-catalog` (the row fields: `prompt_sha256`, `producer_id`, trace ids, `parse_outcome`), `deterministic-llm-boundary` (where the row is written: now conditional on `row_sink`), `prompt-version-discipline` (a new section on the system-prompt lock and gate), `code-module-map` (rows for `call_identity.py` and `scripts/prompt_lock.py`). No page created; `index.md` and backlinks unchanged.

**Catches, kept apart:**
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): the first full-suite run failed `test_wiki_cites` on 2 E3 violations (two cites of the removed `_eval_cost_since`); after the scribe, E1 found 2 new bare line cites in `eval-harness` (re-anchored to symbols). E4: 0 removed cites. Final: OK. **Correction, same day (CI on PR #198):** that "OK" was blind to the branch's new files, which were still untracked and which the checks read through `git ls-files`. CI then found `code-module-map` citing `call_identity` (a module that never contains its own name) as a symbol (E3), and `scripts/prompt_lock.py`, cited by two pages, missing from `RELEVANT_OVERRIDES`; both are fixed on the branch. The auditors did not catch either: neither is a claim about behaviour, and the auditors do not run the cite check.
- **Auditor** (`wiki-grounding-auditor`, Sonnet 5; 5 pages audited, changed hunks only): **6 UNSUPPORTED, 0 DRIFTED** — `llm-call-catalog` 1 (said `check_refinement_scope` carries no `parse_outcome`; it goes through `_parse_or_retry`), `code-module-map` 1 ("Stdlib-only" for `prompt_lock.py`, which imports `call_identity` and, lazily, `analyzer`), `eval-harness` 1 (the record's `span_id` is the case span and equals the call rows' `parent_span_id`, not their `span_id`), `prompt-version-discipline` 2 (a dashboard-join purpose no source states; "17 constants" where the lock covers 19), `deterministic-llm-boundary` 1 (`parent_span_id` and `case_id` are conditional within a trace context). The `eval-harness` auditor also found a stale docstring naming `_eval_cost_since` in `analyzer.py`, fixed in code.
- **Orchestrator review** (step 6, done while the auditors ran): 4 caught — `check_refinement_scope` and "Stdlib-only" and the dashboard-join purpose (all three also caught by the auditors) and the `prompt_sha256` `None` case when a call fails before its request is built (**caught by no auditor**). The auditors caught 3 that the review missed (the 19 count, the `span_id` join, the trace-field precision). The two signals overlap by 3 and each found something the other did not.
- **Re-audit of every correction** (fresh auditor): 5 passages, all SUPPORTED.

**Side finding, not a wiki claim:** the `deterministic-llm-boundary` auditor hypothesised (by reading, unexecuted, and said so) that abandoning `_parse_or_retry_streaming` mid-stream could drop a row. `tests/test_call_record_identity.py::test_an_abandoned_streaming_loop_still_writes_its_row_once` already passed (CPython closes the inner generator while unwinding), but that ordering was an interpreter detail, so the inner call is now wrapped in `contextlib.closing` and `_call_llm_streaming` is annotated as the generator it is.

**Gates run on the result:** `scripts.wiki_cites` OK; `tests/test_wiki_cites.py`, `test_wiki_source.py`, `test_wiki_freshness_gate.py`, `test_wiki_relevance_classification.py` pass. `/wiki-lint` (the prompt-driven report) was not run as a command: no page was created or removed and no backlink added, so its structural checks have nothing new to find; that is a judgment, not a measurement.

**Not verified:** pages were audited at the changed hunks only, not read whole; `SECURITY.md`, `evals/README.md` and `enforcement.md` were edited by hand (they are not wiki pages) and not audited; the `llm-call-catalog` page's older sections were not re-read against the new row-write path beyond the hunks.

## 2026-10-21 — scoped `/wiki-self-update`, `feat/eval-catalog-skeleton` (item 182)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own committed diff (`dcbe24d..HEAD`); mode **diff, scoped**. **`.last_ingest_sha` not advanced** (a scoped pass never advances the global checkpoint). **Not committed** (the skill leaves the commit to the human). Spend: 3 pages, 3 scribe calls and 3 auditor calls, no re-audit. The owner approved the plan that named this pass; no separate spend confirmation was asked.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()` run on every changed path): 29** — `evals/runner.py`, `evals/eval_catalog.py` (new), the 23 `evals/catalog/*.toml` entries and `evals/catalog/costs.json` (new), `evals/README.md`, `SECURITY.md`, `docs/dev/eval-redesign-design.md`. The rest of the diff (tests, work items, ledger, `CHANGELOG.md`, the dossier) classifies as wiki-irrelevant.

**Pages changed (3):** `eval-harness` (the catalog and spend-capping section, the three flags, exit code 4, `case_id` as `<suite>/<name>`, and the `main` sentence), `code-module-map` (one row for `evals/eval_catalog.py`), `llm-call-catalog` (one paragraph: every call kind has a catalog entry and two tests keep the entries and the call sites in agreement). `index.md` unchanged (no page created or removed; the one-line entries still hold). Backlinks: `eval-harness` ↔ `llm-call-catalog` added in both directions; `code-module-map` ↔ `eval-harness` already existed.

**Catches, kept apart:**
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): OK after the scribes, OK again after the review edits; 0 violations, 0 removed cites. All of this branch's new files were committed before it ran, so it was not blind to them as it was on item 181's branch.
- **Auditor** (`wiki-grounding-auditor`, Sonnet 5; 3 pages audited, changed hunks only): **0 DRIFTED, 0 UNSUPPORTED** over 37 claims (`eval-harness` 15, `code-module-map` 13, `llm-call-catalog` 9). **This is not a catch-rate measurement:** the auditors read the text after my review had corrected it (below), so their zero says the corrected text is grounded, not that they would have caught the scribes' defects. The `code-module-map` auditor also checked the page's older prose about import direction and found nothing the new module falsifies.
- **Orchestrator review** (step 6): **10 scribe-origin defects caught, before any auditor saw them** — `llm-call-catalog` 4 (an unsourced aside about comparing the page's tables with the `.toml` files; a Related-section gloss that said the gate "keeps call-kind metadata in sync", which overstates what two tests do; the first test described without its stale-entry direction; the entry-fields sentence with no cite), `code-module-map` 1 (the lazy imports of `analyzer` and `evals.runner` are inside `_pin_models`, not `main`, and the link carried no symbol), `eval-harness` 5 (`_suite_of` produces only the suite half of `case_id`; "both price via `estimate_spend`" is wrong, since the mid-run stop reads the call log through `_SpendMeter` and prices no plan; the page omitted the two stated limits, unmeasured kinds and the one-phase overshoot; `aggregate` computes the means and `main` writes the file; the older sentence "the fixture's `case_id`" had become false). **One more defect was mine:** my first correction to the `code-module-map` row said the module "imports no third-party package", which is false transitively (`analyzer` imports `anthropic`); I rewrote it to the module-level fact before the audit. After the audits returned I also found the `eval-harness` sentence "`main` is a thin argparse wrapper" no longer true, since `main` now answers `--list` and the estimate pre-flight itself; corrected, cite check re-run.
- **Process deviation, stated:** the skill orders audit (step 5) before review (step 6). I reviewed and corrected two pages while the third scribe was still running, then audited all three, so the two signals could not be compared as they were on item 181's pass. Retune signal: the Haiku scribe again wrote unsourced or overstated prose (10 defects across the three pages' added text; the sentences were not counted), which is item 168's and 178's class; the auditor's catch rate is unmeasured this pass.

**Gates run on the result:** `scripts.wiki_cites` OK; `tests/test_wiki_cites.py`, `test_wiki_source.py`, `test_wiki_freshness_gate.py`, `test_wiki_relevance_classification.py` and `test_doc_lints.py` pass (86); `scripts/check_doc_links.py` OK (725 files); `scripts.wiki_freshness` OK (45 files changed since the last ingest, below the 75 block threshold). **`/wiki-lint` was not run as the prompt-driven command:** I ran its structural checks (dangling `[[backlinks]]`, index↔pages agreement, orphans) with a throwaway script over all 42 pages: 0 real errors, 0 warnings. The script reported one ERROR, a false positive: `docs-information-architecture.md` line 66 contains the literal text `[[wikilink]]` inside backticks, describing a lint rule, and the script's regex does not skip inline code. That page is untouched by this branch.

**Not verified:** pages were audited at the changed hunks only, not read whole; `evals/README.md`, `SECURITY.md`, the design doc and `CHANGELOG.md` were edited by hand and are not wiki pages, so nothing audited them; the `eval-harness` sentence on `main` and the `case_id` sentences were corrected after review, and the corrected `main` sentence was re-checked by the cite check and by me, not by an auditor.

## 2026-10-22 — scoped `/wiki-self-update`, `feat/eval-dataset-format` (item 183, step 3a)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff (`main...HEAD`); mode **diff, scoped**. **`.last_ingest_sha` not advanced** (a scoped pass never advances the global checkpoint; it stays `619549af`). **Committed on the branch as its own commit** (maintainer lane close-out step 0) so the owner can review or revert it before any push; the skill itself would leave the commit to the human. Spend: 4 Haiku scribes, then 5 Sonnet auditor passes (four pages, plus one fresh re-audit of two corrected sentences).

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()` run on every changed path): 9** — `evals/golden_set.py` (new), `evals/golden_author.py` (new), `evals/runner.py`, `evals/eval_catalog.py`, `evals/catalog/dataset_author.toml` (new), `analyzer.py` (`log_judge_call` gains `prompt_version`), `hardening.py` (`MODEL_PRICING` gains `claude-opus-5-5`), `evals/README.md`, `docs/dev/eval-redesign-design.md`. The golden dataset directory `evals/golden/` was added to `IRRELEVANT_PREFIXES` in this branch (data, not a wiki source), so its cell and fixture files are not counted.

**Pages changed (4), none created:** `eval-harness` (the `golden-v1` suite, `--mode`, per-fixture corpora through `_seed_source` / `_check_mode`, the fixture hash, and a new section "The golden set"), `llm-call-catalog` (the author alongside the judges as a `log_judge_call` caller, kind `dataset_author`), `deterministic-llm-boundary` (the second direct caller outside the `analyzer.py` funnel), `code-module-map` (two rows for the new modules). `index.md` unchanged (no page created or renamed); no `[[backlink]]` added, and none of the 4 pages has a dangling one.

**Catches, kept apart:**
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): OK after the scribes, OK after each review correction; 0 violations, 0 removed cites. It cannot see a true-looking sentence that is wrong, which is what the next two signals found.
- **Auditor** (`wiki-grounding-auditor`, Sonnet 5; 4 pages audited at the changed hunks): **1 UNSUPPORTED, 0 DRIFTED.** `eval-harness` 24 supported / 0 drifted / 1 unsupported; `code-module-map` 19 / 0 / 0; `deterministic-llm-boundary` all 6 focal clauses and the funnel-exclusivity claim supported (it grepped the repo for every other `client.messages.create` / `.stream` caller and found only the two non-product ones the page names); `llm-call-catalog` all supported, including the catalog paragraph and the 24-kinds count. **The one unsupported claim was in a sentence I had added during review**, not the scribe's: the fixture-hash parenthetical dropped the "no `--seed`" condition, so it was false for `--seed ... --mode assemble`. Corrected, then re-audited by a fresh auditor together with one other corrected sentence: 2 supported, 0 drifted, 0 unsupported.
- **Orchestrator review** (step 6): **5 scribe-origin defects caught on `eval-harness`, before any auditor saw them** — the suite's fixtures called "generated" (the pilots are converted, and the fixtures are rendered); `_check_mode` described as what selects the mode (`--mode` does; `_check_mode` validates the name and calls `_seed_source`); `PREDICATES` described as defining the invention traps (they are richness predicates; the traps are each profile's `expected.forbidden_inventions`); `REACHABILITY` described as pairing cells with routes (it maps each call kind to how the dataset reaches it); and "step 3b is the first authorization to spend", an unsourced prediction. The other three pages' scribe text had no defect I could find. One scribe's **report** (not its page text) overstated that both direct callers pass `prompt_version`; only `_author_create` does, and the page says only that `log_judge_call` accepts it.
- **Process deviation, stated:** I read every page diff (step 6) before launching the auditors (step 5), so the auditors saw review-corrected text and their one catch is not a measure of what they would have caught in the raw scribe output. Retune signal: the Haiku scribe again wrote overstated or unsourced prose, 5 defects on the largest page (items 168 and 178's class); the auditor catch rate is unmeasured this pass.

**Gates run on the result:** `scripts.wiki_cites` OK; `tests/test_wiki_cites.py`, `test_wiki_source.py`, `test_wiki_freshness_gate.py` and `test_wiki_relevance_classification.py` pass (59); `scripts/check_doc_links.py`, `test_doc_links.py`, `test_doc_single_home_gate.py` and `test_doc_frontmatter_gate.py` pass (with `PYTHONUTF8=1`: `python -X utf8` does not reach the child processes these tests spawn on Windows); `scripts.wiki_freshness` OK (48 files since the last ingest, below the 75 block threshold). **`/wiki-lint` was not run as the prompt-driven command:** I checked `[[backlink]]` resolution and the audience stamp on the 4 edited pages only (0 dangling), not the other 38.

**Not verified:** pages were audited at the changed hunks, not read whole; `evals/README.md`, `CHANGELOG.md`, the design doc and the dossier were edited by hand and are not wiki pages, so nothing audited them; the claims about the generator describe code that has never made a real call.

## 2026-10-27 — scoped `/wiki-self-update`, `feat/eval-golden-breadth` (item 193, step 3b-i)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff (`acf6d6f..HEAD`); mode **diff, scoped**. **`.last_ingest_sha` not advanced** (a scoped pass never advances the global checkpoint; it stays `619549af`). **Not committed by the loop;** the orchestrator commits it on the branch before the PR, as the maintainer lane requires.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()` run on every changed path): 4** — `evals/golden_set.py`, `evals/golden_author.py`, `evals/README.md`, `docs/dev/eval-redesign-design.md`. The tests, the golden data directory, the work items, the dossier and `CHANGELOG.md` classify as irrelevant.

**Pages changed (2), none created:** `eval-harness` (four new paragraphs in "The golden set": manifest schema 2 and the family ladder, the settings, certifications, and the mismatched pairs; and one pre-existing sentence corrected, see below) and `code-module-map` (the `golden_set.py` and `golden_author.py` rows). `index.md` is unchanged (no page added). No backlink added.

**Catches, kept apart** (the auditors ran on the scribes' text **as written**, before I edited anything, so unlike the previous two passes the signals are comparable):
- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): OK after the scribes and OK after the review corrections; 0 violations, 0 removed cites.
- **Auditor** (`wiki-grounding-auditor`, Sonnet 5; `code-module-map` rows, and the whole golden-set section of `eval-harness`): `code-module-map` 4 sentences and 15 cites, **0 DRIFTED, 0 UNSUPPORTED**; `eval-harness` 19 supported, **2 UNSUPPORTED, 1 borderline**. (1) **the settings sentence** ("a cell exists in one of five settings"): `validate_facts` requires a non-empty *list* of settings, `_employers_for` draws one per role, and each JD's setting comes from its `industries` entry. (2) **a pre-existing sentence, not scribe-origin:** `check_suite` and `check_cell` were credited jointly with the manifest-hash and pilot-waiver checks, which only `check_suite` makes. This was written in the 3a pass and passed that pass's cite check, auditor and review. (3) borderline: `_check_pair_terms` was credited with checking terms "the candidate truly has", but it checks only that each term appears in both texts.
- **Orchestrator review** (step 6), done while the auditors ran: **5 scribe-origin defects, all on `eval-harness`.** The settings sentence (also the auditor's first catch); the `_check_pair_terms` attribution (the auditor's borderline); the pairs paragraph omitted the `pairs` command and `write_pairs` as the writer; the tenure sentence omitted that the window is raised to the roles' minimum when it is shorter; and a temporal word ("now") in the certifications paragraph. **Missed by review, caught by the auditor:** the pre-existing `check_cell` sentence. **Missed by the auditor, caught by review:** the omission and the two precision items (they are not grounding failures).
- **Process:** the skill's order was followed (cite check, audit, review), with review overlapping the audit; every correction was applied only after both reports were read, then the cite check was re-run (OK).

**Gates run on the result:** `scripts.wiki_cites` OK; `tests/test_wiki_cites.py`, `test_wiki_source.py`, `test_wiki_freshness_gate.py`, `test_wiki_relevance_classification.py`, `test_doc_lints.py`, `test_doc_links.py` and `test_doc_single_home_gate.py` pass (92); `scripts/check_doc_links.py` OK (737 files); `scripts.wiki_freshness` OK (48 files since the last ingest, below the 75 block threshold). **`/wiki-lint` was not run as the prompt-driven command.** No backlink was added or removed.

**Not verified:** `eval-harness` was audited over the golden-set section and `code-module-map` over two rows, not read whole; `evals/README.md`, `CHANGELOG.md`, the design doc and the dossier were edited by hand and are not wiki pages, so nothing audited them; the claims about the generator describe code that has never made a real call; nothing here says how the judge weights a mismatched pair, which is steps 8 and 9.

## 2026-10-28 — scoped self-update for item 191: the golden set built (`feat/eval-dataset-v1`)

**Mode: scoped to this branch's own diff, hand-edited, audited by a separate agent.** The two wiki-relevant paths this branch touches
are `evals/golden_set.py` and `evals/golden_author.py` (`is_wiki_relevant`); the 96 cells, 24 facts files and the manifest are data under
`evals/golden/`, which the classifier already treats as irrelevant. Edited: [`pages/eval-harness.md`](pages/eval-harness.md) (the golden-set
section) and [`pages/code-module-map.md`](pages/code-module-map.md) (two rows).

- **What changed on the pages:** the false statement that the generator "has never made a real call" and is "stub-tested only" (it wrote the
  committed 96 cells; the tests still use a stub); "the pilot waivers" (now "any waivers": the pilots were replaced); the generator's command line
  (`--cell`, `--skip-existing`, `--max-total-spend`, spend read from the call log); the facts checks (`employers`, `leadership_themes`, a `level` on
  each industry so a cell has one JD, skill-name rules), `_cycle`, the case-insensitive skill and certification traps, and the new `check_suite`
  steps (validate every facts file; rebuild each generated cell from its facts). The module docstring of `evals/golden_author.py`, which made the same
  false claim, was corrected in the same change.
- **Audit:** one `sartor:wiki-grounding-auditor` pass over the changed passages only (author ≠ auditor): 19 claims, 19 SUPPORTED, 0 DRIFTED, 0 UNSUPPORTED.
  I did not re-verify its line citations beyond the deterministic check below. No separate review pass was made, so the auditor's catch rate for this
  change is unmeasured.

**Gates run on the result:** `scripts.wiki_cites` OK (0 violations); `tests/test_wiki_cites.py`, `test_wiki_source.py`, `test_wiki_freshness_gate.py`,
`test_wiki_relevance_classification.py`, `test_doc_lints.py`, `test_doc_links.py` and `test_doc_single_home_gate.py` pass (92); `scripts/check_doc_links.py`
OK (867 files); `scripts.wiki_freshness` OK (48 files since the last ingest, below the 75 block threshold). **`/wiki-lint` was not run as the prompt-driven
command.** No backlink was added or removed.

**Not verified:** the pages were audited over the changed passages, not read whole; `evals/README.md`, `CHANGELOG.md`, the design doc and the dossier are
not wiki pages and nothing audited them; the wiki says nothing about how the judge weights a mismatched pair (steps 8 and 9), and nothing about the
unfixed certification-requirement defect (item 194).

## 2026-10-28 — scoped close-out check, `feat/eval-dataset-v1-finish` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff (item 194, scopes 1 and 2); mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `evals/golden_set.py` and `docs/dev/eval-redesign-design.md`. The tests, the golden-set data (`cells/`, `fixtures/`, `manifest.json`), `CHANGELOG.md`, the dossier, the work item and the ledger file are classified irrelevant.

**Pages: `eval-harness` ("The golden set") and `code-module-map` (the `evals/golden_set.py` row) read, verified no-edit.** A grep of `docs/wiki/pages`, `index.md` and `overview.md` for the golden set, `build_profile`, `held_certs`, certification years and "required"/"preferred" found only the module-level description in those two pages. They name `render_resume`, `validate_facts`, `check_suite`, `_check_cell_matches_facts`, `render_pair` and `_check_pair_terms` by symbol, and say nothing about which credential a posting requires or how a credential's year is chosen, which is all this branch changes in `golden_set.py`. No page cites the design doc.

**Not verified:** this is a read for contradiction, not a grounding audit. `scripts.wiki_cites` and the wiki tests run in the quality gate, and bare line cites into `golden_set.py` (item 178's class) are not re-anchored by this check.

## 2026-10-29 — scoped close-out check, `feat/eval-dataset-v1-credentials` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff (item 194, findings 1 and 2); mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `evals/golden_set.py` and `evals/golden_author.py`. The tests, the golden-set data (`cells/`, `fixtures/`, `manifest.json`), `CHANGELOG.md`, `evals/README.md`, the design doc, the dossier, the work item and the ledger file are classified irrelevant (or are not wiki sources).

**Pages: `eval-harness` ("The golden set"), `code-module-map` (the `evals/golden_set.py` and `evals/golden_author.py` rows) read, verified no-edit.** A grep of `docs/wiki` for the credential, certification, `check_prose`, `check_slot_text` and "prefer" terms found only the module-level descriptions. Those pages name `validate_facts`, `check_suite`, `render_resume`, `render_pair`, `_check_pair_terms` and `author_cell` by symbol, say that traps apply to résumé-side slots and not to JD slots (still true: the new `check_jd_credential_status` is a separate rule), and say nothing about how a credential's year is chosen or about entry-tier credentials. The new check is therefore an **omission** on the page, not a contradiction; no sentence on either page became false.

**Not verified:** this is a read for contradiction, not a grounding audit. `scripts.wiki_cites` and the wiki tests run in the quality gate, and bare line cites into `golden_set.py` (item 178's class) are not re-anchored by this check.

## 2026-10-31 — scoped close-out check, `feat/eval-calibration-subset` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff (item 194, scope 3, a calibration subset); mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `evals/catalog/costs.json`, `evals/README.md` and `docs/dev/eval-redesign-design.md`. The test file, `CHANGELOG.md`, the dossier, the two work items and the ledger file are classified irrelevant (or are not wiki sources). No Python source changed.

**Pages read, verified no-edit:** `eval-harness` (the `eval_catalog` paragraph and the `--estimate` / `--max-spend` paragraphs, lines 66 to 70), `llm-call-catalog` (line 127), `deterministic-llm-boundary` (lines 83 to 84) and `diagnostics-console` (line 122). A grep of `docs/wiki/pages` for `costs.json`, "unmeasured", `judge_grade`, `judge_distinctiveness` and "no measured" found only these. They say how `costs.json` is produced (`aggregate` averages successful rows on the pinned model, retry rows left out), that a kind with no measured tokens is named and left out of the estimate, that the judge calls are logged through `log_judge_call`, and that a run can overshoot `--max-spend` by up to one phase. All of that is still true. No page names which kinds `costs.json` holds, so the judge kinds gaining rows contradicts nothing; the one sentence that did go stale (`evals/README.md`, "the judge kinds are unmeasured, the pre-flight cannot price them") is not a wiki page and is fixed in this branch.

**Not verified:** this is a read for contradiction, not a grounding audit. `scripts.wiki_cites` and the wiki tests run in the quality gate. The wiki pages do not mention the measured `scenario_misaligned` rate, the judge costs or the tenure-inflation pattern; those are omissions on the pages, recorded in the dossier, not contradictions.

## 2026-12-08 — scoped close-out update, `fix/grounding-judge-date` (item 195)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** The orchestrator wrote the edit (no scribe), and a separate `wiki-grounding-auditor` audited it.

**Page changed:** `eval-harness`, one new paragraph under "The rubric judges": the `as_of` field and the golden-only `claims_report` the judge payload now carries. A grep of `docs/wiki/pages` for the changed sources found no page made false by this branch; `generation-and-grounding` describes the product's deterministic guards, which did not change.

**Catches, kept apart:** cite check 0. Auditor 11 SUPPORTED, 0 DRIFTED, 0 UNSUPPORTED, plus one clarity note ("read once per run" could be read as applying to the fixed golden date), applied. Orchestrator review: nothing further. **Not verified:** the rest of `eval-harness` was not re-audited.

## 2026-12-08 — scoped close-out update, `fix/wheel-install` (item 198)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** The orchestrator wrote the edits (no scribe), and a separate `wiki-grounding-auditor` read both passages.

**Pages changed:** `machine-capability-preflight` (the `sartor --setup` bullets: the index step is skipped outside a source checkout) and `non-dependency-downloads` (item 8 and table row 8: the MiniCheck pin now lives in `evals/requirements-minicheck.txt`, not in the `eval-grounding` extra). A grep of `docs/wiki/pages` for `alembic.ini`, `script_location`, `cover_letter_shell` and `package-data` found no other page made false; `non-dependency-downloads` line 27 ("ships no end-user PyPI wheel") is still true.

**Catches, kept apart:** cite check 0. Auditor: page 1, 6 SUPPORTED, 0 DRIFTED, 0 UNSUPPORTED; page 2, the edited passage 4 SUPPORTED, plus two sentences elsewhere on the page (the header's re-verification note and the provenance footnote) that still named `pyproject.toml` alone as the source for the pin. Both corrected by the orchestrator. **Not verified:** those two corrections were not sent back to an auditor; the rest of both pages was not re-audited.

## 2026-12-08 — scoped close-out check, `chore/release-rehearsal-path` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant path (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `docs/dev/releasing.md`. The two workflow files, the test and the item updates are not wiki-relevant.

**Pages read, verified no-edit:** a grep of `docs/wiki/pages` for `releasing.md`, `release.yml`, `docker.yml`, "Trusted Publish", `GHCR`, `git tag` and `pypi` found no page that describes the publish flow. `code-module-map` (the `scripts/release_version.py` row) and `prompt-version-discipline` mention D-7 versioning, which did not change. **Not verified:** a read for contradiction, not a grounding audit.

## 2026-12-08 — scoped close-out check, `fix/profile-edits-reach-ai` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `blueprints/users.py`, `web_infra/provisioning.py`.

**Pages read, verified no-edit:** a grep of `docs/wiki/pages` for `update_config`, `_get_or_provision_candidate`, `provisioning.py`, `candidate.notes` and "empty fields" found one hit, the `web_infra/` row of `code-module-map`, which names `provisioning.py` by its `_get_or_provision_candidate` helper; that is still true, and the row lists one helper per module, not every function. `managing-users` describes `list_users`, `get_config` and `candidate_roster`, none of which changed. No page states that a Settings save does or does not reach the database row. **Not verified:** a read for contradiction, not a grounding audit.

## 2026-12-09 — scoped close-out update, `fix/retired-applications-findable` (item 131)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** The orchestrator wrote the edit (no scribe), and a separate `wiki-grounding-auditor` read it.

**Page changed:** `recruiter-pipeline-tab`, one new step under "Using it": the "Show retired" checkbox, the `include_retired` parameter, the Retired marker, Restore, and the count text.

**Catches, kept apart:** cite check 0. Auditor 7 SUPPORTED, 0 DRIFTED, 0 UNSUPPORTED; it also read the page's "read-only" and "total across everyone" sentences against the change and found neither contradicted. Orchestrator review: nothing further. **Not verified:** the rest of the page was not re-audited.

## 2026-12-09 — scoped close-out check, `chore/repo-defects-sweep` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `scripts/gate.py` (one comment), `evals/README.md` (two table cells), `AGENTS.md` (one sentence).

**Pages read, verified no-edit:** a grep of `docs/wiki/pages` for `min_` score thresholds, "Principles backbone", `0108-gate` and "93 module" returned nothing, so no page repeats any of the corrected statements. **Not verified:** a read for contradiction, not a grounding audit.

## 2026-12-09 — scoped close-out check, `fix/judge-source-field-issuer` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran; a read-only subagent did the triage and the orchestrator recorded it.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `db/build_context.py` (item 196: the corpus rendering's education lines gain the field of study and its certification lines the issuer and issued date) and `evals/TUNING_LOG.md` (one entry).

**Pages read, verified no-edit:** a grep of `docs/wiki/pages` for `db/build_context.py`, `_synthesize_resume_markdown`, `original_resume`, `resume.text` and sentences about what the corpus rendering contains hit `generation-and-grounding`, `context-set-contract`, `corpus-data-model`, `corpus-to-output-reach`, `application-audit-chain`, `code-module-map` and `pipeline-stages`; each sentence still holds (the nearest, `generation-and-grounding`'s "titles, bullets, skills, education and certifications only", is about which sections the text has, and that is unchanged). No page cites `db/build_context.py` by line number, so no cite drifted. `python -m scripts.wiki_cites`: `OK (0 violation(s), 0 removed cite(s) listed)`, exit 0. **Not verified:** a read for contradiction, not a grounding audit; the triage was one short pass by one subagent, and no page says that the rendering now carries the field and the issuer (a gap in coverage, not a false statement).

## 2026-12-09 — scoped close-out check, `fix/seed-import-unknown-keys` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `evals/seed_import.py` (item 192: `validate_seed` refuses an education key the importer does not read), `evals/golden_set.py` (one docstring sentence) and `evals/fixtures/synthetic/corpus/role-summary-drafting/seed.json` (an education key renamed).

**Pages read, verified no-edit:** a grep of `docs/wiki/pages` for `seed_import`, `validate_seed`, `import_seed` and `role-summary-drafting` returned one hit, `eval-harness.md:306`, which names the fixture's directory and says nothing about its keys or about seed validation. `python -m scripts.wiki_cites`: `OK (0 violation(s), 0 removed cite(s) listed)`, exit 0. **Not verified:** a read for contradiction, not a grounding audit; no page describes seed validation at all, so the new refusal is uncovered, not misstated.

## 2026-12-09 — scoped close-out pass, `fix/specifics-check-nonbullet-lines` (one page edited)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.**

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `hardening.py` (item 197: `compute_fabricated_specifics` also reads prose paragraphs into separate keys and skips a date-verified years figure when the caller passes `as_of`), `evals/runner.py` (passes `as_of` and the role dates), `evals/corpus_drafting_probe.py` (a comment), `dashboard/routes.py` and `dashboard/templates/dashboard.html` (the tile's wording and detail), `evals/TUNING_LOG.md` (one entry).

**Page edited:** `generation-and-grounding`, the `compute_fabricated_specifics` bullet only. The `wiki-scribe` pass produced an edit with line-number cites in prose and a sentence that tied the years skip to `as_of` alone; the orchestrator replaced it with wording in the page's symbol-cite style. A fresh `wiki-grounding-auditor` then checked the final bullet: **SUPPORTED 6 / DRIFTED 0 / UNSUPPORTED 0**, including that "checked the same way" does not overstate (one scoring function serves bullets and prose).

**Pages read, verified no-edit:** `eval-harness` (the `fabricated_specifics` sentences near its `_post_generation_metrics` cite) and `diagnostics-console` (the drill-down mention) describe the metric without saying it reads bullets only; `context-set-contract` and `deterministic-llm-boundary` name the check and say nothing about what lines it reads. `python -m scripts.wiki_cites`: `OK (0 violation(s), 0 removed cite(s) listed)`, exit 0. **Not verified:** the dashboard help text against the wiki's `diagnostics-console` page beyond that one mention.

## 2026-12-10 — scoped close-out pass, `feat/eval-keep-generated-text` (one page edited)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `evals/runner.py` (item 194 preparation: each run keeps its generated texts and any judge reply that gave no usable grade under `{timestamp}.texts/{trace_id}/`, with relative paths on the record) and `evals/README.md` (the same, for readers of a run's output).

**Page edited:** `eval-harness`, one sentence added after the sentence that says where result records are written. The wording came from the branch's implementer and was placed by the orchestrator; a fresh `wiki-grounding-auditor` checked it against `evals/runner.py`: **SUPPORTED 6 / DRIFTED 0 / UNSUPPORTED 0**, including that "each fixture's" does not overstate (the sentence says what the directory holds; an empty or missing text writes no file).

**Pages read, verified no-edit:** no other page describes the layout of a run's output directory; the `diagnostics-console` page reads result records through the dashboard and names none of the new keys. `python -m scripts.wiki_cites`: `OK (0 violation(s), 0 removed cite(s) listed)`, exit 0. **Not verified:** a read of every page that cites `evals/runner.py` for sentences about the judge's parse path.

## 2026-12-10 — scoped close-out check, `fix/console-smoke-cost-copy` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `dashboard/templates/dashboard.html` (item 134: the console's eval cost figures come from one table and say "from about"), `blueprints/diagnostics.py` (a docstring's figures) and `evals/README.md` (call counts and figures corrected).

**Pages read, verified no-edit:** a grep of `docs/wiki/pages` for a dollar figure on a line that mentions smoke, synthetic, eval, tuning or rubric returned nothing, so no page states the figures this branch corrected. `python -m scripts.wiki_cites`: `OK (0 violation(s), 0 removed cite(s) listed)`, exit 0. **Not verified:** a read of the `diagnostics-console` page for sentences about the confirm dialogs' wording.

## 2026-12-10 — scoped close-out check, `fix/capture-cleanup-demo-state` (verified no-edit)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe or auditor ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `scripts/capture_screenshots.py` (item 139: a default run refuses to start over existing demo state and removes only what it created; `--keep-user` and `--purge-demo` are the explicit ways through).

**Pages read, verified no-edit:** a grep of `docs/wiki/pages` for `capture_screenshots`, `purge-demo` and `keep-user` returned one hit, the `ui_pages/` row of `code-module-map`, which names the script as a consumer of the page objects and says nothing about its demo state or cleanup. `python -m scripts.wiki_cites`: `OK (0 violation(s), 0 removed cite(s) listed)`, exit 0.

## 2026-12-10 — scoped close-out pass, `fix/corpus-count-retired` (one page edited)

**Trigger:** branch close-out wiki obligation, scoped to this branch's own diff; mode **diff, scoped**. **`.last_ingest_sha` not advanced.** No scribe ran.

**Wiki-relevant paths (per `scripts/wiki_relevance.py`, `is_wiki_relevant()`):** `static/app.js` (item 60: `_corpusLiveCountText` appends " · N retired" when the loaded list holds retired roles).

**Page edited:** `frontend-wizard`, one sentence added to the paragraph on the experience count. Written by the orchestrator from the function's four lines; a fresh `wiki-grounding-auditor` checked it and the paragraph's earlier sentences: **SUPPORTED 6 / DRIFTED 0 / UNSUPPORTED 0**. `python -m scripts.wiki_cites` was run after the edit; its result is in the run log.

## 2026-12-10 — `/wiki-self-update` whole-window pass, `fix/corpus-prompt-field-issuer` (checkpoint advanced)

**Trigger:** item 202 close-out, and the freshness gate: the branch stood at 76 changed files against the 75-file block threshold. Mode **diff**, whole window `619549af1e7a4ffb4fb54c3c76c67ad2630565e0` → `63cad259`. **`.last_ingest_sha` advanced to `63cad259`.** The owner raised the page cap for this pass ("Full pass, all 37 pages"): a `wiki-scribe` and a `wiki-grounding-auditor` ran on every page that cites a changed source, 38 pages in practice.

**Pages changed (29):** `career-corpus`, `code-module-map`, `consistency-tracks-enforcement`, `context-set-contract`, `corpus-data-model`, `corpus-to-output-reach`, `deterministic-llm-boundary`, `diagnostics-console`, `document-rendering`, `editing-and-refining`, `education-degree-field-rendering`, `engineering-workstreams`, `eval-harness`, `frontend-wizard`, `generation-and-grounding`, `governance-extraction`, `importing-your-experience`, `keyless-client-refusal`, `machine-capability-preflight`, `managing-users`, `non-dependency-downloads`, `project-self-assessment`, `prompt-version-discipline`, `recruiter-pipeline-tab`, `resume-templates`, `route-surface`, `tailoring-a-resume`, `troubleshooting`, `using-the-assistant`. No page created. **Pages audited, no edit:** `application-audit-chain`, `candidate-memory`, `cover-letters`, `downloading-your-documents`, `iteration-audit-chain`, `llm-call-catalog`, `openapi-api-reference`, `pipeline-stages`, `using-sartor`.

**Three catch counts, kept apart.**

- **Cite check** (`python -m scripts.wiki_cites --base HEAD --strict-removed`): the first run after the scribes failed with **E1 ×2** (a new bare line cite on `education-degree-field-rendering` and on `troubleshooting`) and **E4 ×5** (five symbol cites a scribe removed from `prompt-version-discipline`; all five restored). Two later runs failed on the E1 ratchet after bare cites were re-anchored to symbols; `ALLOWED_LINE_CITES` was lowered to match (`education-degree-field-rendering.md` 8 → 7, `governance-extraction.md` 2 → 1). Final run: `OK (0 violation(s), 0 removed cite(s) listed)`, exit 0.
- **Auditor**, first round over 38 pages: 14 pages clean on claims. On the others it reported DRIFTED cites (the `app.py` line count on two pages, a moved charter line range, a bare range cite, one cite that named the wrong source for the five Chromium artifacts) and UNSUPPORTED claims, of which **12 predate this window** and were not written by this pass. The owner chose to correct all 12 ("Fix all 12"): the call-log row writer after item 181 (`keyless-client-refusal`, `diagnostics-console`); the `carry_edits` branch and the count of blueprints the split moved (`route-surface`); the columns on the non-Corpus-Item tables (`corpus-data-model`); a date (`governance-extraction`); the single-run baseline file (`eval-harness`); the live preview scope (`editing-and-refining`); where rename and delete live (`resume-templates`); who consumes the vector-index probe and what a missing install marker reports (`machine-capability-preflight`); Dev mode on an installed package (`using-the-assistant`); the stale "both fields" sentences (`education-degree-field-rendering`). It also reported omissions for items 60, 130, 131, 137, 181, 196, 197 and 202, each closed with one sentence on its page.
- **Re-audit of the orchestrator's corrections** (a fresh auditor per page, 23 pages): 20 clean, **3 caught**: `keyless-client-refusal` (a row is written unstamped when the send itself fails), `corpus-data-model` (the rewrite said none of the three tables has `is_pending_review` or `source`; `ExperienceTitle` has both) and `consistency-tracks-enforcement` (the list intro still said "Three" over four bullets). A second round on those three passed two and caught one more on `corpus-data-model` (`Project` and `Publication` carry the same two columns; a sentence named the wrong function), corrected and audited a third time.
- **Orchestrator review** (step 6, unenforced): rewrote the scribe sentence on `troubleshooting` in plain language; restored the five removed cites and split the `2026-10-17.1` and `2026-10-17.2` history on `prompt-version-discipline`; on `education-degree-field-rendering` rewrote the dedupe paragraph, the round-trip sentence and the personas sentence, and restored a paragraph the scribe had dropped. Several scribe "no edit" reports were thin: the auditor found omissions on pages a scribe had passed (no count kept).

**Owner-directed extras.** Code cites moved out of body sentences into the Grounding header on the four `user` pages that carried them (`importing-your-experience`, `recruiter-pipeline-tab`, `tailoring-a-resume`, `managing-users`); no cite was dropped. `non-dependency-downloads` gained the semantic-search model download. Two code comments that repeated a corrected claim were fixed in the same branch (`dashboard/routes.py:run_detail` docstring, the `preflight.py` `_INSTALL_MARKER` comment); a third suspect, the `hardening.py:assemble_source_union` docstring, was checked and is right, so `context-set-contract` keeps its wording.

**Left as is, with the reason:** `route-surface` does not list the two newer `users.py` behaviours (it defers to `code-module-map`); `diagnostics-console` already covers candidate records near its baseline-views text; `code-module-map`'s deterministic-floor table still lacks `docx_to_persona_html.py` (a standing omission, not from this window).

**Structural check:** every page has an index entry and every index entry a page; no broken `[[backlink]]`; no orphan. `python scripts/wiki_freshness.py` after the advance: exit 0.

**Retune signal:** yes, again. The scribe missed omissions the auditor found, and the auditor's first round did not prevent three errors in the orchestrator's own corrections; the re-audit of corrections is what caught them.

## 2026-12-10 — scoped close-out pass, `feat/call-log-rejection-reason` (two pages edited)

**Trigger:** item 203 adds a `rejection` field to call-log rows whose reply failed validation (`analyzer.py:_rejection_fields`). The branch diff touches two wiki-relevant paths, `analyzer.py` and `SECURITY.md`. Scoped to this branch: the checkpoint is not advanced.

**Pages edited (by the implementer, not the scribe):** `llm-call-catalog` gained a `rejection` paragraph beside `parse_outcome`; `deterministic-llm-boundary` gained one clause on the deferred row.

**Audit (a fresh Sonnet auditor per page, author was not auditor):** `llm-call-catalog` 9 supported, 0 drifted, 0 unsupported. `deterministic-llm-boundary` 3 supported, **1 unsupported**: the clause said none of the reply's own text reaches the row, while the same sentence names the matched handle ids, which are strings from the reply. The orchestrator narrowed it to "the matched handle ids are the only strings the row takes from the reply"; a second fresh auditor passed that clause.

**Checks:** `python scripts/wiki_cites.py` 0 violations (the implementer's run); `python scripts/wiki_freshness.py` exit 0 (6 files since the last ingest, threshold 75).

**Retune signal:** yes, the same class as before: a universal claim written beside its own exception. Caught by the auditor.

## 2026-12-10 — scoped close-out pass, `fix/extraction-placement-handle-leak` (two pages edited)

**Trigger:** item 140 changes the extraction prompt for corpus contexts and bumps `PROMPT_VERSION` to `2026-12-10.2` (`analyzer.py`). Scoped to this branch: the checkpoint is not advanced.

**Pages edited (by the orchestrator, not the scribe):** `prompt-version-discipline` names the new value and what it changed, and keeps the `2026-12-10.1` description as the value before it; `eval-harness` has the version string updated in one phrase. An independent review of the branch found no other wiki sentence describing the `keyword_placement` wording.

**Audit (a fresh Sonnet auditor, author was not auditor):** 7 supported, 0 drifted, 0 unsupported across the two edited spans, including that "for a corpus context" matches the condition in `_analyze_extraction_prompt` and that the legacy branch does not get the new wording.

**Checks:** `python scripts/wiki_cites.py` and `python scripts/wiki_freshness.py` run after this entry (results in the branch handoff).

**Retune signal:** none from this pass.

## 2026-12-10 — scoped close-out pass, `chore/eval-calibration-run` (verified no-edit)

**Trigger:** the branch changes `evals/catalog/costs.json` (re-measured after the calibration run) and adds an entry to `evals/TUNING_LOG.md`. Scoped to this branch: the checkpoint is not advanced.

**Verified no-edit:** `eval-harness` is the only page that mentions `costs.json`, the calibration run or `scenario_misaligned` (grep over `docs/wiki/pages`). It describes how the cost table is measured and read, and states no figure from it, so the new figures change no sentence. No page was edited and no audit was needed.

**Retune signal:** none from this pass.

## 2026-12-11 — scoped close-out check, `chore/board-picks-2026-12` (verified no-edit)

**Trigger:** the branch adds one sentence to a dated erratum in `docs/dev/RELEASE_ARC.md` ("Item 25 was closed on 2026-12-11 for this reason"). The rest of the branch is work items, the board, a ledger line and two record lines, none of which `scripts/wiki_relevance.py` classes as wiki-relevant. Scoped to this branch: the checkpoint is not advanced.

**Verified no-edit:** a grep of `docs/wiki/pages` for `item 25`, `single-threaded` and `threaded=True` returns one page, `diagnostics-console`. It already says the production entry point is threaded and cites `tests/test_production_server_concurrency.py`; it does not mention item 25 or its status. No page was edited and no audit was needed.

**Retune signal:** none from this pass.

## 2026-12-11 — scoped close-out check, `feat/handoff-template-at-own-commit` (verified no-edit)

**Trigger:** the branch changes two files `scripts/wiki_relevance.py` classes as wiki-relevant: `scripts/verify_doc_template.py` (`--event consumed` now checks a handoff against the template at the commit in the handoff stamp) and `docs/dev/maintainer-lane.md` (the session-start step gives the full template path). Scoped to this branch: the checkpoint is not advanced.

**Verified no-edit:** a grep of `docs/wiki/pages` for `verify_doc_template` returns two pages. `consistency-tracks-enforcement` cites `required_headings` and `match_headings`, which are unchanged and still exist; `eval-harness` cites the `fingerprint` read convention, also unchanged. A grep for `event consumed`, `provenance stamp` and `own commit` finds no page that describes the consume step or which template it reads. The two pages that link `maintainer-lane.md` (`code-module-map`, `governance-extraction`) do not describe its session-start step. No page was edited and no audit was needed.

**Checks:** `python scripts/wiki_cites.py`: OK, 0 violations. `python scripts/wiki_freshness.py`: OK, 12 files changed since the last ingest, under the 75-file block threshold.

**Retune signal:** none from this pass.

## 2026-12-11 — scoped close-out pass, `feat/profile-delete` (3 pages edited)

**Trigger:** the branch adds `DELETE /api/users/<username>` (`blueprints/users.py:delete_user`), makes `update_config` answer 404 for a user that does not exist, adds the Settings control (`static/app.js:deleteProfile`, `#deleteProfileSection` in `templates/index.html`) and rewrites "Removing a person" in `docs/user/coaching.md`. All four files are wiki-relevant. Scoped to this branch: the checkpoint is not advanced.

**Pages:** `route-surface` (the `blueprints/users.py` item now describes the delete route and the `update_config` 404), `managing-users` (new section "Deleting a user", three Grounding lines), `code-module-map` (`users.py` 7 to 8 routes, total 122 to 123).

**Scribe, then orchestrator corrections:** the scribe's `route-surface` text had a link with a symbol in its target, `[synthesis]` tags on claims the docstring states directly, and a garbled sentence; the orchestrator rewrote the item against the source, and rewrote it again after a code review changed the removal order (folders, then the row, then the config). The scribe's `managing-users` section ended with a vague sentence about "system logs" tagged `[synthesis]`; the orchestrator replaced it with the two things the docstring says stay (call-log rows, annotation fixtures) and dropped advice the source does not give.

**Audit (fresh auditor per page, after the corrections):** `managing-users` 10 supported, 0 drifted, 0 unsupported. `code-module-map` both numbers supported by count (8 and 123). `route-surface` nine claims supported and one unsupported: "the one hard delete" is contradicted by `blueprints/templates.py:delete_persona`, which removes a file and a row. Corrected to "the route that deletes a whole profile"; a second fresh auditor found that supported.

**Checks:** `python scripts/wiki_cites.py`: OK, 0 violations. `python scripts/wiki_freshness.py`: OK, 16 files changed since the last ingest, under the 75-file block threshold.

**Retune signal:** the scribe again wrote a `path:symbol` link target and tagged directly-stated claims `[synthesis]`. One pass, two pages; not yet a pattern worth a brief change.

## 2026-12-11 — scoped close-out check, `fix/merge-guard-heredoc-continuation` (verified no-edit)

**Trigger:** the branch changes one line each in `AGENTS.md` and `docs/dev/architecture.md` (the full eval run's cost, now "from about $0.55 to $0.60"), both wiki-relevant. Its code change, `scripts/enforcement/guards/block_merge_to_main.py`, is not classed as wiki-relevant. Scoped to this branch: the checkpoint is not advanced.

**Verified no-edit:** a grep of `docs/wiki/pages` for `0.30-0.40`, `0.55`, `block_merge_to_main` and `block-merge-to-main` returns no line, so no page states the figure and none describes the guard's heredoc handling. No page was edited and no audit was needed.

**Retune signal:** none from this pass.

## 2026-12-11 — scoped close-out pass, `fix/keyboard-reorder-instrument` (1 page edited)

**Trigger:** the branch changes `scripts/ci_wait.py`, which is wiki-relevant: it now reads the `ux` tier's pre-drain report and exits 3 on an unintended stall (item 30). `scripts/flake_rates.py` changes too and is not classed as wiki-relevant; no page mentions it (grep). Scoped to this branch: the checkpoint is not advanced.

**Page:** `code-module-map`, the `scripts/ci_wait.py` row: one sentence on the pre-drain arm and a `scan_predrain` cite. Written by the orchestrator (one sentence, no scribe), audited by a fresh auditor.

**Audit:** five claims supported, none drifted, none unsupported. The auditor flagged an omission: `--no-rerun-scan` returns before either scan runs. Corrected by adding "`--no-rerun-scan` skips both log scans and says so", and the script's own skip message now names pre-drain stalls. That added sentence restates the auditor's own reading of `_run` and was not sent for a second audit.

**Checks:** `python scripts/wiki_cites.py`: OK, 0 violations.

**Retune signal:** none from this pass.

## 2026-12-11 — scoped close-out check, `docs/handoff-template-text` (verified no-edit)

**Trigger:** the branch edits three lines of `docs/dev/AGENT_HANDOFF_TEMPLATE.md` (the two gate lines, and the pointer in binding rule 3) and removes one reviewed exception from `scripts/doc_lints.py`. Both files are wiki-relevant. Scoped to this branch: the checkpoint is not advanced.

**Verified no-edit:** a grep of `docs/wiki/pages` for `AGENT_HANDOFF_TEMPLATE` and `handoff template` returns one line, in `consistency-tracks-enforcement`, about the recurrence section, which is unchanged. The pages that mention `doc_lints` (`code-module-map`, `docs-information-architecture`) describe its rules and do not list its reviewed exceptions. No page quotes any of the three lines. No page was edited and no audit was needed.

**Second commit, same branch:** the exit-3 sentence in the template, `docs/dev/maintainer-lane.md` and `docs/dev/n1-baseline-pipeline.md` now names the pre-drain stall. A grep of `docs/wiki/pages` for `green-after-retries` returns one line, the `scripts/ci_wait.py` row of `code-module-map`, which was corrected and audited on `fix/keyboard-reorder-instrument`. No page edit.

**Retune signal:** none from this pass.

## 2026-12-11 — scoped close-out check, `docs/charter-c9-step-cite` (verified no-edit)

**Trigger:** the branch changes one citation in clause C-9's source note in `docs/governance/charter.md` (the consume rule is the maintainer lane's close-out step 5, not `AGENTS.md`'s step 4) and adds a dated entry beside it. The file is wiki-relevant. Scoped to this branch: the checkpoint is not advanced.

**Verified no-edit:** a grep of `docs/wiki/pages` for `close-out step 4` and for `step 4` near `consum` returns no line. No page repeats the citation. No page was edited and no audit was needed.

**Retune signal:** none from this pass.

## 2026-12-11 — scoped close-out check, `chore/session-wrap-2026-12-11` (verified no-edit)

**Trigger:** the branch adds a subsection to `docs/dev/tooling.md` listing five harmless spellings the `block-merge-to-main` guard refuses. The file is wiki-relevant. The rest of the branch is work items, flake-rate shards and a handoff. Scoped to this branch: the checkpoint is not advanced.

**Verified no-edit:** a grep of `docs/wiki/pages` for `over-block` and for `block-merge-to-main` returns no line. No page describes what the guard refuses. No page was edited and no audit was needed.

**Retune signal:** none from this pass.

## 2026-12-12 — scoped close-out check, `fix/reorder-stall-capture` (verified no-edit)

**Trigger:** the branch adds two rules to `.gitattributes` (`*.log` and `*.tsv`, both `text eol=lf`), which is wiki-relevant. The rest of the branch is a diagnosis dossier with its captured run files, work items and a ledger file, none wiki-relevant by `scripts/wiki_relevance.py`. Scoped to this branch: the checkpoint is not advanced.

**Verified no-edit:** a grep of `docs/wiki` for `gitattributes` returns lines in this log only. No page describes the line-ending rules. No page was edited and no audit was needed.

**Retune signal:** none from this pass.

## 2026-12-12 — scoped close-out pass, `fix/profile-delete-leftovers` (two pages edited)

**Trigger:** the branch changes `blueprints/users.py` (`delete_user`: a second row delete after the config has gone, and a 403 for the sample profiles) and `static/app.js` (`onUserSelect` clears the page's application handles on a change of profile). Both are wiki-relevant by `scripts/wiki_relevance.py`. Scoped to this branch: the checkpoint is not advanced.

**Edited:** `pages/route-surface.md`, the `blueprints/users.py` bullet (the sample-profile refusal; "with one DELETE" replaced by the order as it now is and the second delete). `pages/managing-users.md`, `## Deleting a user` (one sentence: the sample profiles cannot be deleted and the app says so). Each by a `wiki-scribe`; the orchestrator re-wrote the scribe's clause about the second delete in `route-surface.md`, which read as contradicting "the config last" and ran past the page's line width.

**Audited:** each changed passage by a fresh `wiki-grounding-auditor`, every claim in the passage and not only the new ones. `route-surface.md` bullet: SUPPORTED 10, DRIFTED 0, UNSUPPORTED 0. `managing-users.md` section and its cite block: SUPPORTED 11, DRIFTED 0, UNSUPPORTED 0. The auditors read the working tree; neither page's other sections were audited.

**Verified no-edit:** the `onUserSelect` change. The scribe judged it internal page state that does not belong in the user-tier section. A grep of `docs/wiki/pages` for `_composeApplicationId` and `lastContextPath` returns six lines, all in `pages/frontend-wizard.md` (what each step is gated on, and that no live path was found where `lastContextPath` is set while `_composeApplicationId` is null). The orchestrator read them against the change: the two handles are cleared together, so none of the six is made false, and no line on that page says what a change of profile does to them. That page was not edited and not audited. (This paragraph first said the grep returned no line; that was written before the grep was run and was wrong.)

**Retune signal:** none from this pass.

## 2026-12-12 — scoped close-out pass, `fix/reserved-profile-names` (two pages edited)

**Trigger:** the branch changes `blueprints/users.py` (`create_user` refuses reserved and taken names; `delete_user` deletes the row once, under `PROFILE_LOCK`; `update_config` looks the profile up again under the lock), `web_infra/provisioning.py` (`PROFILE_LOCK`), `blueprints/corpus/curation.py` (`upload_resume` writes under the lock), `static/app.js` and `templates/index.html` (Settings hides the delete section for a sample profile). All five are wiki-relevant.

**Edited:** `pages/route-surface.md`, the `blueprints/users.py` bullet: what `create_user` refuses; the second row delete replaced by the lock; what a failed row delete answers. `pages/managing-users.md`: one sentence under "Adding a user" (names a new user cannot take) and one under "Deleting a user" (the section is not shown for a sample profile). Each page was written by a `wiki-scribe`. The orchestrator then re-wrote two sentences of the `route-surface.md` bullet (the lock is taken only when a row is created; a failed row delete keeps the config) and, after the first audit, one clause of `managing-users.md`.

**Audited:** each changed passage by a fresh `wiki-grounding-auditor`, every claim in the passage. First round: `managing-users.md`, SUPPORTED 11, UNSUPPORTED 1 ("the form shows a message": the page reports a refusal with a browser alert); `route-surface.md`, SUPPORTED 12, but the auditor's quotes show it read the bullet before the orchestrator's two sentences landed, so that result is not counted. Second round, on the committed text (`3715732d`), a fresh auditor per page: `route-surface.md` bullet SUPPORTED 21, DRIFTED 0, UNSUPPORTED 0; `managing-users.md` "Adding a user" paragraph SUPPORTED 11, DRIFTED 0, UNSUPPORTED 0, with one unchanged clause (the pointer to importing a résumé) outside the sources it was given.

**Not edited:** the `upload_resume` change. A grep of `pages/route-surface.md` for `upload` returns one line, the `curation.py` bullet's list of what that file holds; it says nothing about how an upload is ordered against a delete. The "Deleting a user" paragraph of `managing-users.md` was audited in the first round only; its changed sentence was not touched afterwards.

**Checkpoint:** not advanced (scoped pass).

**Retune signal:** an auditor dispatched in the same batch as an orchestrator edit can read the page before the edit lands. Dispatch the audit after the edit's result is back.

## 2026-12-12 — scoped close-out pass, `feat/personal-detail-check` (verified no-edit)

**Trigger:** the branch touches two wiki-relevant paths, `docs/dev/RELEASE_ARC.md` and `docs/dev/RELEASE_CHECKLIST.md`. In each, one line changed: the account segment of a local path became `<acct>` (item 213's scrub). The other paths on the branch (`scripts/enforcement/personal_detail.py`, its test, eight dossiers, `CHANGELOG.md`, `docs/dev/tooling.md`, the item file) are not classified wiki-relevant by `scripts/wiki_relevance.py`.

**Verified no-edit:** no wiki page quotes either changed line. The check this branch adds reads every tracked file, `docs/wiki/` included, and reports no finding after the scrub, so no page held the path that was replaced. No scribe or auditor was run, because no page text changed.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-12 — scoped close-out pass, `feat/personal-detail-commit-guard` (verified no-edit)

**Trigger:** the branch adds a guard, `block-personal-detail`, and touches four paths `scripts/wiki_relevance.py` classifies as wiki-relevant: `CLAUDE.md` (one hook bullet; "seven Bash-matcher guards" became eight), `docs/dev/tooling.md` (one roster row; the personal-detail paragraph rewritten as two halves), `docs/governance/enforcement.md` (one guard name added to the git-hook row of the reach table) and `scripts/enforcement/adapters/git_hook.py` (the guard added to `_pre_commit`).

**Verified no-edit:** `pages/governance-extraction.md` is the page that describes guard routing. Its list (lines 150 to 152) names the guards on the Claude-Code-only path; the new guard is routed by `git_hook.py`, so it does not belong in that list and the list is still complete. A grep of `docs/wiki/pages` for `fourteen`, `seven Bash`, `seven guards`, `six guards` and `personal` returned no line about a guard count or the personal-detail check, so no page states a number or a limit this branch changed. `pages/consistency-tracks-enforcement.md:142` says the git-hook adapter is tool-agnostic, which still holds. No scribe or auditor was run, because no page text changed.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-13 — scoped close-out pass, `fix/profile-delete-uncovered` (two pages edited)

**Trigger:** the branch changes `blueprints/users.py` (`create_user` refuses a name that still has a row or a folder holding something under it, through the new `_profile_leftovers`) and `static/app.js` (`onUserSelect` resets the previous profile's run through the new `_resetRunState`, which "Start new tailoring" now shares). Both are wiki-relevant.

**Edited:** `pages/route-surface.md`, the `blueprints/users.py` bullet: what `create_user` refuses for a name with no config, the `leftovers` key, the lock, and the answer when the check raises. `pages/managing-users.md`: one sentence under "Adding a user" (a name with data still stored under it) and one under "Switching users" (what is cleared from the page). A `wiki-scribe` drafted each page. The orchestrator did not keep either draft as written. The `managing-users.md` draft joined the paragraph's lines and dropped part of an existing sentence ("Once you have several people set up, a searchable list of candidates appears"), so the page was restored from git and the two sentences were placed by hand. The `route-surface.md` draft said the helper "queries the database index" and returns into the response body; the orchestrator re-wrote the passage against the code.

**Audited:** each changed passage by a fresh `wiki-grounding-auditor`, dispatched after the edits had landed. `managing-users.md`, both sentences: SUPPORTED 7, DRIFTED 0, UNSUPPORTED 0. `route-surface.md`, first round: SUPPORTED 8, UNSUPPORTED 1 ("holding at least one entry" left out that a folder which is there but cannot be listed also refuses the name). The orchestrator added that clause. Second round, a fresh auditor on the corrected passage: SUPPORTED 9, DRIFTED 0, UNSUPPORTED 0. `python scripts/wiki_cites.py` printed `wiki_cites: OK (0 violation(s), 0 removed cite(s) listed)` before the correction and again after it.

**Not edited:** `pages/frontend-wizard.md`. A grep of `docs/wiki/pages` for `startNewTailoring` and `_resetRunState` returned no line, and that page's `onUserSelect` passages are about the landing tab and the status write, which this branch does not change.

**Checkpoint:** not advanced (scoped pass).

**Retune signal:** a scribe told to add one sentence re-flowed the paragraph and lost existing text. Diff every scribe edit line by line before the audit; a scribe's report of what it added does not show what it removed.

## 2026-12-13 — scoped close-out pass, `fix/created-profile-selection` (verified no-edit)

**Trigger:** the branch changes `static/app.js` (`createUser` selects the profile name from the server's answer instead of the name as typed), a path `scripts/wiki_relevance.py` classifies as wiki-relevant.

**Verified no-edit:** `grep -rn "createUser" docs/wiki/pages` returns two lines. `pages/managing-users.md:9` names `createUser` in its grounding stamp only, and a search of that page for "select" finds the delete section alone: the page does not say which name is selected after a create. `pages/frontend-wizard.md:494` says `createUser` arms the help tour, which this branch keeps. No page states the behaviour that changed, so no page is edited. No scribe or auditor ran.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-13 — scoped close-out pass, `chore/fixture-addresses-example-com` (verified no-edit)

**Trigger:** the branch changes one word in a docstring of `generator.py` (a made-up address in an example of a glued header line moves to `example.com`), a path `scripts/wiki_relevance.py` classifies as wiki-relevant. `scripts/enforcement/personal_detail.py`, the other non-test file it touches, is not wiki-relevant by `is_wiki_relevant`.

**Verified no-edit:** a grep of `docs/wiki/pages` for `ex.com` and for `ALLOWED_ADDRESSES` returns no line; no page quotes the example or the allow-list. No behaviour of `generator.py` changes. No scribe or auditor ran.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-13 — scoped close-out pass, `feat/settings-help-bubble` (item 138)

**Trigger:** the branch changes `static/app.js` (`_initHelp` accepts the Settings drawer; `openSettingsDrawer`'s Tab trap reads visible controls at each keypress; a `settingsDrawer` help entry), a path `scripts/wiki_relevance.py` classifies as wiki-relevant. `static/style.css` and `docs/user/walkthrough.md` change too.

**Edited:** `pages/frontend-wizard.md`, "In-app help + the KW3 first-run tour": four sentences added after the `_initHelp` sentence (the drawer is a registered block that is not a `.cb-panel`; where the icon goes; the shared raised `z-index` rule; the Tab trap), and the next sentence's opening reworded to carry on from them. **Written by the orchestrator, not a scribe**: the change was two facts in one paragraph, and a scribe told to add a sentence has re-flowed and dropped text before (the retune signal above).

**Audited:** the passage, by a fresh `wiki-grounding-auditor` reading the working tree after the edit had landed, told to refute each claim: SUPPORTED 8, DRIFTED 0, UNSUPPORTED 0. Its line numbers were not re-checked by me; the claims are the ones I wrote from the code.

**Not edited:** `pages/managing-users.md` and `pages/importing-your-experience.md` mention the Settings drawer for its fields and its delete control, which this branch does not change. No page describes the drawer's Tab trap. A branch earlier in this run, `test/reorder-stall-request-times`, touches no wiki-relevant path by `is_wiki_relevant`.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-13 — scoped close-out pass, `feat/education-import-review` (item 105)

**Trigger:** the branch changes `db/models.py`, `db/build_context.py`, `corpus_to_json_resume.py`, `onboarding/extract_experiences.py`, `onboarding/corpus_import.py`, `blueprints/corpus/career_assets.py`, `blueprints/corpus/_shared.py`, `blueprints/corpus/curation.py`, `analyzer.py` (`PROMPT_VERSION` only) and `static/app.js`: a résumé import now stores education entries as rows waiting for review.

**Edited (by the orchestrator, not a scribe; same reason as the entry above):**

- `pages/career-corpus.md`, "Education & certifications": the sentence that said there is no review step now says typed entries need none and imported education entries are accepted or rejected; certifications are not imported.
- `pages/corpus-data-model.md`: one sentence added (`Education` carries `is_pending_review` and `source` since migration `0017`, no CHECK on `source`); one sentence corrected (the prompt builder reads active, not-pending `Education` rows; `Certification` is still read without an `is_active` filter).
- `pages/importing-your-experience.md`: the grounding header names `extract_resume` and `_insert_pending_education`; two sentences on education added to "Import a résumé".

**Audited:** the changed passages on all three pages by one fresh `wiki-grounding-auditor` reading the working tree, told to refute: `career-corpus.md` SUPPORTED 7, `corpus-data-model.md` SUPPORTED 2, `importing-your-experience.md` SUPPORTED 2; DRIFTED 0, UNSUPPORTED 0. It also reported a stale module docstring in `blueprints/corpus/career_assets.py` (not a wiki claim), corrected on the branch. `scripts/wiki_cites.py` ran through `tests/test_wiki_cites.py`.

**Not edited:** `pages/corpus-to-output-reach.md` says the context builder "formats education and certification entries for the prompt", which still holds. `pages/education-degree-field-rendering.md` is about the degree and field mapping, unchanged. `pages/context-set-contract.md` names `education_lines`, whose shape is unchanged. `pages/code-module-map.md` names `extract_experiences`, which still exists.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-13 — scoped close-out pass, `chore/scroll-creep-xfail-counts` (item 62; verified no-edit)

**Wiki-relevant path touched:** `static/app.js` (the wrapped `window.scrollTo` / `scroll` / `scrollBy` and `scrollIntoView`, beside `_scrollInterruptGen`: an explicit scroll made while a smooth scroll may be moving is applied once more in the next animation frame).

**Verified no-edit:** a search of `docs/wiki/` for `_scrollInterruptGen`, `_captureScrollY`, `scroll restore` and `scrollIntoView` returns no page, so no page states anything this change makes false. No scribe or auditor ran. The other changed paths (`CHANGELOG.md`, one test file, one work item, a dossier addendum) are not wiki-relevant by `is_wiki_relevant`.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-13 — scoped close-out pass, `fix/call-log-append-lock` (item 208; verified no-edit)

**Wiki-relevant path touched:** `analyzer.py` (`_emit_call_log` now takes a lock on the log file for its one write; new helpers `_lock_call_log` and `_unlock_call_log`).

**Verified no-edit:** three pages name `_emit_call_log` (`pages/deterministic-llm-boundary.md`, `pages/llm-call-catalog.md`, `pages/prompt-version-discipline.md`). Each says that every call's record reaches the log through it and what the record holds. None says how the line is written to the file, so no page states anything this change makes false. A search of `docs/wiki/pages/` for "append" finds nothing about the log's write. No scribe or auditor ran. The other changed paths (`CHANGELOG.md`, one test file, one work item, a diagnosis file) are not wiki-relevant by `is_wiki_relevant`.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-13 — scoped close-out pass, `chore/later-run-picks` (item 212; verified no-edit)

**Wiki-relevant path touched:** `analyzer.py`, two docstring sentences only (`_call_llm_streaming`, `_parse_or_retry`): the cache minimum is per model, and a Haiku 4.5 request under 4,096 tokens is not cached.

**Verified no-edit:** no behaviour changed, so no page can have become false through this change. Whether any page repeats the old, Sonnet-only wording of the cache rule was not searched for; that would be a page defect that predates this branch. No scribe or auditor ran. The other changed paths (work items, the board, a ledger file) are not wiki-relevant by `is_wiki_relevant`.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-14 — scoped close-out pass, `feat/unattended-run-method` (item 221; verified no-edit)

**Wiki-relevant paths touched:** `docs/dev/unattended-runs.md` (new), `scripts/doc_registry.py` (one `PUBLISHED` entry for it), `docs/dev/tooling.md` (one sentence on the `restore-evidence` row), `docs/dev/README.md` (one runbook line), and two new files under `docs/dev/diagnosis/`.

**Verified no-edit:** three pages name these files (`pages/code-module-map.md`, `pages/docs-information-architecture.md`, `pages/governance-extraction.md`). Each describes the registry as the one list of published docs and the maintainer lane's place; none gives a count of published docs or lists the runbooks, so one added entry makes no sentence false. No page names `restore-evidence`, `restore_evidence` or `claude_context_hook`. No page describes unattended runs; a page for them was not written. No scribe or auditor ran. `scripts/enforcement/adapters/claude_context_hook.py` is not wiki-relevant by `is_wiki_relevant`.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-14 — scoped close-out pass, `fix/handle-strip` (item 205; one page edited)

**Wiki-relevant paths touched:** `analyzer.py` (`_strip_shown_handles`, `_strip_clarify_reasoning`, and their calls in `clarify`, `clarify_iteration`, `recommend_bullets`), `hardening.py` (`strip_prose_handles` and its helpers).

**Edited:** `pages/eval-harness.md`, the "Leaked-handles detection" paragraph: the leak report now reads the cleaned `clarify.reasoning` and recommend rationales, and a clarify reply that names its own questions is counted only where the strip leaves the id. Written by the orchestrator, not the scribe (three sentences). Audited by one `wiki-grounding-auditor`: the added sentence SUPPORTED; it found the sentence before it overbroad, which was then qualified. The recommend-rationale sentence was added after that audit, from the code reviewer's finding (`evals/runner.py:1754`), and was not audited separately. `scripts/wiki_cites.py`: 0 violations.

**Verified no-edit:** `pages/deterministic-llm-boundary.md` describes the handle guard's rejection and retry, which this change does not touch.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-14 — scoped close-out pass, `chore/run-picks-2026-12-14` (one page edited)

**Wiki-relevant paths touched:** `docs/dev/record-errata.md` (new), `docs/dev/docs-ia-design.md` (§3 rule 1 points to it), `docs/dev/unattended-runs.md` (reworded as one method among several).

**Edited:** `pages/docs-information-architecture.md`, the link-policy rule 1 line: a record found to be wrong is corrected in `docs/dev/record-errata.md`, not in the record. Written by the orchestrator (one sentence); not audited by a subagent. `scripts/wiki_cites.py`: 0 violations.

**Verified no-edit:** no page names `docs/dev/unattended-runs.md` (grep of `docs/wiki/pages/` for `unattended-runs`: none). Re-checked after a second edit to it on this branch (build order step 4: stacked pull requests get no CI until closed and reopened, item 224): still none.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-15 — scoped close-out pass, `feat/run-queue-loop` (no page edited)

**Wiki-relevant paths touched:** `docs/dev/run-unit-orientation.md` (new), `docs/dev/tooling.md` (the restore-evidence row: `clear` in its matcher, the run-queue view), `docs/dev/unattended-runs.md` (a second method, one fresh session per unit; the plan gate's stamp and subagents).

**Verified no-edit:** a grep of `docs/wiki/pages/` for `unattended-runs`, `run-unit-orientation`, `restore-evidence`, `plan_replay`, `SessionStart`, `plan_gate` and `plan gate` finds none; the one hit for `docs/dev/tooling.md`, `pages/docs-information-architecture.md:63`, states the roster rule (a doc that enumerates must match the code), which this branch follows and does not change.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-15 — scoped close-out pass, `chore/handoff-ledger-shrink` (no page edited)

**Wiki-relevant paths touched:** `docs/governance/charter.md` (W-1.4 amended: the carried section's three parts and its 150-line bound), `docs/governance/enforcement.md` (the carry-forward row names the size check), `docs/dev/AGENT_HANDOFF_TEMPLATE.md` (the carried heading and guidance, the `max-lines` marker), `docs/dev/maintainer-lane.md` (step 0's two lines), `docs/dev/unattended-runs.md` (the shrink is adopted), `scripts/verify_doc_template.py` (`check_line_limits`, `section_line_limits`; `parse_headings` also skips `~~~` fences).

**Verified no-edit:** a grep of `docs/wiki/pages/` for `verify_doc_template`, `AGENT_HANDOFF_TEMPLATE`, `W-1.4`, `carry-forward`, `still-open`, `max-lines` and `Carried-forward` finds two pages that bear on this. `pages/consistency-tracks-enforcement.md:111-119` says every template heading at `##` or deeper is required, in order; that is unchanged (`required_headings`, `match_headings`). `pages/governance-extraction.md:118` names W-1's cumulative carry-forward ledger; W-1.4's first sentence, one cumulative open backlog, is unchanged. The other hits use the words in unrelated senses.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-15 — scoped close-out pass, `chore/dependabot-docker-entry` (item 218; verified no-edit)

**Wiki-relevant paths touched:** `Dockerfile` (the comment above `FROM`, reworded within the same lines, so no later line moves), `docs/governance/enforcement.md` (the E-2 row names `docker` among Dependabot's ecosystems).

**Verified no-edit:** no page names `Dockerfile`, `dependabot` or `Dependabot`, (`grep` over `docs/wiki/`, log excluded). The pages that cite `enforcement.md` (`pages/consistency-tracks-enforcement.md`, `pages/docs-information-architecture.md`, `pages/governance-extraction.md`) cite other sections and name no E-2 badge or ecosystem. `scripts/wiki_cites.py`: 0 violations. No scribe or auditor ran.

## 2026-12-15 — scoped close-out pass, `feat/wiki-coverage-ledger` (no page edited)

**Wiki-relevant paths touched** (`is_wiki_relevant()` over `git diff --name-only 003aed45..HEAD`): `.gitattributes` (`coverage.jsonl text eol=lf`), `docs/dev/AGENT_HANDOFF_TEMPLATE.md` (the `<!-- generated-line: wiki-freshness -->` marker and its guidance in "What just landed"; no verbatim section changed), `scripts/verify_doc_template.py` (`generated_line_kinds`, `check_generated_lines`, `GENERATED_LINE_CHECKERS`, called from `main()`). `scripts/wiki_freshness.py`, `docs/wiki/SCHEMA.md` and `commands/wiki-self-update.md` are on the diff but not wiki-relevant.

**Verified no-edit:** a grep of `docs/wiki/pages/` and `overview.md` for `verify_doc_template`, `AGENT_HANDOFF_TEMPLATE`, `gitattributes`, `generated-line`, `coverage.jsonl`, `last_ingest_sha`, `wiki_freshness` and `freshness` finds three passages that bear on this. `pages/consistency-tracks-enforcement.md:111-119` (every template heading at `##` or deeper is required, in order, through `required_headings` and `match_headings`) is unchanged: `validate()` is untouched and the new check runs beside it. `pages/eval-harness.md:350` (the fingerprint convention) is unchanged. `pages/llm-wiki-design.md:80-85` (manual ops plus a commit-time reminder, no auto-ingest) still holds.

**Coverage ledger:** no record appended. This pass is the branch that builds the ledger, inside run `loop-2026-12-15`, whose stop rule forbids lowering the figure the merge guard reads during the run (`docs/dev/blast-radius/wiki-coverage-ledger.md`, "Deferred"). The first record comes from the next scoped pass after merge.

**Checkpoint:** not advanced (scoped pass).

## 2026-12-15 — scoped close-out pass, `feat/run-loop-hardening` (one row edited)

**Mode:** scoped, the branch's own diff `8b378a00..d7733966`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff): `scripts/gate.py`, `docs/dev/run-unit-orientation.md`, `docs/dev/unattended-runs.md`.

**Edited:** `pages/code-module-map.md`, the `scripts/gate.py` row: one sentence on `--fast` (every step but `pytest -m ux`, `"scope": "fast"`, never the gate: plain `--result` refuses it, `--result --fast` accepts a fast or a full run) and the cite `scripts/gate.py:_FAST_SKIPS`. Author: the Haiku `wiki-scribe`; word-diff checked, nothing removed.

**Verified no-edit:** no page names `run-unit-orientation`, `unattended-runs`, `run_queue` or `run_loop` (grep over `docs/wiki/pages/`).

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): 0, on every run.
- **Auditor** (Sonnet, separate context): 16 SUPPORTED / 0 DRIFTED / 0 UNSUPPORTED, 1 page.
- **Review** (orchestrator): 1. The scribe's clause "is what a unit of a long run passes before `scripts/run_queue.py` marks it `done`" read narrower than the code, because `done` also accepts a full run. The auditor passed it. My rewording named `scripts/run_queue.py`, and `test_relevant_overrides_equal_wiki_cited_mixed_files` then failed, the same trap as b2 of run `loop-2026-12-15`: a wiki cite of a mixed-prefix path needs a `RELEVANT_OVERRIDES` entry, a gated surface this branch's plan does not cover. The clause was dropped; the row now describes only `gate.py`'s own behaviour.

**Lint (scoped):** no page, backlink or index entry added. `tests/test_doc_links.py` and `tests/test_wiki_relevance_classification.py`: 9 passed after the change.

**Coverage ledger:** one record, `--tip d7733966`: `scripts/gate.py` edited, the two run docs verified-no-edit. **Checkpoint:** not advanced (scoped pass).

**Re-recorded at `b57cdde6`:** `docs/dev/unattended-runs.md` changed again after the record above (the sitting rule on other sessions); still cited by no page, so verified no-edit, one more coverage record.

## 2026-12-16 — scoped close-out pass, `chore/run-loop-2026-12-17` (no page edited)

**Mode:** scoped, the branch's own diff `29ca0bb8..b86c5ab5`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff): `docs/dev/unattended-runs.md`, `evals/README.md`, `scripts/check_doc_links.py`.

**Verified no-edit:** no page names `unattended-runs`, `run_queue` or `run_loop` (grep over `docs/wiki/pages/`). `pages/eval-harness.md` cites `evals/README.md` at §"Interpreting results" and the `fixture_hash` row, and `pages/diagnostics-console.md` at §"How to read"; none cites the "Scoring convention" line that changed (four to seven rubrics), and no page states a rubric count. `pages/docs-information-architecture.md:51,55` describes what `check_doc_links.py` reads (the moved-paths map, `doc_corpus.py`), which the `sys.path` change for `python -m` does not touch. `scripts/wiki_cites.py --base HEAD`: 0 violations. No scribe or auditor ran.

**Coverage ledger:** one record, `--tip b86c5ab5`, the three paths verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-17 — scoped close-out pass, `chore/run-loop-2026-12-18` (one cite re-anchored)

**Mode:** scoped, the branch's own diff `35a5cdfd..7416d91a` (`git diff main...HEAD`). **Wiki-relevant paths** (`is_wiki_relevant()` over the diff): `blueprints/corpus/career_assets.py`, `blueprints/corpus/curation.py`, `onboarding/corpus_import.py`, `static/app.js`, `evals/README.md`, `docs/dev/unattended-runs.md`, and the six scripts `scripts/check_doc_frontmatter.py`, `check_doc_single_home.py`, `check_docs_site_mermaid.py`, `doc_lints.py`, `docs_move.py`, `project_docs_to_mdx.py`.

**Edited:** `pages/education-degree-field-rendering.md`, the "Institution-less entries" paragraph: the cite `blueprints/corpus/career_assets.py:104-106` re-anchored to `:150-152` (create) and `:245-247` (edit). The anchor was already stale on `main` (the create check sat at line 111), and this branch's item-236 edits moved it again. `wiki_cites.py` does not check a line range written in prose, so it passed both before and after (item 178's class). Edited by the orchestrator, no scribe: a re-anchor, no new sentence.

**Verified no-edit:**
- `pages/career-corpus.md` (Education & certifications) and `pages/importing-your-experience.md` cite `_insert_pending_education`, `career_assets.py` and the `curation.py` ingest route for the review flow (accept, reject, soft-retire); none states which flag changes the update route allows, the import report's counts, or an institution length, so the stricter flags, `education_pending` and the 200-character cap contradict nothing there.
- `pages/frontend-wizard.md:155-158` describes `switchTopTab`'s raw scroll cancel, which the reduced-motion helper `_scrollBehavior()` does not touch; no page names the smooth `scrollIntoView` sites.
- `pages/eval-harness.md:121-122` says `--subset full` runs every rubric in `evals/rubrics/` via `_select_rubrics`, which agrees with the README's new rubric table and `--subset` row; no page states a rubric count.
- `pages/code-module-map.md:156-160` and `pages/docs-information-architecture.md` describe what the six scripts do, not how they are invoked; the `__package__`-guarded `sys.path` line changes neither.
- No page names `unattended-runs`, `run_queue` or `run_loop` (grep over `docs/wiki/pages/`).

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)".
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the re-anchored paragraph): 6 SUPPORTED / 0 DRIFTED / 0 UNSUPPORTED. It also reported that `docs/dev/diagnosis/b1-education-render.md:352-353` carries the same stale anchors (`:104-106`, `:168-172`); that file is a record, not rewritten here.
- **Review** (orchestrator): the stale anchor itself, found by reading the paragraph against the moved code.

**Coverage ledger:** one record, `--tip 7416d91a`: `career_assets.py` edited, the rest verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-20 — scoped close-out pass, `chore/run-loop-2026-12-19` (three passages edited)

**Mode:** scoped, the branch's own diff `origin/main...HEAD` (`4ce70185`, whose tree is `2fad5753`'s, to `d0c0aa2a`). **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 12): `app.py`, `blueprints/generation.py`, `hardening.py`, `pdf_render.py`, `scripts/ci_wait.py`, `scripts/wiki_freshness.py`, `scripts/work_items.py`, `docs/dev/architecture.md`, `docs/dev/run-unit-orientation.md`, `docs/dev/tooling.md`, `docs/dev/unattended-runs.md`, `docs/dev/work/SCHEMA.md`.

**Edited** (by the orchestrator, no scribe):
- `pages/document-rendering.md`, `.pdf` section: it said `render_pdf` writes the rendered HTML to a temp file in the template's folder. False since item 49 (`pdf_render.py:render_pdf` now opens the template's `file://` URL and `set_content`s the HTML; no file is written). Rewritten to the new mechanism.
- `pages/code-module-map.md`, the `scripts/work_items.py` row: added item 242's rule for closing a `decision_owner = "user"` item and its grandfather set, and item 82's one header population; three symbol cites added. Unit `tools1` left this row for this pass.
- `pages/code-module-map.md`, the `scripts/ci_wait.py` row: added item 224's non-`main` base (exit 4) and item 79's read retries; three symbol cites added. Unit `tools2` left this row for this pass.

**Verified no-edit:**
- No page cites a line of any of the 12 files (a scratch map of every `path:line` cite through the diff's hunks found none); the wiki cites them by symbol.
- `pages/diagnostics-console.md:319-321` says Flask's `run()` defaults `threaded=True`: still true; `app.py` now also names it.
- `pages/context-set-contract.md` and `pages/iteration-audit-chain.md` describe `hardening.py:context_transaction`'s behaviour, not the docstring sentence about `app.run` that changed.
- `blueprints/generation.py` and `docs/dev/architecture.md` changed docstrings and one status word about the legacy direct `POST /api/generate` path; no page describes that path's status (grep for "legacy fallback", "direct POST").
- `pages/docs-information-architecture.md` cites `docs/dev/tooling.md` as the roster a doc must match; the sixth over-block bullet changes no roster.
- No page names `run-unit-orientation`, `unattended-runs`, `run_queue` or `wiki_freshness` (grep over `docs/wiki/pages/`); `consistency-tracks-enforcement.md`'s closure-bar paragraph is a dated measurement of the escalations, and item 242 does not contradict it.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)", before and after the correction.
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the three passages): 13 SUPPORTED / 0 DRIFTED / 1 UNSUPPORTED. The UNSUPPORTED: "Each read-only `gh` call is tried up to three times": the `gh pr checks --watch` call in `ci_wait.py:_run` does not go through `_gh_read`. Confirmed by grep (five `_gh_read(` sites; the watch is a raw `subprocess.run`), narrowed to the five captured reads, and re-audited by a second fresh auditor: 6 SUPPORTED / 0 / 0.
- **Review** (orchestrator): the stale temp-file sentence in `document-rendering.md`, found by reading the page against item 49's diff; and a looser first wording of the correction ("re-entered until the deadline"), tightened to "run again while a required check is unsettled, up to the deadline" before the re-audit.

**Coverage ledger:** one record, `--tip d0c0aa2a`: `pdf_render.py`, `scripts/ci_wait.py`, `scripts/work_items.py` and `docs/dev/work/SCHEMA.md` edited, the rest verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-23 — scoped close-out pass, `chore/run-a2-guards` (verified no-edit)

**Mode:** scoped, the branch's own diff `17017b75` to `5f2adb23`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 6 of 67 changed files): `docs/dev/AGENT_HANDOFF_TEMPLATE.md`, `docs/dev/maintainer-lane.md`, `docs/dev/record-errata.md`, `docs/dev/tooling.md`, `scripts/enforcement/adapters/claude_dispatcher.py`, `scripts/enforcement/adapters/git_hook.py`.

**Edited:** nothing. No scribe and no auditor were run, since no page changed.

**Verified no-edit** (by the orchestrator, each passage read against the diff):
- `pages/code-module-map.md`, the `scripts/ci_wait.py` row cites `maintainer-lane.md` step 4 and already names the non-`main` base (exit 4); the branch added that exit to step 4's own list, which the row does not quote.
- `pages/docs-information-architecture.md:49` says a wrong record is corrected in `record-errata.md`, not in the record (item 206): still true. It does not say whether the rule is enforced, so the new `block-record-rewrite` guard contradicts nothing there. Line 63 names `docs/dev/tooling.md` as a roster a doc must match; the roster gained a row.
- `pages/governance-extraction.md:147-159` and `pages/consistency-tracks-enforcement.md:137-146` list the guards that are Claude Code only. `block-record-rewrite` is routed through the git `pre-commit` hook and the gate as well, so it does not belong on that list, and neither page counts the guards.
- `pages/route-surface.md:67` names `claude_dispatcher.py` as what runs `route-security-lint`: still true.
- `pages/consistency-tracks-enforcement.md:111` cites the handoff template's recurrence section, which did not change.

**Not covered here, stated:** no page describes `scripts/enforcement/record_rules.py`, the new guard, or the browser-test tripwire (`tests/ux/llm_tripwire.py`). Neither path is one `is_wiki_relevant()` counts, so the gate does not ask for a page; whether the wiki should gain one is a full pass's call.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)".
- **Auditor:** not run (no page edited).
- **Review** (orchestrator): none.

**Coverage ledger:** one record, `--tip 5f2adb23`: six paths, all verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-23 — scoped close-out pass, `chore/run-a3-commit-gate` (two pages edited here, five earlier on the branch)

**Mode:** scoped, the branch's own diff `e91b85ad` to `34093bd0`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 7 of 49 changed files): `CLAUDE.md`, `CONTRIBUTING.md`, `docs/dev/tooling.md`, `docs/governance/enforcement.md`, `scripts/enforcement/adapters/git_hook.py`, `scripts/verify_doc_template.py`, `scripts/wiki_cites.py`.

**Edited** (by the orchestrators, no scribe):
- `pages/consistency-tracks-enforcement.md` and `pages/governance-extraction.md`: both listed `require_evidence_before_fix` (C-7) and `require_consumer_enumeration` (C-10) as Claude Code only. False since item 50's local half: `git_hook.py` runs both at `pre-commit`. The lists are corrected and each page gained a paragraph with the limits.
- Earlier on the branch (unit `cites178`, commit `64d538d1`): every bare line cite became a symbol cite, on `pages/diagnostics-console.md`, `pages/document-rendering.md`, `pages/education-degree-field-rendering.md`, `pages/governance-extraction.md` and `pages/route-surface.md`. Three wrong sentences found on the way were corrected. `SCHEMA.md` now allows no bare line cite.

**Verified no-edit:**
- `scripts/verify_doc_template.py`: `consistency-tracks-enforcement.md` cites `required_headings` and `match_headings`, and what it says of them still holds. No page describes the stamp check.
- `scripts/wiki_cites.py`: no page under `pages/` names it.
- `CLAUDE.md`, `CONTRIBUTING.md`, `docs/dev/tooling.md`: pages name them as homes of a rule or a roster; none quotes the guard counts or the table rows that changed (grep over `docs/wiki/pages/`).

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)".
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the two close-out passages): 18 SUPPORTED / 0 DRIFTED / 1 UNSUPPORTED. The one is an older sentence this branch did not change: "Of the C-11/C-12 mechanisms, the closure bar and the system-prompt lock bind every agent". The auditor read it against `enforcement.md` §"The gap, named" ("only the closure bar"), and itself notes that §C3 supports the lock's half. **Left as it stands:** the source's "only" is about the mechanisms added 2026-08-05, and the lock came later. The `cites178` audits: 35 SUPPORTED / 0 / 2 UNSUPPORTED, both corrected and re-audited (`docs/dev/diagnosis/run-a3-commit-gate/cites178.md`).
- **Review** (orchestrator): two scope words in this pass's first draft. "Every path the commit adds, changes or deletes" ignored what a merge brings in; "left the third path" read as if the Claude Code hook were gone. Both corrected before the audit.

**Coverage ledger:** two records, `--tip 34093bd0`: `enforcement.md` and `git_hook.py` edited, the other five verified-no-edit; then `scripts/enforcement/path_rules.py`, edited. That file became wiki-relevant in this pass, because a page now cites it (`scripts/wiki_relevance.py:RELEVANT_OVERRIDES`); the full gate's classification test caught the missing entry. **Checkpoint:** not advanced (scoped pass).

## 2026-12-24 — scoped close-out pass, `chore/run-a4-leftovers` (three pages edited)

**Mode:** scoped, the branch's own diff `14e687c4` to `b8009403`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 8 of 44 changed files): `CONTRIBUTING.md`, `docs/dev/run-unit-orientation.md`, `docs/dev/tooling.md`, `docs/governance/enforcement.md`, `scripts/enforcement/adapters/git_hook.py`, `scripts/enforcement/ci_backstop.py`, `scripts/enforcement/path_rules.py`, `scripts/gate.py`.

**Edited** (by the orchestrator, no scribe):
- `pages/consistency-tracks-enforcement.md` and `pages/governance-extraction.md`: both said CI repeats neither the C-7 nor the C-10 rule, and that work item 50 carries the gap. False since `ci_backstop.py` judges a pull request's changed files by both, and item 50 is closed.
- `pages/code-module-map.md`, the `scripts/gate.py` row: it said two preflights and listed no Linux type-check. It now names the untracked-files preflight and the `mypy --platform linux .` step.

**Verified no-edit** (a grep of `docs/wiki/pages/` for each file's name and subject, not a full read of every page):
- `scripts/enforcement/adapters/git_hook.py`: `governance-extraction.md` cites `_pre_commit`, which did not change. No page describes `_pre_merge_commit`.
- `scripts/enforcement/path_rules.py`: `consistency-tracks-enforcement.md` cites `judge_commit`, which did not change.
- `docs/dev/run-unit-orientation.md`: no page names it or the way a gate is launched.
- `CONTRIBUTING.md`, `docs/dev/tooling.md`: pages name them as homes of a rule or a roster; none quotes the lines that changed.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)".
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the three passages): 21 SUPPORTED / 0 DRIFTED / 0 UNSUPPORTED. It could not check the two build dates from the files.
- **Review** (orchestrator): none.

**Coverage ledger:** one record, `--tip b8009403`: `enforcement.md`, `ci_backstop.py` and `gate.py` edited, the other five verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-25 — scoped close-out pass, `chore/run-k1-install` (four pages edited)

**Mode:** scoped, the branch's own diff `1d5a538a` to `2b4ec2d6`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 19 of 56 changed files): `.dockerignore`, `.gitattributes`, `Dockerfile`, `SECURITY.md`, `app.py`, `blueprints/assistant.py`, `docs/dev/README.md`, `docs/dev/architecture.md`, `docs/dev/memory-architecture.md`, `docs/dev/releasing.md`, `docs/dev/starters.md`, `docs/user/install.md`, `pyproject.toml`, `recall/sources/git_grep_source.py`, `save_key.py`, `scripts/build_vector_index.py`, `scripts/doc_registry.py`, `starters/sartor-unix.sh`, `starters/sartor-windows.ps1`.

**Edited** (by the orchestrator, no scribe):
- `pages/code-module-map.md`: a row for `save_key.py`, a paragraph on the install starters, `app.py`'s line count, and where `_write_api_key` now comes from.
- `pages/machine-capability-preflight.md`: how the container image builds the search index without git; the key file's mode is cited where the function now lives.
- `pages/non-dependency-downloads.md`: the first list is for a source install; what the image already holds.
- `pages/troubleshooting.md`: where the data is in a container. The page said "if you ran `pip install sartor`"; that name on PyPI belongs to another project, so it now says "a built package".

**Verified no-edit** (a grep of `docs/wiki/pages/` for each file's name and subject, not a full read of every page):
- `SECURITY.md`: `diagnostics-console.md` cites its §User data residency, which did not change.
- `docs/dev/architecture.md`, `docs/dev/README.md`, `pyproject.toml`, `blueprints/assistant.py`, `scripts/doc_registry.py`: pages cite other parts of them than the lines that changed.
- `.dockerignore`, `.gitattributes`, `docs/dev/memory-architecture.md`, `docs/dev/releasing.md`, `recall/sources/git_grep_source.py`: no page names them.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD`): 0 violations, 1 removed cite listed. `app.py:_write_api_key` left `machine-capability-preflight.md` on purpose: the function moved to `save_key.py:write_api_key`, which is cited in its place.
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the edited passages): 17 SUPPORTED / 1 DRIFTED / 0 UNSUPPORTED. The one is a wrong catch: it read `app.py` as 449 lines. `git show HEAD:app.py | wc -l` and a count in Python both give 501, so the sentence stands. The auditor has no shell.
- **Review** (orchestrator): two sentences of this pass's first draft. "Readable only by its owner" ignored Windows, where the mode does little; "not in a folder you can open" ignored a mounted folder. Both corrected before the audit.

**Coverage ledger:** one record, `--tip 2b4ec2d6`: the eight files behind the edits as edited, the other eleven verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-25 — scoped close-out pass, `chore/run-k1-followups` (three pages edited)

**Mode:** scoped, the branch's own diff `0f0bdf99` to `85d92aa8`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 8 of 32 changed files): `.gitattributes`, `Dockerfile`, `README.md`, `docs/dev/starters.md`, `docs/user/install.md`, `image-constraints.lock`, `starters/sartor-unix.sh`, `starters/sartor-windows.ps1`.

**Edited** (by the orchestrator, no scribe):
- `pages/code-module-map.md`: the starters refuse a system below their floors.
- `pages/machine-capability-preflight.md`: the starters' floors are their own, and the macOS one is higher than the probe's.
- `pages/non-dependency-downloads.md`: the image's Python packages are exact versions; a source install's are not.

**Verified no-edit** (a grep of `docs/wiki/pages/` for each file's name and subject, not a full read of every page):
- `README.md`, `docs/user/install.md`: no page repeats the old Install text, the PyPI path or the old floors as the starters' own.
- `.gitattributes`: no page names it.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)".
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the three passages): 14 SUPPORTED / 0 DRIFTED / 0 UNSUPPORTED.
- **Review** (orchestrator): one phrase of the first draft. It called both starter floors "higher" than the probe's, and the probe has no Windows floor. Corrected before the audit.

**Coverage ledger:** one record, `--tip 85d92aa8`: the five files behind the edits as edited, the other three verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-27 — scoped close-out pass, `chore/run-b-evalprep` (four pages edited)

**Mode:** scoped, the branch's own diff `3afc3436` to `158b3f2f`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 13 of 72 changed files before the close-out's own commits): `analyzer.py`, `docs/dev/architecture.md`, `docs/dev/eval-redesign-design.md`, `evals/README.md`, `evals/TUNING_LOG.md`, `evals/eval_catalog.py`, `evals/field_vocabulary.py`, `evals/golden_author.py`, `evals/golden_set.py`, `evals/prompt_hashes.json`, `evals/rubrics/grounding.md`, `evals/runner.py`, `hardening.py`.

**Edited** (by the orchestrator, no scribe):
- `pages/eval-harness.md`: a section on choosing a run by call kind and exit code 5; the banned-phrase search reads the résumé only; the facts keys `theme_skills`, and a skill's `level` and `requires`; how themes and figures are drawn; the requirement check on a posting; a paragraph on freezing and the history check; a section on the field-vocabulary score; the `PROMPT_VERSION` value.
- `pages/prompt-version-discipline.md`: the current value, `2026-12-27.1`, and the one before it. The page had stopped at `2026-12-10.2`.
- `pages/code-module-map.md`: a row for `evals/field_vocabulary.py`; the freeze in the `golden_set.py` row; `select` in the `eval_catalog.py` row.
- `pages/diagnostics-console.md`: a known fault in the bootstrap pin (item 5): Save and then Score stops the fixture loading. `blueprints/diagnostics.py` did not change on this branch; the paragraph records what unit `repro5` saw and the test that pins it.

**Verified no-edit** (a grep of `docs/wiki/pages/` for each file's name and subject, not a full read of every page):
- `docs/dev/eval-redesign-design.md`: no page names it.
- `evals/TUNING_LOG.md`: pages name it as the home of tuning results; none quotes the sections added.
- `evals/prompt_hashes.json`: pages describe the lock, not the hashes in it.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)", before the audit and again after the corrections.
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the added and changed lines of the four pages): 41 SUPPORTED / 0 DRIFTED / 2 UNSUPPORTED, both in `eval-harness.md` and both right. "Each outcome bullet's percentage is used once in a cell" left out the exception in `_figures`'s own docstring ("A ladder with more outcome bullets than figures repeats some"). "Each work theme" narrowed `theme_skills`, which `validate_facts` holds to every work and leadership theme. Both sentences were corrected to the quoted source lines. The corrections were checked by the orchestrator against those lines and were not sent to a second auditor.
- **Review** (orchestrator): one phrase before the audit. "Its own comment says it was not measured" did not say whose comment; it is the `PROMPT_VERSION` comment.

**Coverage ledger:** one record, `--tip 158b3f2f`: the ten files behind the edits as edited, the other three verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-27 — scoped close-out pass, `chore/run-item5-fix` (one page edited)

**Mode:** scoped, the branch's own diff `1c912829` to `3ad0e2e8`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 5 files): `blueprints/diagnostics.py`, `dashboard/templates/dashboard.html`, `docs/dev/diagnostics.md`, `docs/dev/unattended-runs.md`, `evals/README.md`.

**Edited** (by the orchestrator, no scribe):
- `pages/diagnostics-console.md`: "A known fault in this pin" is gone, because item 5 is fixed. In its place: who owns the scores and the pin, and what Save and Score refuse. The 409 now covers Load, Save, Score and Collate, and a stale fixture stays in the list.

**Verified no-edit** (a grep of `docs/wiki/pages/` for each file's name and subject, not a full read of every page):
- `docs/dev/diagnostics.md`: one page links to it as the per-tab reference; it quotes nothing from it.
- `docs/dev/unattended-runs.md`: no page names it, or `run_loop.py`.
- `evals/README.md`: pages cite other parts of it than the lines that changed. `eval-harness.md`'s section on the annotation pin still holds.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)".
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the edited section): 16 SUPPORTED / 0 DRIFTED / 0 UNSUPPORTED.
- **Review** (orchestrator): nothing to correct.

**Coverage ledger:** one record, `--tip 3ad0e2e8`: two files behind the edit as edited, the other three verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-28 — scoped close-out pass, `chore/run-d1-correctness` (eleven pages edited)

**Mode:** scoped, the branch's own diff `e8a9d3d5` to `a9c44cd3`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 27 of 100 changed files): `.gitignore`, `app.py`, `blueprints/analysis.py`, `blueprints/applications.py`, `blueprints/corpus/experiences.py`, `blueprints/users.py`, `dashboard/templates/dashboard.html`, `db/build_context.py`, `docs/dev/README.md`, `docs/dev/RELEASE_ARC.md`, `docs/dev/diagnostics.md`, `docs/dev/record-errata.md`, `docs/user/coaching.md`, `docs/user/walkthrough.md`, `evals/README.md`, `evals/runner.py`, `evals/seed_import.py`, `hardening.py`, `onboarding/corpus_import.py`, `personas/bundled/modern.html`, `personas/bundled/spacious.html`, `personas/bundled/tech.html`, `scripts/doc_registry.py`, `static/app.js`, `static/style.css`, `templates/index.html`, `web_infra/provisioning.py`.

**Edited** (by the orchestrator, no scribe):
- `pages/frontend-wizard.md`: the step 5 lock text for an analysis with no active role; the busy banner's new words.
- `pages/route-surface.md`: `composition_lock_reason` on the composition answers; what counts as a leftover.
- `pages/education-degree-field-rendering.md`: all four templates print a score, and nothing fills it.
- `pages/managing-users.md`: leftovers, the reserved-name mark, the messages of a partial delete.
- `pages/diagnostics-console.md`: Discard draft.
- `pages/importing-your-experience.md`: a school named in Settings is not offered.
- `pages/career-corpus.md`, `pages/corpus-data-model.md`: the role Summary box saves an intro; only accepted skills reach the context.
- `pages/corpus-to-output-reach.md`: the drafting call is given reviewed intros only.
- `pages/eval-harness.md`: `--suite real` with nothing to run; seeds without a name.
- `pages/code-module-map.md`: the one-time profile repair.

**Verified no-edit** (a grep of `docs/wiki/pages/` for each file's name and subject, not a full read of every page):
- `.gitignore`, `docs/dev/README.md`, `docs/dev/RELEASE_ARC.md`, `scripts/doc_registry.py`: pages name them for other parts than the lines that changed.
- `docs/dev/diagnostics.md`, `evals/README.md`: pages link to them; none quotes the lines that changed.
- `docs/dev/record-errata.md`: one page says a wrong record is corrected there, which still holds.
- `docs/user/coaching.md`, `docs/user/walkthrough.md`: no page names either; their new facts are in the pages above.
- `static/style.css`: a comment changed. `templates/index.html`: the reserved-name note is covered in `managing-users.md`.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)", before the audit and again after the corrections.
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the added and changed lines of the eleven pages): 17 SUPPORTED / 0 DRIFTED / 2 UNSUPPORTED, both right and both about `_save_role_summary`. `career-corpus.md` said every change of the box adds an intro; words the list already holds reuse that one. `corpus-data-model.md` said every save that changes the text leaves an active intro; clearing the box does not. The corrections were checked by the orchestrator against the function and were not sent to a second auditor.
- **Review** (orchestrator): one phrase before the audit. "Each save" leaves an intro was narrowed to a save that changes the text.

**Coverage ledger:** one record, `--tip a9c44cd3`: 16 files behind the edits as edited, the other 11 verified-no-edit. **Checkpoint:** not advanced (scoped pass).

## 2026-12-29 — scoped close-out pass, `chore/run-f1-followups` (eight pages edited)

**Mode:** scoped, the branch's own diff `4170fd63` to `27a13061`. **Wiki-relevant paths** (`is_wiki_relevant()` over the diff, 14 files): `blueprints/applications.py`, `blueprints/users.py`, `dashboard/routes.py`, `dashboard/templates/dashboard.html`, `docs/dev/diagnostics.md`, `docs/dev/tooling.md`, `docs/user/iterating.md`, `evals/seed_import.py`, `scripts/ci_wait.py`, `scripts/enforcement/ci_backstop.py`, `scripts/enforcement/guards/route_security_lint.py`, `scripts/enforcement/path_rules.py`, `static/app.js`, `static/style.css`.

**Edited** (by the orchestrator, no scribe):
- `pages/code-module-map.md`: `ci_wait.py` reads one log per required job and waits for an unfinished advisory job.
- `pages/diagnostics-console.md`: the score names its fixture and run; the Tuning text and its constant; the tab in the address.
- `pages/editing-and-refining.md`: Refine asks about unsaved edits; Escape in the drawer; an undecided suggestion is dropped on moving on.
- `pages/frontend-wizard.md`: the same for developers, and a generate that outlives its run, with the two paths still open.
- `pages/recruiter-pipeline-tab.md`: the "N to review" mark.
- `pages/route-surface.md`: which intros the recommend route stages.
- `pages/career-corpus.md`: Accept on a pending intro.
- `pages/eval-harness.md`: a seed skill's review state.

**Verified no-edit** (a grep of `docs/wiki/pages/` for each file's name and subject, not a full read of every page):
- `scripts/enforcement/ci_backstop.py`, `scripts/enforcement/path_rules.py`: two pages cite `check_pull_request` and `judge_commit`, which did not change; none describes the secrets scan or a failed read.
- `scripts/enforcement/guards/route_security_lint.py`, `docs/dev/tooling.md`: no page describes the lines that changed.
- `docs/dev/diagnostics.md`: pages link to it; none quotes the lines that changed. `docs/user/iterating.md`: its new fact is in the pages above.
- `static/style.css`: styles for the new mark only.

**Catches, kept apart:**
- **Cite check** (`wiki_cites --base HEAD --strict-removed`): "OK (0 violation(s), 0 removed cite(s) listed)", before the audit and again after the correction.
- **Auditor** (Sonnet `wiki-grounding-auditor`, fresh context, the added and changed lines of the eight pages): 24 SUPPORTED / 0 DRIFTED / 1 UNSUPPORTED, and right. `diagnostics-console.md` said that picking another constant loads its text; with an empty box it loads nothing. The same sentence stood in `docs/dev/diagnostics.md` and, in short, in the CHANGELOG; all three were corrected. The orchestrator checked the correction against the handler; it was not sent to a second auditor.
- **Review** (orchestrator): one phrase before the audit. A draft said that the server has saved a dropped document; a failed generate has none, so it now says a finished one.
- **Gate** (`tests/test_wiki_relevance_classification.py`): a sentence in `eval-harness.md` cited `scripts/export_corpus_seed.py`, which `RELEVANT_OVERRIDES` does not list. The sentence was taken out after the audit; the importer's half stays and cites the importer.

**Coverage ledger:** one record, `--tip 27a13061`: seven files behind the edits as edited, the other seven verified-no-edit. **Checkpoint:** not advanced (scoped pass).
