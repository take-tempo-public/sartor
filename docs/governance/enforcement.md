# Enforcement practices — what becomes a gate, what stays witness

> **Purpose:** which load-bearing rules in [`charter.md`](charter.md) graduate to
> machine enforcement (blocker hook / witness hook / CI gate) and which stay
> best-effort, by design — and the ship state of each. Honors **C-0**: categorical
> claims are made only where a deterministic test enforces them by construction; soft
> rules describe mechanism and effort. Honors **P-3 / D-4 / E-1**: prefer machine-run
> gates that keep themselves honest over recurring human-labor obligations.
> **Audience:** `dev` — contributors and agents deciding whether a rule should be a gate; the
> future compliance agent.
> **Authoritative for:** the gate/witness/tribal split and each item's ship state.
> Evidence base cited by `F-id` ([`../dev/reviews/2026-06-product-excellence/02-assessment/findings-register.md`](../dev/reviews/2026-06-product-excellence/02-assessment/findings-register.md));
> `F-id` pinned at `c6e0437`, **ship columns reconciled to current `main`.**

## The posture in one line

Three charter categoricals — **egress (C-2)**, the **deterministic–LLM boundary
(C-6)**, and **shipped-template ATS properties (C-5)** — assert "never / only / always".
C-0 says a categorical is licensed *only where a deterministic test enforces it by
construction*. So each **needs** a machine enforcer or the charter overclaims. As of
v1.0.7 the **egress gate has shipped** (PX-08); the **boundary gate has since shipped
too** (v1.0.8 Sprint 8.3a, PX-20). The **ATS-template gate stays forward-sequenced**
(v1.1.0) and until it lands, C-5's honest register stays mechanism-and-effort.
Everything that depends on LLM behavior, owner availability, or human judgement stays
witness/best-effort — and that is correct, not a gap (D-4, E-1, T-C).

## Enforcement vocabulary

- **Blocker hook** — PreToolUse, `exit 2`, refuses the action. 8 exist
  (F-gov-04's original 7, CONFIRMED, plus `require-evidence-before-fix`
  added for charter C-7 — see `tests/test_governance_hooks_gate.py`).
- **Witness hook** — PostToolUse, always `exit 0`, surfaces a nudge. 3 exist; the
  wiki-freshness reminder + honest sentinel are the working amendment-ceremony precedent
  (F-gov-04, F-gov-06).
- **CI gate** — a workflow step whose non-zero exit fails the check. Today: `ruff` +
  `mypy` + `pytest` (3-version matrix) + a label-gated grounding-only eval-smoke
  (F-qe-rel-05, F-qe-rel-10). **CI is live, not latent** — the git remote
  (`take-tempo-public/sartor`) is active and `main` carries branch protection with 6
  required status checks (`strict: true`), verified via
  `gh api repos/take-tempo-public/sartor/branches/main/protection` this session.
- **Convention-only** — documented, AST/grep-true, but no mechanism fails on a
  regression.
- **Tribal / witness-prose** — lives in `AGENTS.md`/`CLAUDE.md` or memory; relies on
  the agent reading and complying.

## The enforcement map

### A. C-0 categoricals that NEED a machine enforcer (the spine)

| Rule (charter) | Current | Recommended | Finding | Ship state |
|---|---|---|---|---|
| **C-2 egress** — telemetry never leaves; two sanctioned classes only | **committed test** (pytest-socket / allowlist on the enumerable destination set) | — (shipped) | F-qe-rel-02 **(P0)**, F-sec-01 | **SHIPPED v1.0.6/7** — [`../../tests/test_egress_allowlist.py`](../../tests/test_egress_allowlist.py) (PX-08) |
| **C-2(i) no runtime CDN** | vendored + SRI-pinned; no external CDN at runtime | — (shipped) | F-sec-03, F-docs-02, F-vision-05 | **SHIPPED v1.0.6** (PX-01 — Chart.js vendored) |
| **C-6 deterministic–LLM boundary** — "Inviolable" | **committed AST-walk test** — [`../../tests/test_construction_boundary.py`](../../tests/test_construction_boundary.py) fails the pytest job on an `import analyzer`/`anthropic` in any of the 8 deterministic modules | — (shipped) | F-arch-01, F-qe-rel-04 | **SHIPPED v1.0.8 Sprint 8.3a** (WS-1, PX-20) |
| **C-1 loopback bind** — "binds to 127.0.0.1 only" | **committed unit test** — `tests/test_config.py` pins `Config.host == "127.0.0.1"` and the Flask config host | — (shipped) | F-sec-02 | **SHIPPED v1.0.8 Sprint 8.3a** (PX-19) |
| **C-5 ATS-safe templates** — "all the time" | template properties asserted in prose; PDF/render path browser-dependent | **CI gate**: shipped-template property assertions (single-column / plain-bullet / standard-font) inside the UX/PDF job below | F-qe-rel-01 (vehicle), C-5 trace | **owed — v1.1.0** |

