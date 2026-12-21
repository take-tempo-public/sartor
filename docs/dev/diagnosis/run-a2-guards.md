# Run brief — a2-guards, run A2 of the alpha-readiness program: the guards

> **Purpose:** the brief for run A2: fix the guards that false-block or go quiet, make the Bash and Edit|Write
> dispatchers block on a guard's own error, add the guard on record paths, and add `ci_wait`'s exit 4 to the close-out
> docs. One branch, one pull request, a close-out unit, run in an attended session.
> **Audience:** `dev` — the session that runs it, and the owner, who is present for it.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method, the limits and the stop rules. Each unit reads that plan, then its own section here.
> Units never edit this brief.

Run id `a2-guards`; its branch is `chore/run-a2-guards`, its units' entries are
`docs/dev/diagnosis/run-a2-guards/<unit>.md`. Written on 2026-12-21 on branch `docs/run-a2-brief`, at `main` `5a94ce36`,
after run A1 (`loop-2026-12-19`, #294) merged. **The sitting has not been held.** The next session holds it with the
owner: it asks the questions in [`../unattended-runs.md`](../unattended-runs.md), "The sitting, before the owner leaves"
that this brief does not settle (listed at the end), writes the run's plan, cuts the run branch and starts the work.

## Where every decision comes from

- **The owner's picks** are quoted from the program doc
  ([`alpha-readiness-program-2026-12-17.md`](alpha-readiness-program-2026-12-17.md)), by card id. A unit that acts on a
  pick quotes it from that doc with its card id, and never takes a pick from this brief's paraphrase. The picks that
  govern this run: `a1-guards` "Yes, all, test first" (the program doc, "The owner's picks", line 243); `a1-227`
  "Isolate and block on error" and `a2-227` "Block on error, with the message and the malformed-input tests"
  (lines 215 and 261); `a1-206` "A guard on record paths" (line 244); `a1-merge` "Keep it: I merge each morning".
- **The owner's answers at the 2026-12-21 session** that wrote this brief (the plan of branch `docs/run-a2-brief`
  quotes them):
  - run A2 is an **attended session**, not an unattended `run_loop` run;
  - **items 206 and 245 are both in**;
  - **landing:** "Pre-approve push and PR" for `chore/run-a2-guards` only: push, open the pull request and wait for
    `ci_wait` exit 0 without asking again. The owner merges. **Spend: none.**
  - **memory stop:** "Retry once after a pause": wait a few minutes, check free memory with
    `scripts.gate._available_memory_gb` and `tasklist` for orphaned pytest or browser processes, retry the gate once,
    then stop and report;
  - **status calls:** "Keep blocked until started": 206 and 245 stay `blocked` until their unit starts, and go back to
    `blocked` or close before the next unit starts, so Open never passes 10 (it is 9 with item 247);
  - **cadence:** "Stop after each unit": show the red-first failure line, the diff and the fast-gate result, commit,
    then wait for the owner's OK before the next unit;
  - `ci_wait`'s **exit 4 docs edit is approved**; the merge guard's **seventh over-block** is decided by item 229's
    probes (rule under unit 2); the **hook-refusal rule** is interim and tracked on item 247.

## Why attended

[`../unattended-runs.md`](../unattended-runs.md), "When not to run unattended", lists "an edit to the plan gate or to a
guard that governs the run itself". Units 1 to 7 edit Bash and Edit|Write guards that every later command and edit in the
session passes through, so a fault there can stop the session with nobody to clear it. The owner's pick `a1-guards`
approves the edits, not running them unattended. The queue and entry files may still be used as the record. Nobody
starts `run_loop.py` for these units.

## Evidence: what was re-read on 2026-12-21, and what was not

Re-read at `main` `5a94ce36`. **Everything not listed is still the reviewer's report or the item's own text**, and the
unit that acts on it checks it first. A finding that does not hold is not acted on: the unit says so in its entry and
moves on.

