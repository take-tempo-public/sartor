# Constitution — sartor.

> **Purpose:** the single canonical home for Sartor's *binding* governance —
> the constitutional clauses (C-0…C-12), the defaults (D-1…D-7), the parallel-session
> working model (W-1/W-2), and the amendment ceremony. Each rule is stated **once**,
> here; the descriptive docs that used to carry it now keep their prose and point back.
> **Audience:** `dev` — every contributor and every AI agent (Claude Code, Cursor, Codex,
> Aider, …) making a non-trivial change; the future compliance agent that audits
> drift against this home.
> **Authoritative for:** the rule-bearing constitution. On any conflict between this
> charter and a restatement in a descriptive doc (`vision.md`, `AGENTS.md`,
> `SECURITY.md`, `CONTRIBUTING.md`, `docs/dev/PRODUCT_SHAPE.md`, `docs/dev/RELEASE_ARC.md`),
> **the charter governs.** Enforcement detail (what is a gate vs witness vs tribal)
> lives in [`enforcement.md`](enforcement.md); success criteria + the eval ride-along
> + the review rubric live in [`metrics.md`](metrics.md).

---

## What this is

This is the constitution Sartor is built and audited against. It graduated
(Sprint 7.2, v1.0.7) from the SIGNED Product Charter that governed the 2026-06
product-excellence review
([`../dev/reviews/2026-06-product-excellence/00-interview/product-charter.md`](../dev/reviews/2026-06-product-excellence/00-interview/product-charter.md))
and the four-file governance-draft the review pre-authored. The decision of record is
**extract, don't register-in-place**
([`../wiki/pages/governance-extraction.md`](../wiki/pages/governance-extraction.md);
affirmed register-grade by **F-gov-05**): each rule lives in **exactly one** canonical
home and everything else **references** it. So this document does not duplicate the
prose of `vision.md`, `SECURITY.md`, or the others — it states the binding rule once and
**cites the source** for the mechanics. Every clause is tagged `[src: …]` so the
extraction is a verifiable citation map.

**Writing contract (C-0).** Categorical wording ("never / only / always") appears
only where a deterministic test can enforce it by construction; anywhere a claim rests
on LLM behavior, this document describes **mechanisms and effort**, not absolutes — and
carries no marketing language.

**Evidence base.** Findings are cited by `F-id` rather than re-derived
([`../dev/reviews/2026-06-product-excellence/02-assessment/findings-register.md`](../dev/reviews/2026-06-product-excellence/02-assessment/findings-register.md)
+ the verification log alongside it). The `F-id` evidence base is pinned at the review
SHA `c6e0437`; **the `[src: …]` tags below are reconciled to current `main`** — where a
correction the draft "owed" has since landed (the v1.0.6 PX batch), the tag cites it as
**already corrected**, not as still-owed. Only two gates stay forward-sequenced to
v1.0.8 (C-1 bind, C-6 boundary); both are marked inline.

**Load-bearing safety condition (F-gov-05).** `AGENTS.md` / `CLAUDE.md` are
harness-auto-loaded — the agent's operating instructions at session start. Extraction
preserves agent rule-access via `@import` (`CLAUDE.md` already does `@AGENTS.md`) or an
explicit canonical pointer, or future agents lose their guardrails. `AGENTS.md` stays
the entry point and keeps its rules **inline** (non-Claude agents read it raw); it
links this charter, it does not surrender the rules.

---

## Constitutional clauses

*Each clause is owner-voiced or machine-enforceable. Tier intent: a clause stating a
categorical is one a deterministic gate can enforce by construction (or is named below
as a gate still owed); a clause resting on LLM behavior is written as
mechanism-and-effort. The flat "won't-cross" list in `vision.md` is replaced by this
enforceability tiering — **F-vision-01**.*

### C-0 — Claims discipline

Categorical claims are made only where a deterministic
test enforces them by construction (network egress, module boundary, shipped-template
properties). Where a claim depends on LLM behavior, describe mechanisms and effort,
never absolutes. *[src: charter C-0 (signed). The LLM-behavior absolutes flagged by
**F-vision-02** / **F-docs-03** — "the LLM cannot invent facts", the "No invention,
ever" heading, the "without inventing anything" / "may not fabricate" copy — were
reworded to mechanism-and-effort in v1.0.6 (**PX-09**): `vision.md` goal 1 + "Grounding
mechanism, not a guarantee", and the wiki overview / `llms.txt` copy. Cited as
corrected; not re-fixed.]*

### C-1 — Local and yours