Each row is a C-0 categorical in a *deterministically-enforceable* domain (network
egress, module boundary, shipped-artifact properties). C-0 makes the gate the
**condition** under which the charter is allowed to keep the absolute. Until the gate
exists, the honest register is mechanism-and-effort, not "never."

### B. New CI gates the release-pass plan adds

| Gate | What it runs | Why it must be CI, not local | Finding | Ship state |
|---|---|---|---|---|
| **UX / a11y / PDF job** | dedicated job that `playwright install chromium` + `pytest -m ux` as a **required** check | E-2 promises "machine-checked in CI, free forever"; the tier *silently skips* without a browser, so the promise is local-only | F-qe-rel-01 **(P0)**, F-expa11y-01, F-expa11y-05 | **SHIPPED v1.1.0** — the job runs in `ci.yml` and is one of the **6** required checks in `main`'s branch protection (re-derived from the live protection this session, not the prior "4") |
| **Egress falsifiability** | socket/allowlist test (row A) | makes C-2 falsifiable; would have caught the CDN fetch | F-qe-rel-02 **(P0)** | **SHIPPED** (PX-08) |
| **Import-boundary** | AST test (row A) | makes C-6 fail-closed | F-arch-01, F-qe-rel-04 | **SHIPPED v1.0.8 Sprint 8.3a** (PX-20) |
| **E-2 machine badges** | Dependabot (pip · github-actions · npm · docker, the last added by item 218), OpenSSF Scorecard (`scorecard.yml`, re-scored on every push to `main`), REUSE/SPDX lint, CodeQL SAST | E-1 prefers machine-run measures *because they keep themselves honest*; none existed | F-qe-rel-03, F-sec-08, F-sec-09 | **SHIPPED v1.1.0** (`chore/scorecard-and-docs-voice`) — REUSE reports **compliant** (633/633 files); Scorecard's `Code-Review` + `Fuzzing` checks stay at 0 as *reasoned accepted gaps* ([`../dev/keep-ledger.md`](../dev/keep-ledger.md) SC-01/SC-02), deliberately not gamed. No pip lockfile yet — that remains an open owner decision |

The eval-quality regression gate already in CI (`REGRESSION_DELTA` → exit 2 → fails
eval-smoke) is a **KEEP** — affirm and protect it; the exit-2 path is itself guarded
(PX-13). It covers the grounding rubric across 3 synthetic fixtures only, not the full
matrix, and runs only on the `eval` label (F-qe-rel-05). Real-corpus coverage is
sequenced (PV-1/PV-2), not silently assumed (F-qe-rel-07, WEAKENED).

### B2. D-7 — release versioning + release notes

*Added 2026-07-13 with charter **D-7** (owner-directed). These fire at the release
boundary, which is the one moment the project makes a machine-read claim (a version
string pip's resolver obeys) to people who are not in the repo.*

| Gate | What it runs | Why it must be a gate | Ship state |
|---|---|---|---|
| **Version-policy test** | [`../../tests/test_release_versioning_gate.py`](../../tests/test_release_versioning_gate.py) — `pyproject.toml`'s version is valid PEP 440, is inside the sanctioned `alpha`/`beta`/`rc` + numeric ladder, and round-trips to its semver tag | A version outside the ladder (semver's free-form `1.0.0-alpha.beta`) is unorderable by pip — the failure is silent and lands in *users'* resolvers, not ours | **SHIPPED v1.1.0** |
| **Tag ↔ package agreement** | `.github/workflows/release.yml` "Tag matches pyproject version" — compares the pushed tag and the packaged version **after PEP 440 normalization**, via `scripts/release_version.py` | The two dialects spell the same release differently (`v1.1.0-rc.1` ↔ `1.1.0rc1`); a raw string compare fails every pre-release, and the failure surfaces only at publish time | **SHIPPED v1.1.0** |
| **Vulnerability disclosure in release notes** | [`../../tests/test_release_versioning_gate.py`](../../tests/test_release_versioning_gate.py) — every released `CHANGELOG.md` section carries an explicit fixed-vulnerability statement (the CVEs fixed, or "none") | D-7.4 / OpenSSF Best Practices. Silence reads as "nothing to disclose," which is a claim — and an unverified one. The gate forces the statement to be *made*, not assumed | **SHIPPED v1.1.0** |