| Item | Status | Re-read |
|---|---|---|
| 227 | watching | `scripts/enforcement/adapters/bash_dispatcher.py:69-71`: `run_all` is `[claude_hook.dispatch(name, payload) for name in _GUARD_ORDER]`, no `try`; `claude_hook.py:74-86` (`dispatch`) and `hook.py:51-59` (`main`) add none. **The same shape is in `claude_dispatcher.py:64-66`, the Edit\|Write dispatcher**, which the item only said to check. |
| 226 | watching | `scripts/enforcement/gitutil.py:69-80`: `staged_files` runs `git diff --cached --name-only --diff-filter=ACM` with rename detection on. `ruff_changed.py:21` is `\bgit\s+commit\b`; `block_personal_detail.py:62` is `\bgit\b[^;&|\n]*\bcommit\b`. The rename reproduction (`R063`, empty list) is the item's own, from 2026-12-15, not re-run here. |
| 53 | watching | `scripts/enforcement/guards/verify_binary_on_path.py:27-28` says a heredoc redirect makes the whole command unparseable and allowed, and `:74` takes the splitter from `scripts/enforcement/shell_split.py`. **Not re-read: whether the false block still reproduces.** The item records two live cases (2026-08-06, 2026-10-22). The unit reproduces it first. |
| 229 | watching | `scripts/enforcement/guards/block_merge_to_main.py`: `_HEREDOC_RE` `:203`, `_cut_heredocs` `:369`, and `verdict.raw(body, heredoc_body=True)` `:491` judges a heredoc's body; the docstring at `:93-95` states a known limit. The seventh over-block is run A1 unit `limits`'s probe (`docs/dev/diagnosis/run-loop-2026-12-19/limits.md:43-60`), **not re-probed here**. |
| 169 | watching | `scripts/enforcement/guards/interrogative_witness.py:77`: `_NON_HUMAN_PROMPT_RE = re.compile(r"\s*<task-notification>")`, the one exempt shape. The item says not to guess another tag. |
| 234 | watching | `scripts/enforcement/adapters/claude_context_hook.py:178`, `record_compaction`, appends the `compacted` receipt. Only its head was read. Idle compaction is off on the owner's machine (item 234). |
| 245 | blocked | `scripts/enforcement/adapters/wiki_reminder_hook.py:57-66`: "{changed} file(s) changed since the last ingest ({short})", and it names `/wiki-ingest` or `/wiki-self-update` only. |
| 206 | blocked | `docs/dev/record-errata.md` exists (built 2026-12-14). `scripts/doc_registry.py:31-62`: `is_record` is true for `docs/dev/work/`, `docs/dev/diagnosis/`, `docs/dev/handoffs/`, `docs/dev/ledger/` and `CHANGELOG*.md`, among others. **See the risk under unit 8.** |
| 77 | watching | `tests/ux/stubs.py:488` is `install_llm_stubs`; `tests/test_ux_stub_coverage.py` (122 lines) checks the blueprint client list only. Item 77's text past its first section was not re-read. |
| exit 4 | — | `docs/dev/maintainer-lane.md:79` (step 4) and its verbatim copy `docs/dev/AGENT_HANDOFF_TEMPLATE.md:375-380` list exits 0, 3, 1, 8 and 2. The template is a gated surface (`scripts/enforcement/blast_radius.py:117`). |

## Limits for every unit of this run

The run's plan binds every unit. In short, and never looser than the plan:

- No paid call. No prompt or model-pin change, schema migration, tag, release workflow or Dependabot merge. **No edit
  to the plan gate.** Escape hatches (`CLAUDE_ALLOW_MAIN_EDITS`, `CLAUDE_CONFIRM_MERGE`) are the owner's, never used on
  the session's own initiative. A hand-made marker file is never made.
- Records are not rewritten; a correction goes in `docs/dev/record-errata.md`.
- **Test red first.** Every guard fix starts with a test that fails without it, and the entry quotes its failure line.
  A unit that cannot show red first stops and reports.
- **A guard edit is a shared-contract edit** where the file is a gated surface
  (`scripts/enforcement/blast_radius.py`): the dossier `docs/dev/blast-radius/<branch-slug>.md` names the surface
  under `## Consumers` before the edit (charter C-10).
- **Test a guard on a throwaway repository before the live tree**, as `reference-hook-manual-testing` records, and read
  the hook receipts, not the exit code alone.
- `done` needs `python -m scripts.gate --fast`; `gated` the full gate; run `python -m ruff` and `python -m mypy .` on what
  you touch. The entry is committed before the gate. Free memory is recorded at every gate start.
- **The interim hook-refusal rule** (item 247; **unenforced**): a hook refusal stops the unit, unless the refusal's own
  message names the way through and that way is (a) a file write the hook itself accepts, (b) a re-run of the same call
  (the item-87 pause), or (c) a different tool the message names. Then the unit takes that way, and its entry records the
  hook, its message and what it did. Any other refusal stops the unit, including any escape-hatch variable, any
  hand-made marker file and any edit to a guard or the plan gate. **Editing a guard is the run's work and is not a
  bypass;** a refusal by the guard being edited is the exception that matters, and it stops the unit.
- **Two failed attempts at one obstacle:** stop and report.

## Units

Queue order. The owner is present for every unit and answers after each one. A unit that does not start in the session
stays `pending` and the next sitting re-queues it.