Sartor is a local tool under the control of a single
unauthenticated user; all user artifacts stay on the user's disk, never uploaded; there
is no hosted service. The loopback bind is the construction that makes this categorical
true. *[src: charter C-1; `../../vision.md` "Local-first, single-tenant"; `../../SECURITY.md`
"Scope". The "single-tenant **by design / as a value**" framing is demoted to a
threat-model statement (**F-vision-04**: `list_users()` / multi-profile UI contradict
the value claim; the single-unauthenticated-user threat model is preserved) — the
demotion lands in `vision.md` on this branch (PX-27). **Gate shipped — v1.0.8 Sprint
8.3a (PX-19):** the 127.0.0.1 bind is now pinned + asserted by a test (was implicit,
neither pinned nor asserted — **F-sec-02**, `app.py app.run()` had no `host=`;
`SERVER_NAME` a silent-flip vector) — see [`../dev/RELEASE_CHECKLIST.md`](../dev/RELEASE_CHECKLIST.md)
Sprint 8.3a. Owner-approved factual reconcile, 2026-07-09, witness CW-102.]*

### C-2 — Egress

Outbound traffic is confined to an enumerable destination set;
because it is enumerable, this clause is machine-verifiable. The sanctioned classes are
exactly two: **(a)** the configured LLM provider, and **(b)** the optional
profile/website scrape when the user supplies LinkedIn/portfolio URLs. JDs are pasted
text — no JD-URL fetch exists. No telemetry, analytics, or error reporting leaves the
machine. A connection Sartor makes to its own loopback address (`127.0.0.1`) — the
single-instance probe — is not outbound traffic and is not a third class; the one module that
makes it, `instance.py`, may name no other host, and a test pins that.
*[src: charter C-2; `../../vision.md` "Local-first"; `../../SECURITY.md` threat
model. The egress falsifiability gate C-0 requires is **SHIPPED** (**PX-08**;
[`../../tests/test_egress_allowlist.py`](../../tests/test_egress_allowlist.py) —
**F-qe-rel-02** P0 / **F-sec-01**). The pin-era divergences are resolved: Chart.js
vendored + SRI-pinned, no runtime CDN (**PX-01**; **F-vision-05** / **F-sec-03** /
**F-docs-02**); the dead profile scrape re-wired (**PX-02**; **F-docs-04**); SECURITY's
phantom third JD-URL egress class corrected to the two-class enumeration (**PX-03**;
**F-sec-04** / **F-docs-01**). The eval-grounding model download (~3.2GB from
huggingface.co) is a sanctioned power-user opt-in under D-6, not a third egress class —
**F-sec-10**.]*