The disclosure gate checks that the **statement exists**, not that its content is true —
no machine can verify "we fixed every CVE we knew about." That is the honest boundary: the
gate makes the claim *unavoidable* and puts it in front of a human at release-cut time,
which is where the judgment belongs (the same witness-vs-blocker split as §D).

### C. Blocker-hook corrections (existing gates that are wrong)

| Fix | What | Finding | Ship state |
|---|---|---|---|
| **F-gov-01 — block-merge direction** | `block-merge-to-main.sh` matched `git merge … main` and `git push … origin main`, but the **dominant** path — checkout `main`, then `git merge feature --no-ff` — names the branch, not "main", and passed unblocked. Fix: a current-branch check — if `git rev-parse --abbrev-ref HEAD` == `main`/`master`, require `CLAUDE_CONFIRM_MERGE=1`. (`--abbrev-ref HEAD` is worktree-local — safe under W-1, per F-gov-02.) Witness-class, narrow; no new prose. | F-gov-01 (P1, CONFIRMED) | **lands this branch — PX-24** |
| **F-gov-07 — remove the contradictory hand-create hint** | `check-plan-approved.sh` printed `New-Item -Force … .approved`, teaching the agent to hand-create the very marker the never-hand-create rule forbids (AGENTS.md + memory). DEBUFF: delete those hint lines; the failure message says "Write a plan and call ExitPlanMode." and stops. The fix is *removing* an instruction, not adding enforcement. | F-gov-07 (DEBUFF) | **lands this branch — PX-28** |
| **route-security-lint scope** | hook is `app.py`-only; dark on blueprints. Extend the matcher when blueprint routes land (already a RELEASE_ARC task); scope SECURITY.md to app.py-resident routes. **Not** load-bearing today (the one blueprint route is localhost-gated, read-only, builds no path from input). | F-arch-03 (WEAKENED → P2/P3), F-sec-05 | **owed — v1.0.8** |

### C2. C-10 — enumerate consumers before changing a contract

| Gate | What it runs | Why it must be a gate | Ship state |
|---|---|---|---|
| **`require-consumer-enumeration` PreToolUse guard** | [`../../scripts/enforcement/guards/require_consumer_enumeration.py`](../../scripts/enforcement/guards/require_consumer_enumeration.py) — blocks `Edit`/`Write` to a gated surface until `docs/dev/blast-radius/<branch-slug>.md` has a `## Consumers` section *naming that surface* | The advisory form already existed and the repo converged on the discipline by hand three times — each time caught by a person, never a mechanism. The failure mode is an agent judging mid-change that this change is small enough to skip it, which is exactly what a rule may not leave to judgment (the C-7 precedent) | **SHIPPED** — gated by [`../../tests/test_consumer_enumeration_gate.py`](../../tests/test_consumer_enumeration_gate.py) |
| **Gated-surface registry audit** | [`../../tests/test_blast_radius_classification.py`](../../tests/test_blast_radius_classification.py) — dual check over [`../../scripts/enforcement/blast_radius.py`](../../scripts/enforcement/blast_radius.py): `stale` (a registered path that no longer exists) **and** `offenders` (a module crossing `FAN_IN_THRESHOLD` non-test importers that is neither gated nor explicitly acknowledged) | A curated list with only a stale check rots in the *safe* direction and gives false confidence; the offenders half is what forces a decision when the codebase grows a new widely-consumed helper. Mirrors `SANCTIONED_EGRESS_FILES` / `wiki_relevance` | **SHIPPED** — it rejected two wrong entries on its first run |

**Stated limits (C-0 — named, not silently upgraded to "enforced"):** the guard is
path-level, so it cannot distinguish a signature change from a comment fix inside the
same file; and the computed offenders audit covers first-party **Python** import fan-in
only, leaving JS, Jinja templates and CSS curation-only — so the `loadComposition()`
incident that motivates C-10 sits in that blind spot. "Was the dossier written *before* the
edit" leaves no artifact to check later, so the commit-time and pull-request checks
(item 50, "Enforcement reach" below) prove only that the dossier is there.