### 1. dispatch227 — one guard's error must not disable the rest

The owner's picks: `a1-227` "Isolate and block on error"; `a2-227` "Block on error, with the message and the
malformed-input tests".

1. Re-check the claim on both dispatchers, `bash_dispatcher.py` and `claude_dispatcher.py` (the evidence table says
   both have the shape). Quote the code in the entry.
2. A test first, red: a guard that raises must not skip the others and must not leave the call allowed. Then make each
   guard's run isolated, and turn an exception into a **block** with a message that names the guard and the exception
   class (not its text if that could carry a secret).
3. A malformed-input test for **every** guard in each dispatcher: an empty payload, a missing key, a wrong type, a
   non-string command. Decide, per guard, which of these is a block and which is an allow, from what the guard
   documents, and say so in the test.
4. Check the hook receipts of a blocked-on-error case on a throwaway repository, and that exit code 2 is what a
   PreToolUse hook needs to block (`hook.py:51-59` returns 1 for a misconfigured hook on purpose; do not change that).

Risk to state: block-on-error makes a guard bug stop all Bash or all edits until fixed. That is the owner's pick; the
unit adds the named message so the cause is readable, and keeps the repair path one step: the message says which guard.

### 2. heredoc229 — three unprobed split forms, and the seventh over-block

1. Probe first, on a throwaway repository, the forms the item names: a `$(` split across lines, a newline inside quotes,
   `<<-` with tabs, a heredoc the guard does not recognise, and the `git -C $DIR` row. Record each as allow or block,
   against what it ought to be. **A form that gets through is a guard fix; a form that blocks a harmless command is an
   over-block.**
2. The **seventh over-block**: text fed to `cat` by a heredoc is judged like one fed to a shell; a `cd` on any line
   before a `git merge` line blocks it, even in prose (`limits.md:43-60`). **The owner's rule for this run:** fix it only
   if the probe shows every true positive still blocks and no split form newly passes; otherwise accept it as a limit
   and document it in `docs/dev/tooling.md`, "What `block-merge-to-main` refuses that is harmless" (`:97`), beside the
   sixth. The entry says which, and why.
3. Tests first, red, for every fix. The guard is a gated surface only if the registry names it; check
   `blast_radius.py` first.

### 3. quote53 — a heredoc body with prose quotes blocks a commit

Item 53. **Reproduce first** on a throwaway repository: `git commit -m "$(cat <<'EOF' ... EOF)"` with an apostrophe or a
quote in the body. If it does not reproduce at `5a94ce36`, say so, and close the item only with the passing probe and the
commit that stopped it as `verified_by`. If it does, the fix is a red test on the exact observed shape, then the
splitter or the guard (`shell_split.py` is shared; enumerate its consumers first).

### 4. commit226 — a renamed-and-edited file, and `git -C <dir> commit`

Item 226. Two defects: `staged_files` drops a file staged as `R` (rename plus edit) under its `ACM` filter, so five
guards never see it; and `ruff-changed`'s commit pattern is narrower than `block-personal-detail`'s. Re-run the rename
reproduction first. Tests first, red, each. `staged_files` has five callers (`block_secrets.py:88`,
`route_security_lint.py:89`, `ruff_changed.py:84,93`, `validate_context.py:75`): re-derive the list, do not trust it.

### 5. witness169 — other non-human prompt shapes arm the pause

Item 169. **Instrument before fixing** (charter C-7): re-enable the witness trace the item names (`git show d3e5296`) in a
session that receives a scheduled wake-up, a cron firing and, if one can be had, a usage-limit resume, and read what the
hook payload carries. **Do not guess a tag.** A fix only for a shape the trace shows carries a distinguishing marker;
the others stay documented as unobserved. This unit may end with the trace and no fix, and say so.

### 6. precompact234 — a PreCompact row lands in a tree on another branch

Item 234. Read `record_compaction` in full and how the hook finds the ledger and branch. The question to answer before
any change: can the row be written where the session's own work is, not in whatever tree the session shares? A test first,
red, if so. If the fix would need a design the owner has not made (for example writing outside the tree), the unit stops
and puts the options to the owner.

### 7. wiki245 — the wiki reminder says "changed", and omits the scoped pass

Item 245. A test on the reminder's text first (it says "un-inspected" and names `python scripts/wiki_freshness.py record`),
then the wording, reusing `CLEAR_HINT` from `scripts/wiki_freshness.py` as the merge guard and the CLI now do. Keep the
`_TYPED_FIGURES` pattern in `wiki_freshness.py` that refuses a pasted old-shape nudge. Status: `blocked` until this unit
starts; back to `blocked` or closed before unit 8.