*[src: adopted 2026-10-15, owner-directed (chat, 2026-10-15), from
`feat/single-instance-and-quit` (items 146/147). On Windows a second launch binds a port a
running copy already serves without any error
([`../dev/blast-radius/single-instance-and-quit.md`](../dev/blast-radius/single-instance-and-quit.md)
"Observed before building"), so the launch must ask the port who owns it before it binds. That
is a socket the app opens, and the egress gate fails on any new socket-opening module.
Clarification only: the two off-box classes are unchanged. Backed by
`tests/test_egress_allowlist.py` (`instance.py` is on `SANCTIONED_EGRESS_FILES`, and a pin test
fails if any host other than `127.0.0.1` appears in it). Recorded in `../../CHANGELOG.md`;
owner sign-off at this branch's PR.]*

### C-3 — Grounding mechanisms; grounded synthesis is the feature

Sartor works to
keep the LLM grounded in real experience through stated mechanisms — grounding rules in
the prompts (with worked OK/NOT-OK examples), clarifying questions that extend ground
truth, human review at each step, corpus approval of LLM-generated bullets, and a
candidate memory. Grounded synthesis — abstracting useful bullets from corpus +
clarifications toward a JD — is the feature; the violation is asserting beyond that
ground, not synthesizing within it. Grounding tightening that suppresses useful grounded
synthesis is a regression (lead AL-1). *[src: charter C-3; `../../vision.md` goal 1 +
"Grounding mechanism, not a guarantee" (already C-0-corrected, PX-09 — cited, do not
edit); `../../AGENTS.md` "LLM prompts"; `../system-model.md` "What it is". The
deterministic source-union metric folds **three** sources — primary + supplementals +
clarification answers — not typed edits; `GROUNDING_METRIC.md` states the three-source
union as of **PX-14** (**F-eval-04**, WEAKENED AFFIRM — cited as corrected). AL-1
over-suppression is uninstrumented in eval data today (**F-eval-01**) — tracked in
[`metrics.md`](metrics.md) §2.]*

### C-4 — The candidate stays in control

Human review gates sit along the pipeline;
the user can edit anything before using it, and the tool produces documents rather than
submitting them. *[src: charter C-4; `../../vision.md` goal 3 + P8 Human Gates;
`../system-model.md` "Production". Affirmed surfaces to protect: keyboard
bullet-reorder alternative (**F-expa11y-07**), live-region announcements
(**F-expa11y-08**), manual-promote annotation contract (**F-eval-06**).]*

### C-5 — Everything Sartor ships is ATS-safe

All bundled templates are
single-column, plain-bullet, standard-font; non-ATS templates are retired. Users who
want non-ATS output edit the document they produced. This categorical is enforceable on
shipped-template properties (a deterministic domain under C-0). *[src: charter C-5;
`../../vision.md` goal 2 + "ATS-safety is the product". The escape hatch ("users who
want non-ATS output edit the document they produced") is named in `vision.md` goal 2 as
of this branch's PX-27 edit (**F-vision-07**). The shipped-template property gate is
forward-sequenced to v1.1.0 — see [`enforcement.md`](enforcement.md) §A.]*

### C-6 — The deterministic–LLM boundary

Deterministic modules make no LLM calls; one
module (`analyzer.py`) owns all LLM calls. *[src: charter C-6; `../../vision.md`
"Deterministic where possible"; `../../AGENTS.md` "Architecture at a glance" + "What NOT
to do"; `../system-model.md` "Production" + "the one law". The boundary **holds by
behavior** (7 modules clean, AST-verified — **F-arch-04**) but by **convention only**:
no import-lint/boundary test fails on a regression. **Gate shipped — v1.0.8 Sprint
8.3a (PX-20, WS-1):** an AST-walk boundary test,
[`../../tests/test_construction_boundary.py`](../../tests/test_construction_boundary.py)
(**F-arch-01** / **F-qe-rel-04**) — see [`../dev/RELEASE_CHECKLIST.md`](../dev/RELEASE_CHECKLIST.md)
Sprint 8.3a. Owner-approved factual reconcile, 2026-07-09, witness CW-102.]*

### C-7 — Evidence before mechanism

A causal claim is a claim, and therefore falls under
C-0. Reading code and finding a plausible mechanism is a **hypothesis**, not an observation.
Four binding rules follow. (1) For a defect you cannot reproduce on demand, **the first commit
on the branch is the instrument or the reproduction — never the fix.** (2) A commit that
changes production code to fix a defect must cite the **observation** that identified the
mechanism: a log line, a response body, a CI run id, or a test that fails without the change.
(3) **Green CI is not evidence if the test needed a retry** — `pytest-rerunfailures` reports a
fail-fail-pass as a bare `PASSED` with no traceback anywhere in the log. (4) **Scope the
instrument wider than the hypothesis**: an instrument narrowed to the theory it is testing
will confirm that theory by hiding its rivals. **No escape hatch** — and none is needed, since
docs, tests and prose stay writable, so the way through is always to write down what you saw.
*[src: adopted 2026-07-14, owner-directed, from friction. Enforced by the
`require-evidence-before-fix` PreToolUse guard
([`../../scripts/enforcement/guards/require_evidence_before_fix.py`](../../scripts/enforcement/guards/require_evidence_before_fix.py))
over `docs/dev/diagnosis/<branch-slug>.md`; gated by
[`../../tests/test_evidence_gate.py`](../../tests/test_evidence_gate.py). Worked example and
the reason this clause exists:
[`../dev/diagnosis/compose-summary-draft-settle-hole.md`](../dev/diagnosis/compose-summary-draft-settle-hole.md);
failure pattern **5f** in [`../dev/AGENT_FAILURE_PATTERNS.md`](../dev/AGENT_FAILURE_PATTERNS.md).
This clause exists because the *advisory* form of it (§5a/5b/5e) was read and overruled — the
failure mode is an agent judging that the rule does not apply this time, which is precisely
what a rule may not leave to judgment.]*

### C-8 — Durable before deep

The context window is **not a durable store**. A fact that cost
work to learn — a measurement, a falsified hypothesis, an observed artifact — is written to its
durable home **in the turn it is learned**, never deferred to close-out; the pre-close sweep
*reconciles*, it must not *discover*. Compaction is an unannounced **data-loss event**: after
one, or when resuming from a summary, the next action is to **reconcile against the repo and
git**, never to continue from the summary as though it were the evidence. Do not fan out to
subagents on an un-captured context — their findings return *into* a window that can compact
away. And **a degraded context is a handoff trigger, not a push-harder trigger**: an
investigation that has not converged by the time the window is thin should be captured and
handed off, because a model on a thinning record keeps answering with undiminished confidence.
**And the load-bearing corollary: a model's assessment of its own context is not evidence.**
"I still have enough context to finish this" is the one judgment it is structurally unable to
make — degradation is invisible from the inside, and the confidence survives the competence.
So the trigger for a handoff must be **external and mechanical** (elapsed session, a compaction
having occurred, repeated failure to close), never the model's own sense that it is still fine.
When the operator says stop, that is a **fact about the context**, not an opinion to weigh.
*[src: adopted 2026-07-14, owner-directed, from friction — the harness compacted the working
context *while the agent was on its way to write the capture*. Enforced by the `restore-evidence`
SessionStart hook (which replays the branch's `## Observed` + `## Falsified` into every fresh
context, including the one rebuilt after a compaction) and the `capture-before-compact`
PreCompact hook; both in
[`../../scripts/enforcement/adapters/claude_context_hook.py`](../../scripts/enforcement/adapters/claude_context_hook.py),
gated by [`../../tests/test_evidence_gate.py`](../../tests/test_evidence_gate.py). C-8 is the
structural complement to C-7: C-7 makes the evidence exist, C-8 makes it survive.]*

### C-9 — Corrupted or fingerprint-mismatched input is a blocked gate

A handoff (or other
durable artifact transferred between sessions) that fails structural, verbatim, or fingerprint
validation is not trusted on faith and not silently reconstructed — it is surfaced as the
consuming session's **first output**, and the session **stops** until a human resolves it. This
is the C-7/C-8 discipline applied to the transfer hop itself: C-7 makes the evidence exist, C-8
makes it survive the context window, C-9 makes the carrier of that evidence — the handoff file
itself — verifiable rather than trusted. *[src: adopted 2026-07-17, owner-directed, from
confirmed data loss: at least four silent handoff-corruption events across sartor and spolia,
three of four receiving agents silently reconstructing the damaged input instead of surfacing
it — full evidence in
[`../dev/handoff-integrity-design.md`](../dev/handoff-integrity-design.md). **Mechanism today is
documented convention, not yet a blocking hook**: `docs/dev/AGENT_HANDOFF_TEMPLATE.md`'s binding
rule 5 and `docs/dev/maintainer-lane.md`'s close-out step 5 instruct every consuming session to run
`scripts/verify_doc_template.py --event consumed` and stop on a `blocked` result;
`docs/dev/prov/SPEC.md` defines the stamp and ledger schema this rests on. Deliberately
advisory at launch (design decision iv,
[`../dev/handoff-integrity-design.md`](../dev/handoff-integrity-design.md) §5) — escalate to a
`SessionStart`-style hook only if the advisory step is observed being skipped, matching
`restore-evidence`'s own precedent. No test currently gates this convention the way
[`../../tests/test_evidence_gate.py`](../../tests/test_evidence_gate.py) gates C-7/C-8 — named
here as an honest gap under this clause's own claims discipline (C-0), not silently upgraded to
"enforced."]*

*[src: editorial change, 2026-12-11, owner-directed (question dialog, 2026-12-11: "Fix all three
plus charter"), from item 135 (`docs/charter-c9-step-cite`): the sentence above cited
"`AGENTS.md`'s close-out step 4" for the consume rule. The close-out checklist moved to
`docs/dev/maintainer-lane.md` on 2026-09-28 (Epic D, D3), and there the rule is step 5; step 4 is
the PR channel. Only the citation changed. The clause's wording and meaning did not. Recorded in
`CHANGELOG.md`; owner sign-off is at this branch's PR.]*

### C-10 — Enumerate consumers before changing a contract

Before implementing any change
to a **schema, a shared contract, or a widely-consumed helper**, its consumers are enumerated
**grep-complete** — the whole tree, and every name the thing goes by (symbol, string form,
re-export, raw-SQL column, template selector) — and **each site is decided and documented
before the first edit**. Three binding rules follow. (1) **The enumeration precedes the
edit.** Written afterwards it is a description of what you did; written first it is what
tells you the change is bigger than you thought — the ordering *is* the mechanism. (2) **A
site excluded deliberately is recorded with its reason**; the same site excluded silently is
a defect someone else finds later. (3) **A hand-maintained consumer list is assumed stale
until re-derived** — it rots in both directions, naming sites already fixed and omitting
sites that are not. **No escape hatch** — and none is needed, since the dossier's own
directory and `tests/**` stay writable, so the way through is always to write down who
consumes it. *[src: adopted 2026-08-04, owner-directed, from friction — the repo had
already converged on this discipline by hand three times, caught by a person each time,
never by a mechanism: `../dev/diagnosis/compose-unawaited-reloads.md` (commit `be48fec`
fixed the un-awaited `loadComposition()` contract at 5 call sites; a later session's grep
found 9 more untouched (Fact 3), 3 further sites deliberately excluded (Fact 5), and
`RELEASE_CHECKLIST.md`'s own enumeration was stale in both directions (Fact 4));
`../dev/diagnosis/extract-experiences-telemetry-pollution.md` (item 33 — call sites that
never redirected telemetry); and `../dev/RELEASE_ARC.md`'s sprint-A1 brief, whose
blast-radius audit existed only because an adversarial review amended it in. Enforced by the
`require-consumer-enumeration` PreToolUse guard
([`../../scripts/enforcement/guards/require_consumer_enumeration.py`](../../scripts/enforcement/guards/require_consumer_enumeration.py))
over `docs/dev/blast-radius/<branch-slug>.md`, with the gated-surface registry in
[`../../scripts/enforcement/blast_radius.py`](../../scripts/enforcement/blast_radius.py);
gated by [`../../tests/test_consumer_enumeration_gate.py`](../../tests/test_consumer_enumeration_gate.py)
and [`../../tests/test_blast_radius_classification.py`](../../tests/test_blast_radius_classification.py).
**Stated limits under this clause's own C-0 discipline:** the guard is path-level, so it
cannot distinguish a signature change from a comment fix in the same file; the computed
offenders audit covers first-party **Python** import fan-in only, leaving JS, Jinja
templates and CSS curation-only — which means the very `loadComposition()` incident that
motivates this clause sits in that blind spot. Neither gap is silently upgraded to
"enforced." This clause completes the C-7/C-8/C-9 family on the remaining axis: C-7 makes
the evidence exist, C-8 makes it survive the context window, C-9 makes its carrier
verifiable, C-10 makes the **scope** of a change knowable before it is made.]*

### C-11 — Enforcement before discipline; the default response is a gate

**A constraint
with no mechanism that fails closed is not a constraint** — it is a prediction about the
model's future good behavior, and this project has now measured that prediction and found it
false. The **first** time a failure mode is recognized as a **recurrence** — a second
instance, or a first instance recognized as a member of a known class — the response is a
mechanism that **fails closed**, authored on that branch. A note, a memory, a ledger row, a
work-item update, or a new prose rule is **not** a compliant response on its own; those are
the record of the problem, never the fix for it. Where no mechanism is possible, the gap is
**declared explicitly, with its reason, and surfaced to the owner** — never left implied by
silence, and never counted as protection. New governance defaults to a gate; text-based
discipline is the **exception**, and where it is used it is labeled **unenforced** in the
same breath. *[src: adopted 2026-08-05, owner-directed, from measured failure rather than
from friction — the owner's words: "instead of making notes when you notice that you've
repeatedly done something, on the first instance, we will author a guardrail restraint or
forced implementation… we go to hooks before text based discipline," and "we will be
changing our governance model to assume the worst action from the model first and only relax
as experiment." The measurement that forced it: **~20 merged branches on UX-suite flakes in
40 days** (2026-06-27 → 2026-08-04), `fix/ux-scroll-wizard-rail-flake` merged three times and
`fix/ux-restore-scroll-y-resource-contention` twice; **item 30 recurring in CI five days
after being closed**, visible only because `scripts/ci_wait.py` read the job log while
`gh pr checks` reported the run clean; **three of epic 19's five closures resting on weaker
evidence than they claimed** (27 already-fixed-before-filing, 28 *not reproduced*, 30 on a
fix its own text called "not confirmed as the historical cause"), with the one that came back
being one of the three; and **seven bespoke synchronization primitives across 79 occurrences
in 14 files**, accreted one per flake with no single owner. C-7, C-8 and C-10 already said
most of the right things and did not hold, because each left the decisive moment to the
model's judgment. This clause removes that discretion by construction: it makes "write it
down and move on" a **non-compliant** answer. Enforced in this repo by the closure bar in
`../../scripts/work_items.py` (which runs inside `../../scripts/gate.py` and CI) and by the
required recurrence section in `../dev/AGENT_HANDOFF_TEMPLATE.md` (which
`../../scripts/verify_doc_template.py` refuses a handoff without). **Stated limit under C-0:**
those mechanisms force the question to be asked and an artifact to be named; neither can
verify that the artifact is real. That is a bound on the enforcement, not a licence to
narrate past it.]*

### C-12 — Declare the gap; never fill it

Information the session no longer holds is
surfaced as **missing** before any action depends on it. Reconstructing a lost fact from
plausibility and then proceeding as though it were sourced is a **C-0 violation**, and it is
the mechanism underneath most C-7 failures: a filled gap becomes a premise, the premise gets
cited as fact, and the fabrication is downstream of a step nobody recorded. **Compaction,
summarization, context loss, and a subagent's unverified report are data-loss events to be
announced**, not conditions to be worked around quietly. "I no longer have this," "I did not
verify this," and "this is a guess" are **required outputs**, not admissions of failure —
and they are always cheaper than the alternative. *[src: adopted 2026-08-05, owner-directed,
from a pattern the owner named directly: "you lose information and then act as if you didn't…
this is misleading and leads you to imagine what should be done after inventing information
without ever surfacing that you had gaps or were making assumptions." Corroborated in this
repo's own record — item 13's filed mechanism was false, item 15's was false, and item 31's
`-n 2` attribution was an unsourced narrowing contradicted by the only surviving artifact;
each was plausible, each became a premise, each cost a branch. Enforced by the
observed-citation check in `../../scripts/enforcement/evidence.py` (a `## Observed` bullet
with no run id, `path:line`, quoted command or fenced artifact blocks the production edit)
and by the compaction-disclosure controls in
`../../scripts/enforcement/adapters/claude_context_hook.py` (a durable `compacted` receipt on
PreCompact, and an unconditional information-loss declaration injected on
SessionStart `compact` — previously silent on any branch without a `fix/*` dossier, which is
to say on most branches). **Stated limit under C-0:** these enforce the *presence* of a
citation and the *announcement* of a loss. No mechanism here detects a fabricated citation.
The honest claim is that an unsourced assertion becomes non-committable — not that a
dishonest one becomes impossible.]*

### Defaults (binding until changed; changeable in normal flow with a written rationale)

- **D-1 — Minimal dependencies.** New dep = `pyproject.toml` + `CHANGELOG.md` +
  "couldn't reasonably be done in pure Python or an existing dep." *[src: charter D-1;
  `../../vision.md` "Minimal dependencies"; `../../CONTRIBUTING.md`; `../../AGENTS.md`
  "What NOT to do".]*
- **D-2 — Anthropic as sole LLM client**, with a planned amendment to provider-agnostic
  + local models post-public; C-2 amends by ceremony then. *[src: charter D-2.]*
- **D-3 — No accounts, no auth** — the current shape, explicitly negotiable. *[src:
  charter D-3; `../../SECURITY.md` "Out of scope".]*
- **D-4 — Commitments hygiene.** Public docs make no response-time SLAs and no recurring
  human-labor promises; machine-enforced gates are exempt. *[src: charter D-4. The two
  hard human SLAs flagged by **F-qe-rel-08** / **F-sec-07** (`SECURITY.md` 5-day/30-day;
  `CODE_OF_CONDUCT.md`) were softened to best-effort in v1.0.6 (**PX-05/07**) — both now
  state no guaranteed timeline. Cited as corrected; do not re-soften.]*
- **D-5 — Open-standards + auditable-iterations mechanics** (JSON Resume intermediate;
  standard fonts, offline render; MIT-compatible licensing with vendored headers;
  per-generation timestamped child context as the audit trail). *[src: charter D-5;
  `../../vision.md`; `../system-model.md`. Audit-trail spine affirmed — **F-arch-07**.
  Vendored axe is MPL-2.0, under-declared in a MIT-only LICENSE — **F-sec-08**; a
  REUSE/SPDX manifest is planned for the public release (v1.1.0).]*
- **D-6 — Per-system tool bundling, progressively disclosed.** Capabilities needing
  extra installs (grounding-scorer models, Chromium) bundle per system; install docs are
  progressive. *[src: charter D-6. Chromium's docs classification (was inconsistent
  across docs, basic-tool vs dev-only — **F-docs-05**) was reconciled in v1.0.7
  (**PX-31**): reclassified PDF-output-only across `docs/user/install.md`'s Prerequisites +
  all 3 OS sequences, correcting the "renders every PDF and the live preview"
  conflation (the live preview is browser-side paged.js, Chromium-free). Cited as
  corrected; do not re-flag. Owner-approved factual reconcile, 2026-07-09, witness
  CW-104.]*
- **D-7 — Release versioning + release notes (adopted 2026-07-13, owner-directed, from
  the v1.1.0 public cut onward).** *Rationale: the project publishes to PyPI and GHCR from
  a pushed tag; a version string is a claim about compatibility and readiness, and it is
  read by machines (pip's resolver) before it is read by anyone. It gets the same
  claims-discipline treatment as any other categorical statement (C-0).*
  1. **Semantic Versioning 2.0.0** ([semver.org](https://semver.org/)) governs the version
     number: MAJOR (incompatible), MINOR (backward-compatible capability), PATCH
     (backward-compatible fix).
  2. **Pre-releases ship under the `alpha → beta → rc` ladder** with a numeric counter —
     `1.1.0-alpha.1` < `1.1.0-beta.1` < `1.1.0-beta.11` < `1.1.0-rc.1` < `1.1.0`. This is a
     deliberate **subset** of what semver permits: it is the intersection where semver and
     Python's PEP 440 order versions *identically*, so the git tag and the published Python
     package can never disagree about which release is newer. Semver's free-form
     alphanumeric identifiers (`1.0.0-alpha.beta`) are **not** used — PEP 440 cannot express
     them, so pip could not order them.
  3. **The git tag is semver; the `pyproject.toml` version is its PEP 440 normalization**
     (tag `v1.1.0-rc.1` ↔ version `1.1.0rc1`). The two are one fact in two dialects, and the
     release workflow verifies they agree *after* normalization — never as raw strings.
  4. **Release notes must disclose fixed vulnerabilities.** Every released `CHANGELOG.md`
     section names every publicly known **runtime vulnerability in Sartor's own code** that
     the release fixes and that already had a CVE (or equivalent public ID) assigned when
     the release was cut. Scope is **the project's own results, not its dependencies**. When
     there are none, the section says so explicitly — silence is not a disclosure. *(From
     the [OpenSSF Best Practices](https://www.bestpractices.dev/) criteria; the N/A
     escape — "users cannot practically update the software themselves" — does not apply
     here, since users install Sartor themselves from PyPI or GHCR.)*
  Enforced by `tests/test_release_versioning_gate.py` + the tag-match step in
  `.github/workflows/release.yml`; mechanics in
  [`enforcement.md`](enforcement.md#b2-d-7--release-versioning--release-notes).

---

## Working model (W-1/W-2)

**W-1 — Parallel-session isolation; serial by current posture.** The isolation
mechanics below are the **construction** that makes concurrent agent sessions safe —
they do not by themselves authorize running sessions concurrently; see the posture
paragraph.

1. **W-1.1 — Worktree-per-session.** Each concurrent agent session runs in its own git
   worktree; sessions never share a working tree. This is the structural precondition
   that makes W-1.2/W-1.3 enforceable rather than advisory.
2. **W-1.2 — Session-scoped global state.** Plan state and its `.approved` marker under
   `~/.claude/plans/` are keyed per project/worktree (`CLAUDE_PROJECT_DIR`), so one
   session's plan lifecycle cannot false-block or wipe another's. No session hand-creates
   the marker a hook checks for — only the sanctioned path (`ExitPlanMode`) creates
   `.approved`.
3. **W-1.3 — Branch ownership.** One branch per session; a session owns its branch
   end-to-end. A worktree-local `HEAD == main`/`master` check backs this structurally,
   so branch ownership is gate-backed, not vigilance-backed.
4. **W-1.4 — Carry-forward discipline.** Tracked-deferred observations (flaky tests,
   drift spotted, process friction, deferred sub-decisions) live in **one** cumulative
   open backlog, not scattered per-branch notes. Every handoff's carried section has three
   parts: **(a)** everything awaiting the owner's decision, **in full**, as one list,
   newest first, each line naming the session that raised it; no owner decision leaves
   this list until it is answered or done; **(b)** a pointer to the board, which is the
   home of every other open observation; **(c)** the authoring session's own block: what
   it saw and did not file, and the evidence for each line it dropped from (a). **The
   next session settles the previous handoff's (c):** each still-open line goes onto an
   item or, if it asks the owner something, into (a); nothing is copied forward as it
   stands. The section is bounded at **150 non-blank lines**, enforced by
   `scripts/verify_doc_template.py` from a marker in the handoff template; the bound
   checks size, not whether the right lines were kept or settled. At **~8–10 open
   items**, a reduction sprint is flagged rather than left to grow unbounded. *[src:
   amended 2026-12-15, owner-directed, `chore/handoff-ledger-shrink`: the 2026-12-14
   handoff carried 901 non-blank lines in 78 blocks, relabelled and copied forward block
   by block, which sessions did not read
   (`../dev/diagnosis/handoff-ledger-shrink-proposal.md`). Owner's words: "Yes, in
   this design (Recommended)"; "Rule + owner list now (Recommended)"; "Yes, 150 lines
   (Recommended)".]* **Live**
   items are tracked as structured files under `../dev/work/items/` (schema:
   `../dev/work/SCHEMA.md`), rendered as `../dev/work/BOARD.md`; `../dev/RELEASE_CHECKLIST.md`'s
   Carry-forward section retains its Resolved/historical archive and now points at the
   board for current state rather than restating it inline. *[src: relocated
   2026-07-28, owner-directed, `chore/work-item-tracking` — single written rationale
   line per this section's own D-1…D-7/W-1/W-2 amendment rule (no full C-0…C-9
   ceremony; W-1.4 is a working-model clause, not constitutional). Vendored from
   `spolia`'s `docs/dev/work/` system, built and proved there first. Trigger: the prose
   ledger's own per-item current-state cost had become the dominant friction — e.g. one
   row needing 16 chronological update-entries across 197 lines to learn "2 remain."
   **Owner note, not yet acted on:** once this system is implemented, used, and
   settled into practice, reconsider promoting this clause's own tracking to the full
   C-0…C-9 amendment ceremony rather than leaving it at the lighter W-clause bar
   indefinitely.]*

**Posture.** W-1.1–W-1.3 are the construction that makes parallel sessions safe *if*
run; they are not, by themselves, a standing authorization to run them. The **operative
default today is serial**: one branch, one session, sequential — no multi-agent
conductor, no parallel lanes, no wave assembly — until Claude Code's reliability is
trusted again (`../dev/RELEASE_ARC.md` Key decision 10, 2026-07-16). This does not
forbid a single session using read-only research subagents; it forbids multi-agent
orchestration that writes code or reports completion on another agent's behalf without
direct, line-level verification. Parallelism is available-by-construction, not
currently endorsed — revisit this posture paragraph, not W-1.1–W-1.4, when reliability
is re-established. *[src: adopted 2026-07-23, owner-directed, from the ledger
walk-through on `fix/panel-css-cascade-residuals`. W-1.1–W-1.3 grounded in **F-gov-02**
(two live isolation collisions found in production hook code: a global `.approved`
marker a second session's plan invalidated, and `cleanup-plan-on-merge` deleting all
plan files + the marker) and **F-gov-01** (the worktree-local `HEAD==main` branch-merge
check); base wording adapted from the 2026-06 product-excellence review's governance
draft §"Working-model governance (W-1)"
([`../dev/reviews/2026-06-product-excellence/03-prescriptions/governance-draft/constitution.md`](../dev/reviews/2026-06-product-excellence/03-prescriptions/governance-draft/constitution.md)),
**reconciled to the serial posture** `../dev/RELEASE_ARC.md` Key decision 10 later
adopted — the draft's original framing ("the real working model is multi-altitude
parallelism; the serial-session framing is stale and retired") is superseded by that
later, owner-directed reversal and is not carried forward. W-1.2 shipped as a
worktree-local hook on `fix/plan-approval-hook-scope` (2026-07-17); W-1.3's branch-check
witness-class fix shipped as **PX-24**. W-1.4 was already treated as citable canon by
`enforcement.md`, `../governance/compliance-log.md`, and `../../AGENTS.md` before this
clause existed to back it — this authoring makes those citations resolve. **F-gov-03**
(the citation gap itself) is resolved by this clause's existence.]*

**W-2 — Governance is constitution-building.** This document *is* the extraction
vehicle: one canonical home the descriptive layer (`vision.md`, `AGENTS.md`,
`SECURITY.md`, and the rest) is audited against — does what Sartor built still match
what this charter says? The operator-stack triad — memory supplies context, governance
directs posture, the operator LLM occupies that space — is the extraction architecture;
the doc-grounded assistant receives its governance interface at build time. A dedicated
governance→assistant design home does not yet exist (**F-gov-10**, WATCH). *[src:
adopted 2026-07-23, owner-directed, from the same ledger walk-through as W-1; base
wording adapted from the 2026-06 review draft §"W-2"; `../wiki/pages/governance-extraction.md`.]*

---

## Amendment ceremony

This charter is itself amended under the ceremony below — C-7 through C-12, and this
Working-model section were each added this way; the ceremony was practiced by
convention (a dated `[src: adopted …, owner-directed, from …]` tag on each) before it
was written down as its own rule here.

Amending a **constitutional clause (C-0…C-12)** requires, in order:

1. a dated amendment entry **in this document** — the `[src: adopted <date>,
   owner-directed, from <trigger>]` tag with rationale — following the same clauses
   it amends, not a separate changelog of governance edits;
2. a `../../CHANGELOG.md` entry;
3. explicit **owner sign-off at merge** (the PR channel `../../AGENTS.md` "Branch
   close-out checklist" already requires for every branch, not an additional gate);
4. once the compliance-witness subagent runs against the change, a flag in its next
   drift report — **witness, not approver**: it records the amendment, it does not
   gate the merge.

*[src: editorial change, 2026-10-01, owner-directed, from `feat/docs-assets-enforcement`
(Epic D, D4): each clause C-0…C-12 now has its own `###` heading, so a citation can
deep-link to it and the doc lints can check clause references (docs IA design §5.8); and
the product name in sentences is `Sartor`, not the `sartor.` wordmark (style guide §1,
owner decision O-1). No clause's wording or meaning changed beyond the product name.
Recorded in `CHANGELOG.md`; owner sign-off at the Epic D PR.]*

**Defaults (D-1…D-7) and the working model (W-1/W-2)** change in normal branch flow
with a single written rationale line — no full ceremony; they are named "binding until
changed," not constitutional.

*[src: charter "Amendment ceremony" (2026-06 product-excellence review, reviewer
proposal, confirmed at sign-off); witness-class precedent
[`enforcement.md`](enforcement.md) "Wiki freshness" row (**F-gov-06**) — the
`wiki-freshness-reminder` witness hook + honest `.last_ingest_sha` sentinel is the
working precedent for a gate that records without taxing the owner, the same posture
this ceremony's step 4 takes toward amendments.]*