### C3. C-11 — a changed system prompt needs a bumped version (item 181)

| Gate | What it runs | Why it must be a gate | Ship state |
|---|---|---|---|
| **System-prompt lock** | [`../../tests/test_prompt_hash_gate.py`](../../tests/test_prompt_hash_gate.py) recomputes a SHA-256 for each system prompt `analyzer.py` sends (the 17 registry constants, the avatar prompt, the `extract_experiences` prompt) and compares it with the committed [`../../evals/prompt_hashes.json`](../../evals/prompt_hashes.json). A hash that changed under an unchanged `PROMPT_VERSION` (`AVATAR_PROMPT_VERSION` for the avatar prompt) fails; any other difference fails as a stale lock. [`../../scripts/prompt_lock.py`](../../scripts/prompt_lock.py) `--write` refuses to record a changed hash under an unchanged version. It runs inside `python -m scripts.gate` (the pytest step), so CI binds every agent | The bump rule was "convention + witness": an edit that forgot the bump passed every check, and the dashboard then attributed a regression to the wrong prompt version. That is the recurrence C-11 names; the failure mode is judging mid-edit that this change is too small to bump | **SHIPPED** (item 181) |

**Stated limits (C-0):** the lock covers **system prompts only**. The user-prompt templates are inline f-strings with dynamic content (about 25 sites), so a change there still relies on the convention below and is **unenforced**. A lock edited by hand, hash and version together, passes: `--write` cannot stop that, and a comparison against the lock on `origin/main` would, but it is fragile on shallow CI clones and is not built.

### D. Rules that stay witness / best-effort by design (do NOT gate)

| Rule | Enforcement | Why it stays soft |
|---|---|---|
| Vulnerability / conduct response time | **best-effort prose** — `SECURITY.md` + `CODE_OF_CONDUCT.md` state no guaranteed timeline | D-4 bans day-count SLAs and recurring human-labor promises; a gate here would tax the owner's life (F-qe-rel-08, F-sec-07). **Already softened in v1.0.6 (PX-05/07)** — cited as done, do not re-soften |
| Wiki freshness | **witness hook** (always exit 0) + honest sentinel | an ingest costs LLM tokens; a human decides when to pay. The freshness reminder is the amendment-ceremony precedent (F-gov-06), not a gate |
| Grounding strictness / no-invention | **prompt mechanism + witness metric** (`grounding_overlap`), never a categorical | C-0 bars LLM-behavior absolutes; the metric *measures*, it does not enforce by construction. The absolute "the LLM cannot invent facts" copy was struck in v1.0.6 (PX-09, F-vision-02/F-docs-03). Over-suppression is uninstrumented (F-eval-01) — instrument as a witness signal, not a gate |
| Parallel-session isolation (W-1) | **worktree-local hooks: DONE; written governance: DONE** | the "make the plan hooks worktree-scoped" half **shipped** on `fix/plan-approval-hook-scope` — `check-plan-approved.sh`/`mark-plan-approved.sh`/`cleanup-plan-on-merge.sh` now key their marker/pointer state off `CLAUDE_PROJECT_DIR`, so a concurrent session in a different project/worktree can no longer false-block or wipe this one's approved plan (F-gov-02, backing **W-1.2**). The written-governance half **landed on `docs/charter-w1-amendment`**: [`charter.md`](charter.md#working-model-w-1w-2) now carries the real W-1.1–W-1.4 clauses + the serial-posture paragraph — **F-gov-03 resolved**, the citation is no longer dangling |
| Close-out sweep / handoff / carry-forward ledger | **tribal (`docs/dev/maintainer-lane.md`, split out of AGENTS.md in Epic D D3) — keep tribal** | judgement-shaped, no clean deterministic predicate; honestly separated from the enforced set today (F-gov-04). The carry-forward discipline (charter W-1.4) is a written rule, not a gate, except for one part: since 2026-12-15 `scripts/verify_doc_template.py` refuses a handoff whose carried section is over the template's `max-lines` limit (150 non-blank lines, counted to the next section's heading). That checks size only; one very long line still counts as one. Whether the owner's decisions are all there, and whether an earlier session's lines were filed rather than dropped, stays unenforced — do not manufacture a brittle predicate |
| New-dependency justification; the `PROMPT_VERSION` bump for a change to a user-prompt template | **convention + witness** | `ruff-changed` blocks lint, but the "couldn't be done in pure Python" rule stays reviewer-judgement; gating it invites false positives. The bump rule for **system prompts** moved to a gate in C3 (item 181); a user-prompt template is inline text with dynamic parts, so no stable hash exists to compare, and that half stays **unenforced** |