### 8. record206 — the guard on record paths

The owner's pick: `a1-206` "A guard on record paths". The errata file (`docs/dev/record-errata.md`) already exists.
Item 206 lists a second check, that each errata row's quoted words still occur at the record, that **nobody picked**; it
stays out unless the owner says otherwise at the unit.

**Risk, found while writing this brief, and the first thing the unit settles with the owner:** `scripts/doc_registry.py`'s
`is_record` is true for `docs/dev/work/` (every work item and the board), `docs/dev/diagnosis/` (every unit's entry),
`docs/dev/handoffs/`, `docs/dev/ledger/` and `CHANGELOG*.md`. **Every branch edits several of those**: item Updates,
the board, a unit's entry, the handoff, the CHANGELOG's unreleased section. A guard that refuses any edit to an
`is_record` path would block routine work. Item 206's own note says a record still being written on its own unmerged
branch must be exempt.

Proposal for the unit to put to the owner before any code (not decided): refuse an edit to a record path only when the
file already exists on `main` **and** the edit changes lines that are not appended at the end or inside an `## Updates`
section; and name which classes are frozen (a released CHANGELOG entry, a merged handoff) and which are living
(`docs/dev/work/items/*`, `BOARD.md`). Whether a guard can tell these apart reliably is the open question; **if it
cannot, say so and stop**, and the owner chooses between a narrower guard and none. Tests first, red, with the exemption
cases. The guard needs a dossier (the dispatcher and its guard list are shared), and a malformed-input test like unit 1's.

### 9. stub77 — a fail-closed stub guard for browser tests

Item 77, in the program doc's A2 row ("77's stub guard for browser tests"). A test or check that fails when a UX test
which can reach an LLM route does not call `install_llm_stubs` (`tests/ux/stubs.py:488`), fail-closed on a test it cannot
classify. Read item 77's whole text first (this brief read its head only). A test-side guard, not a hook, so this is the
one unit that could go unattended later; here it runs with the rest.

### 10. exit4docs — `ci_wait`'s exit 4 in the close-out steps

Approved by the owner on 2026-12-21 (handoff part 1, line 2, of `docs/dev/handoffs/run-loop-2026-12-19.md`; item 224).
`scripts/ci_wait.py` returns exit 4 (`EXIT_BASE_NOT_MAIN`) for a pull request whose base is not `main`.

1. **Dossier first:** `docs/dev/blast-radius/<branch-slug>.md` with a `## Consumers` section naming
   `docs/dev/AGENT_HANDOFF_TEMPLATE.md` (gated), and the consumers of that text: `maintainer-lane.md:79`,
   `tests/test_close_out_copies_in_step.py`, every handoff generated from the template.
2. Add exit 4 to step 4's list in both copies, **identical**, with the words the code uses. Keep
   `tests/test_close_out_copies_in_step.py` green. Records (past handoffs) are not edited.
3. Item 224 gets an Updates entry; it stays open for the owner's half (stacked-PR triggers, the #270 case).

### 11. closeout — the handoff, the full gate, the pull request

As run `loop-2026-12-19`'s close-out: CHANGELOG, a scoped wiki pass for the wiki-relevant files the run changed (decide
with `scripts/wiki_relevance.py`, not by eye), the run record, the handoff from the template, the full gate, push, the
pull request and `ci_wait` to exit 0. **Never a merge**: the owner merges. Carry:
the owner's list from the handoff of `docs/run-a2-brief`, item 247, and what each guard unit found that it did not fix.

## What is not in A2

Run A3's items (50 and line 45, 52, line 44's stamp check, line 58's warning, 178's cite check); everything from run K1 on;
the 38 un-inspected wiki files beyond what this run touches (run M does the full pass); the pointer for this run's own
handoff and the pruning of `chore/run-loop-2026-12-19` (the owner's tree still has it checked out).

## The monitor

Only meaningful if a unit is later queued unattended. The setup and prompt are in
[`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only status report every 30 minutes". Replace
`<run>` with `a2-guards` everywhere; it assumes the branch `chore/run-a2-guards`. Close the previous run's monitor
session first.

## What the sitting still needs from the owner

- Whether the answers above hold as written, and the plan's stop rules naming their harm and whether it can happen here
  (the six questions in `unattended-runs.md`, "The sitting").
- Unit 8's scope (which record classes are frozen, which living), before any code.
- The three picks with no mapping in the program doc (`a1-later`, `a1-small`, `a1-effort`); none blocks this run.
- Unit 6, if it needs a design the owner has not made.