## Enforcement reach — WHICH agents each gate actually binds (read this before extracting governance)

> **This section is the extraction checklist.** A clause enforced only by a Claude Code hook
> **does not travel** — not to Codex, Cursor or Aider today, and not to a governance package
> extracted into another project tomorrow. The split below is invisible from any single file,
> which is exactly why it went unrecorded until 2026-08-05.

Guards reach agents through three adapters with very different coverage:

| Adapter | Reach | Guards routed |
|---|---|---|
| `adapters/git_hook.py` (opt-in `.githooks/`) | **tool-agnostic** — Codex, Cursor, Aider, a human on the CLI | `block_failing_work_items`, `block_merge_to_main`, `block_personal_detail`, `block_record_rewrite`, `block_secrets`, `block_stale_handoff_stamp`, `require_consumer_enumeration`, `require_evidence_before_fix`, `require_feature_branch`, `route_security_lint`, `ruff_changed`, `validate_context` |
| `ci_backstop.py` + [`../../scripts/gate.py`](../../scripts/gate.py) | **binds everyone**, even with no hooks installed | `block_secrets` (CI backstop); `require_consumer_enumeration` and `require_evidence_before_fix`, over a pull request's changed files (CI backstop); the rules behind `block_personal_detail` and `block_record_rewrite`, run as tests ([`../../tests/test_personal_detail_check.py`](../../tests/test_personal_detail_check.py), [`../../tests/test_record_rules.py`](../../tests/test_record_rules.py)); the C-11 closure bar in [`../../scripts/work_items.py`](../../scripts/work_items.py) |
| `adapters/claude_hook.py` · `claude_dispatcher.py` · `bash_dispatcher.py` · `claude_context_hook.py` · `prompt_witness_hook.py` | **Claude Code only** | `verify_binary_on_path`, `interrogative_witness`, `block_subagent_git_stash`, `block_doubled_backslash`, `block_long_bash_command`, the C-8/C-12 context hooks |

### The gap, named

**C-7 and C-10 left the gap on 2026-12-23 (item 50), at commit time and on a pull request.**
`require_evidence_before_fix` and `require_consumer_enumeration` were Claude Code only. Each
now also runs at git `pre-commit`, where its own `decide` judges every path the commit adds,
changes or deletes. A shell write to a tracked file, which no edit hook sees, is judged there
when it is staged. `ci_backstop.py` asks the same `decide` about every file a pull request
changes, against its head branch's dossier, inside the required `quality` checks. It exempts
nobody, so a Dependabot branch that changed a gated surface would be refused too. Stated
limits (C-0):

- **It judges a finished change.** C-7 and C-10 ask for the dossier *first*; outside Claude
  Code that order is not enforced, only that the dossier is there by the commit, or by the
  pull request.
- **The local hook binds only a clone with `core.hooksPath` set.** `git commit --no-verify`
  skips it. The pull-request check does not depend on it.
- **A push to `main` is not judged.** It has no head branch to judge by. Branch protection
  sends every change through a pull request; an admin who bypasses it bypasses this too.
- **A pull request can change its own check.** CI runs the copy of `ci_backstop.py` and the
  guards that the pull request carries.
- **The fix rule keys on the branch name.** A fix on a branch not named `fix/` is not caught.
- **The plan gate and the interrogative pause have no commit-time form.** A shell write is
  still outside the plan gate.
- **The dossier is read from the working tree**, so at commit time one written but not staged
  passes. In CI the working tree is what was pushed, so the pull-request check catches it.
- **What a merge brings in is not judged.** When a merge is concluded by `git commit`, a file
  staged exactly as the other side has it is that side's change; a file edited on top of it is
  judged. A detached HEAD, as in a rebase, names no branch and is allowed.

C-8's `restore-evidence`/`capture-before-compact` and C-12's compaction disclosure are still
Claude Code only: outside it nothing enforces them.

**`verify_binary_on_path` (`feat/verify-dont-assume-guard`) is Claude Code only, and
deliberately has no planned git-native path.** It parses a Bash
command-string, a shape that exists only in the Claude PreToolUse contract; a git
`pre-commit`/`pre-push` hook never sees a proposed shell command, so there is no equivalent
input to route this guard from. Named here rather than left to be discovered during
extraction.

**`interrogative_witness` (work item 87) is Claude Code only by NATURE, not by gap.** The
"was the triggering user prompt a question or a directive?" pause it enforces — one
self-clearing refusal on the first Edit/Write after each user prompt, armed by the
`UserPromptSubmit` classifier in `adapters/prompt_witness_hook.py` — is about a Claude
*session's* prompt/turn structure. Git hooks have no user prompt at all, so unlike C-7/C-10
there is no unenforced clause here waiting for a tool-agnostic path; the extraction can
skip it without losing coverage. Stated limits (C-0/C-11): intent classification is not
deterministic — both halves are witnesses that force the consideration, not gates that
prove intent, and every failure path fails open by design. The pause is scoped to the main
agent: a PreToolUse payload carrying `agent_id` (a subagent's) is skipped (item 94,
`docs/dev/diagnosis/witness-subagent-scope.md`). Item 164
(`docs/dev/diagnosis/recurrence-guardrails.md`) closed two more gaps, and item 169 widened the
first:

- **A notification or a subagent hand-back does not arm the pause.** Both reach the hook as a
  `UserPromptSubmit`, and only the start of the `prompt` tells them from a typed one: the
  payload carries no `origin` field. A background-task notification begins
  `<task-notification>` (observed 2 of 2). A subagent's hand-back begins with an
  `<agent-message` tag that carries a `from=` attribute (item 169, observed 2 of 2 once the
  trace recorded tags; `docs/dev/diagnosis/run-a2-guards/witness169.md`). Either turn moves the
  event counter only. Limits: a prompt shape not seen still arms, which is the safe direction; a
  cron firing also arms, because the hook receives the bare scheduled text with no marker; and
  an owner who pastes text starting with either tag gets no pause for that turn.
- **A paused call's batch-mates are refused with it.** A PreToolUse hook judges one call and
  cannot see its batch: at hook time the paused call is not in the transcript yet (observed 2
  of 2). So for `SARTOR_WITNESS_BATCH_WINDOW_S` seconds (default 3, 0 disables) after a pause,
  main-agent Edit/Write calls are refused as siblings, and the batch applies all or nothing.
  **This half is a timing heuristic, not a gate:** a sibling that arrives later than the window
  lands as before, and a re-run that arrives inside it is refused once more. It fails open.

**`block_subagent_git_stash` (Epic C C1c, 2026-09-24) is Claude Code only by NATURE.** It
refuses a state-changing `git stash` (anything but `list`/`show`) in a Bash command whose
PreToolUse payload carries `agent_id`, meaning a subagent issued it. That discriminator exists
only in the Claude hook contract, because a git hook cannot tell which agent ran `git stash`.
It exists because pipeline run `wf_9f0c8afe-bf9`'s refuter stashed and popped the shared tree
mid-review, a C-11 recurrence of agent stash incidents. Stated limit (C-0): it reads the
command *string*, so `git stash` reached indirectly (a script file, a `subprocess` call) is
not caught.

**`block_doubled_backslash` (item 142, 2026-10-07) is Claude Code only by NATURE.** On
Windows it refuses a Bash-tool command that contains two consecutive backslashes. The Bash
tool starts Git Bash as a native Windows program, and Git Bash halves every doubled
backslash while it rebuilds its argv from the command line, before bash parses anything
([`../dev/diagnosis/heredoc-escape-guard.md`](../dev/diagnosis/heredoc-escape-guard.md)). A
git hook never sees a Bash-tool command, so there is nothing for another tool to route. It
exists because heredoc'd scripts and `grep`/`sed` patterns were silently corrupted at least
nine times, a C-11 recurrence. Stated limits (C-0):
- It assumes every win32 Bash tool collapses, and allows everything elsewhere (owner
  decision). `tests/test_bash_backslash_collapse.py` pins the collapse.
- It reads only the command string. A script file run by path is not inspected, and the
  Write tool writes those bytes exactly.
- `MSYS=noglob` is no way round it: on the Bash tool's real command line it breaks every
  quoted command (item 157,
  [`../dev/diagnosis/bash-tool-transport.md`](../dev/diagnosis/bash-tool-transport.md) O3).

**`block_long_bash_command` (item 158, 2026-10-08) is Claude Code only by NATURE**, for the
same reason. On Windows it refuses a Bash-tool command whose wrapped length (its length, plus
4 for every `'`, which the harness rewrites as `'"'"'`) exceeds 8,186 − 1,024 characters. Git
Bash silently cuts its command line at 8,186 characters. The cut lands inside the harness's
`eval '…'`, so bash refuses the whole command with
`unexpected EOF while looking for matching`
([`../dev/diagnosis/bash-tool-transport.md`](../dev/diagnosis/bash-tool-transport.md)). It
exists because long heredoc'd scripts were refused six times, a C-11 recurrence. Stated limits
(C-0):
- The 1,024-character reserve estimates the harness's own wrapper, which the guard cannot see:
  408 characters measured on the owner's machine. A much longer home or temp path, or a
  harness release that adds setup text, could let a cut command through.
- It counts Python characters. Characters outside the Basic Multilingual Plane may count as two
  for the runtime (not measured).
- `tests/test_bash_backslash_collapse.py` pins the 8,186 cut against the guard's constant.

Of the C-11/C-12 mechanisms added 2026-08-05, **only the closure bar binds every agent**
(it rides `gate.py` + CI); the observed-citation floor is part of C-7's rule, so it runs at
`pre-commit` with it (above), the compaction receipt is a Claude Code hook, and the handoff recurrence section is a script anyone *can* run but nothing
*forces* a non-Claude agent to.

This is a **stated limit, not a defect to paper over** (C-0). The owner decided C-7's and
C-10's part of it: "Both: local hook and pull-request check", "Required for everyone". The
two checks described above are that decision, built under work item **50**.

**Kept honest by construction.** [`../../tests/test_enforcement_coverage.py`](../../tests/test_enforcement_coverage.py)
*derives* the routing from `git_hook.py` at runtime and fails if a guard is added without
declaring its reach, if the declared table drifts from what the adapter actually imports, or
if this section stops naming the gapped guards. So the gap cannot be silently inherited: a
future branch that closes it, widens it, or adds a new Claude-only guard has to say so in
the diff.

## Why the split is principled, not lazy

The dividing line is **C-0's own test**: *can a deterministic check enforce this by
construction?* Egress, module boundary, bind host, and shipped-template properties —
**yes**, so they graduate to gates and the categorical earns its keep. LLM grounding,
owner availability, agent close-out judgement — **no**, so they stay witness/prose and
the honest register is mechanism-and-effort (P-3). Same logic E-1/T-C already resolved:
machine-run measures may be inviolable *because they keep themselves honest*;
human-promise measures stay best-effort *because a hard promise becomes an obligation
that consumes its owner* (D-4). Proposing a recurring human SLA as a hard commitment
would itself violate the charter.

## Implementation status (so this maps cleanly)

> **Status 2026-09-30 (Epic D D3):** everything in the list below has shipped. That includes
> items 1–2 and the four forward-sequenced gates in item 5; the ship-state columns of §A and
> §B above are current. The dispatcher consolidation described at the end has since grown:
> as of 2026-12-23 the Edit/Write dispatcher runs the plan gate and eight guards, and a Bash
> dispatcher runs eight. The live roster
> is [`../dev/tooling.md`](../dev/tooling.md). The list and paragraphs below are kept as the
> record of how the v1.0.7 slice was sequenced.

The v1.0.7 governance slice, as it was sequenced:

1. **F-gov-07** — delete the `check-plan-approved.sh` hand-create hint. **This branch
   (PX-28).** One-line-class, no risk.
2. **F-gov-01** — add the `HEAD == main` branch check to `block-merge-to-main.sh`.
   **This branch (PX-24).** Witness-class, worktree-local.
3. **Egress falsifiability test** (F-qe-rel-02 P0) — committed socket/allowlist test;
   **SHIPPED** in the v1.0.6 batch (PX-08), landed after PX-01 vendoring so the suite
   stays green. Pinning the loopback bind in the same test (F-sec-02) is **owed —
   v1.0.8**.
4. **D-4 softening** (F-qe-rel-08, F-sec-07) + disclosure-channel fix (F-sec-11) —
   **SHIPPED** in v1.0.6 (PX-05/07).
5. Forward-sequenced: **import-boundary gate** (F-arch-01, v1.0.8), **loopback-bind
   gate** (F-sec-02, v1.0.8), **UX/a11y/PDF required CI job** (F-qe-rel-01 P0, v1.1.0),
   **E-2 machine badges** (F-qe-rel-03, v1.1.0).

The two hook corrections that originally landed on PX-24/PX-28 were narrow edits to
existing Claude-only scripts; the **portable-enforcement-core migration** — lifting the
portable guards into a tool-agnostic shared core invoked by both committed git-hooks and
the Claude plugin, with CI as the server-side backstop — was **decided (split) on
`design/governance-extraction` (2026-06-15)** and **landed on
`feat/portable-enforcement-core` (2026-07-08, Sprint 8.7 / TRAIN 4)**: one guard
implementation per rule in `scripts/enforcement/guards/`, three consumers (the Claude
PreToolUse adapter, the opt-in native git hooks at
[`../../.githooks/`](../../.githooks/) via `core.hooksPath`, and the CI backstop step
in `.github/workflows/ci.yml`, itself live — the git remote is active and `main`'s
branch protection enforces it as a required check). The
migration also fixed the two `block-merge-to-main` defects filed against it (the
`merge-base`/`merge-tree` false positive, and resolving HEAD against the invocation's
own cwd instead of the hook process's ambient cwd — see
`scripts/enforcement/guards/block_merge_to_main.py`'s docstring and
`tests/test_enforcement_core.py`). See charter W-1.1/W-1.3; design §5;
[`../dev/RELEASE_CHECKLIST.md`](../dev/RELEASE_CHECKLIST.md) Carry-forward ledger for the
resolution record.

**`chore/hook-dispatcher` (PX-37, kit-adoption commitment 3's hooks half, 2026-07-20)**:
re-homed every hook script from `.claude-plugin/hooks/` to root `hooks/`, and
consolidated five of the eight blockers — `require-feature-branch`,
`require-evidence-before-fix`, `block-secrets`, `validate-context`,
`route-security-lint` — into one `hooks/edit-write-dispatcher.sh` entry
(`scripts/enforcement/adapters/claude_dispatcher.py`), replacing five separate
per-Edit/Write process spawns with one. No guard decision logic changed; see
`tests/test_governance_hooks_gate.py`'s 2026-07-20 amendment note for the
resulting split between the 8-rule governance invariant and the 5-file on-disk
classification.

**`fix/python-direct-hooks-plan-gate` (items 152/111/154/143, 2026-10-07)**: every
`hooks/*.sh` file is gone. Each `.claude/settings.json` hook is exactly
`python3 "${CLAUDE_PROJECT_DIR}/scripts/enforcement/adapters/hook.py" <name>`, which
`tests/test_settings_hooks_python_direct.py` enforces. The plan gate's shell scripts became
`scripts/enforcement/plan_gate.py`, run inside the Edit/Write dispatcher.
`cleanup-plan-on-merge` was removed (owner decision): its output-grep archived a live plan,
and the edit-time reconciler covers every merge channel. Two new hooks: `plan-write-landed`
(PreToolUse ExitPlanMode, item 143) and `shell-probe` (SessionStart, item 152).

The reason is that a slow hook is an open gate. The harness cancels a hook that outruns
its timeout, and a cancelled PreToolUse hook does not block. On this machine, under memory
pressure, the shell plan gate measured 28–35 s against 20 s and every Edit|Write guard was
skipped (`docs/dev/diagnosis/python-direct-hooks-plan-gate.md` O1).

**Known limits, stated (C-0):**
- *A missing `python3` fails open.* A machine whose `python3` is not on PATH (a python.org
  Windows install ships `python` and `py` only) cannot start any hook. The harness treats
  that as a non-blocking error, so no gate runs. The `shell-probe` hook cannot report it,
  because it runs on `python3` too. Every retired wrapper `exec`-ed `python3` as well, so
  this is not a new dependency, but it is now the only one.
- *Timeouts.* Faster is not instant: a hook can still be cancelled on a machine slow
  enough, and a cancelled gate is open. The before/after timings are in the diagnosis
  dossier.
- *Batched calls (item 143).* `plan-write-landed` covers the plan file only. Any other call
  batched after a paused Write still runs on stale input, because a per-call hook cannot
  cancel the rest of a batch. No mechanism exists for that half.
