# Run brief — a3-commit-gate, run A3 of the alpha-readiness program: the commit-time check and the gate

> **Purpose:** the brief for run A3: put the evidence rule and the consumer-list rule at `pre-commit` and in the
> pull-request check, refuse a stamped handoff edited after its stamp, refuse a commit while `work_items check` fails,
> make the gate refuse untracked files and type-check for Linux, check a handoff stamp's commit, and end bare line
> cites in the wiki. One branch, one pull request, a close-out unit, run as an unattended loop.
> **Audience:** `dev` — the headless session that runs each unit, and the owner, who reads the result in the morning.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method, the limits and the stop rules. Each unit reads that plan, then its own section here.
> Units never edit this brief.

Run id `a3-commit-gate`; its branch is `chore/run-a3-commit-gate`, its units' entries are
`docs/dev/diagnosis/run-a3-commit-gate/<unit>.md`. Written on 2026-12-23 as the first commit of the run branch, at
`main` `e91b85ad`, after run A2 (`a2-guards`, #299) merged. **The sitting was held on 2026-12-23**; its answers are
quoted in the run's plan, which the queue names.

## Where every decision comes from

- **The owner's picks** are quoted from the program doc
  ([`alpha-readiness-program-2026-12-17.md`](alpha-readiness-program-2026-12-17.md)), by card id. A unit that acts on a
  pick quotes it from that doc with its card id, and never takes a pick from this brief's paraphrase. The picks that
  govern this run, all under "Round 3 picks, 2026-12-18": `a3-50-where` "Both: local hook and pull-request check";
  `a3-50-who` "Required for everyone"; `a3-45` "Commit-time check, plan-gate gap stated as a limit". Standing:
  `a1-merge` "Keep it: I merge each morning".
- **The run's row** is that doc's "The revised run sequence", row A3.
- **The owner's answers at the 2026-12-23 sitting** are in the plan's "Owner's answers", numbered 1 to 11. Three of
  them change what the row says: item 58 is a refusal, not a warning (answer 5); item 178 is a conversion to symbol
  cites, not a quoted-text check (answer 6); and three lines of the A2 handoff's owner list are in the run (answer 4).
- **The handoff lines** this run takes: lines 44 and 45 of `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 (`:114`
  and `:115`), and lines 4, 5 and 6 of `docs/dev/handoffs/run-a2-guards.md` part 1.

## Why unattended, against the page's own rule

[`../unattended-runs.md`](../unattended-runs.md), "When not to run unattended", lists "an edit to the plan gate or to a
guard that governs the run itself". Units `gate52`, `commit58`, `commit50` and `items6` edit the gate and the
`pre-commit` hook that every later commit in the run passes through. The owner chose an unattended loop with that risk
stated (answer 1), and set the rule that contains it (answer 7): those units run last, and a wrong check is reverted,
not worked around. The rule's full text is in the plan, "Method and stop rules".

## Where the run runs

In the linked worktree where the plan was approved, not in the main checkout (answer 3). The plan approval is keyed on
the project folder (`scripts/enforcement/plan_gate.py:104-116`) and `scripts/run_loop.py:124-126` reads it for the
folder the loop starts in. Two stated limits: no loop has run in a linked worktree before, and an approval there gets
no branch stamp and does not retire on merge (item 248).

## Evidence: what was re-read on 2026-12-23, and what was not

Re-read at `main` `e91b85ad`. **Everything not listed is still the item's own text or the program doc's reading**, and
the unit that acts on it checks it first. A finding that does not hold is not acted on: the unit says so in its entry
and moves on.

| Subject | Re-read |
|---|---|
| Item 50 | `scripts/enforcement/adapters/git_hook.py:51-60`: `_pre_commit` runs seven checks; `require_evidence_before_fix` and `require_consumer_enumeration` are not among them. Each has `decide(file_path, env)` (`require_evidence_before_fix.py:124`, `require_consumer_enumeration.py:165`), and each reads the branch itself. |
| The pull-request check | `scripts/enforcement/ci_backstop.py` has `_tracked_files` and `main` only. CI's `quality` job runs it (`.github/workflows/ci.yml:66`) on a checkout with `fetch-depth: 0` (`:43`). |
| `CONTRIBUTING.md` | `:115` says "The six portable guards" and names six; the adapter routes eight modules. |
| Item 52 | `scripts/gate.py:101` is the one `mypy .` step. `:414-420` reads `git ls-files --others --exclude-standard` for the result digest and refuses nothing. `:388-406` is the hooksPath preflight. |
| Line 44, item 58 | `scripts/verify_doc_template.py`: `stamp_commit` (`:368`) reads the stamp's `commit=`; `latest_generated_fingerprint` (`:452`) and `fingerprint` (`:236`) exist. **Not read:** `docs/dev/prov/SPEC.md` §1, which defines what `commit=` means. |
| Item 178 | `scripts/wiki_cites.py:63-69`: `ALLOWED_LINE_CITES` holds five pages with 2, 3, 7, 1 and 2, **which sums to 15, not the 17 the item records** (it lists 8 and 2 for two of them). The unit counts from the code. |
| Line 4 | `docs/governance/enforcement.md:146-150` is the adapter table. The handoff's line numbers (`:148`, `:268`, `:179-181`, `CLAUDE.md:204`) were not each re-read. |
| Line 5 | `scripts/enforcement/__init__.py` is 1,315 bytes; the path classifier does not gate it. Whether it holds code was not read. |
| Gated surfaces | By `scripts/enforcement/blast_radius.py`'s classifier, of the files this run expects to edit: `scripts/enforcement/blast_radius.py`, `scripts/enforcement/gitutil.py`, `docs/dev/prov/SPEC.md` and `docs/wiki/SCHEMA.md` are gated. `scripts/gate.py`, `scripts/verify_doc_template.py`, `git_hook.py`, `ci_backstop.py`, `scripts/wiki_cites.py` and `scripts/work_items.py` are not. The guard decides at the edit, not this table. |
| Dependabot | The 24 `origin/dependabot/*` branches change workflow files, `Dockerfile`, `pyproject.toml`, `docs-site/package.json` and `docs-site/package-lock.json`. None of those is a gated surface today. |

## Limits for every unit of this run

The run's plan binds every unit. In short, and never looser than the plan:

- No paid call. No prompt or model-pin change, schema migration, tag, release workflow or Dependabot merge. **No edit
  to the plan gate.** Escape hatches (`CLAUDE_ALLOW_MAIN_EDITS`, `CLAUDE_CONFIRM_MERGE`) are the owner's, never used on
  the session's own initiative. A hand-made marker file is never made.
- Records are not rewritten; a correction goes in `docs/dev/record-errata.md`.
- **Test red first.** Every code change starts with a test that fails without it, and the entry quotes its failure
  line. The new test is run against the committed code, and its failing lines read, before the fix is credited.
- **A new check is proven on a throwaway repository before the live tree**, and the hook receipts are read, not the
  exit code alone.
- **One blast-radius dossier for the branch:** `docs/dev/blast-radius/chore-run-a3-commit-gate.md`. A unit that edits
  a gated surface adds that surface under `## Consumers` first, and edits the surface with Edit or Write, never
  through the shell.
- **Status:** an item goes to `open` when its unit starts and is closed with its `verified_by` artifact, or set back
  with the reason, before the unit ends. Open never passes 10 (it is 9 at the start).
- `done` needs `python -m scripts.gate --fast`; `closeout` needs the full gate. The entry is committed before the
  gate. Free memory is recorded at every gate start.
- Only `closeout` writes the CHANGELOG, pushes, opens the pull request and waits for green. **Never a merge.**
- The hook-refusal rule, the rule for a fault in a check this run adds, the memory stop and the other stop rules are
  the plan's "Method and stop rules".

## Units

Queue order. Every unit is independent (`after: []`) except `pr50`, which follows `commit50`. A unit that does not
start stays `pending` and the next sitting re-queues it.

### 1. cites178 — no bare line cite in the wiki

Item 178; answer 6. Count the bare line cites from `ALLOWED_LINE_CITES` and from the check's own output. For each, read
the cited lines and the claim beside it, and replace the line cite with a symbol cite that the file contains (rule E3
then checks it). A cite whose claim no longer holds anywhere in the source is not re-anchored: it goes to the owner in
the entry, and the page keeps its allowance entry for that cite alone. A test first, red: a page with a bare line cite
fails with no allowance. Then empty `ALLOWED_LINE_CITES` as far as the conversions reach, and keep the ratchet's
behaviour for anything left. `docs/wiki/SCHEMA.md` is gated; edit it only if its wording still permits a new line cite,
dossier first. Each changed page gets a `wiki-grounding-auditor` pass by a subagent, briefed with the symbols, and the
entry records each verdict. Do not advance the wiki checkpoint.

### 2. stamp44 — `--event generated` checks the stamp's commit

Line 44. Read `docs/dev/prov/SPEC.md` §1 first and quote what it says `commit=` means. The check follows that meaning.
If the SPEC is silent, the stamp's commit must resolve and be `HEAD` or an ancestor of it, which cannot refuse an
honest handoff; a stamp that fails gives a `failed` event. Tests first, red: a stamp naming a commit that does not
exist, and one naming a commit on another line of history. `--event consumed` is not changed. The SPEC is gated; edit
it only if its text must change, dossier first. The stamp carries eight characters and an ambiguous one already blocks
(item 58, Updates); leave that.

### 3. govtext — the stale governance text, and one registry entry

Lines 4 and 5 of the A2 handoff. Re-derive every count and list from the code, not from the handoff's line numbers:
the guards the Bash and Edit|Write dispatchers run, and the modules `git_hook.py` routes. Correct `CLAUDE.md` and
`docs/governance/enforcement.md` where they are behind (`block-record-rewrite` is the known one). Correct the
hand-back description against what was observed (`docs/dev/diagnosis/run-a2-guards/witness169.md`), quoting it.
Then read `scripts/enforcement/__init__.py`: if it holds no code, record it in the registry as acknowledged and not
gated, with that reason, and keep `tests/test_blast_radius_classification.py` green; if it holds code, park with what
it holds. The registry is gated: dossier first. The later units add checks; each of them updates the counts for what
it adds.

### 4. gate52 — the gate refuses untracked files and type-checks for Linux

Item 52's narrow fix (the program doc, line 75). **Measure first:** list `git ls-files --others --exclude-standard` on
a fresh tree, after a hook has run, and after a fast gate. If the run's own machinery leaves a file there, park with
the list. Otherwise, tests first, red: the gate refuses before any step when that list is not empty, names the files
and says `git add` or ignore them; and it runs `python -m mypy --platform linux .` as a step when the host is not
Linux. Record the seconds the second pass adds. Item 52 gets an Updates entry and goes back to `watching`: the
handoff-commit-after-the-gate half is the owner's.

### 5. commit58 — a handoff edited after its stamp is refused at commit

Item 58; answer 5. A `pre-commit` check: a staged `docs/dev/handoffs/*.md` whose fingerprint differs from its latest
`generated` ledger row, or that has no such row, is refused. Read the staged handoff and the staged ledger, as
`block-personal-detail` reads staged files, and reuse `fingerprint` and `latest_generated_fingerprint` from
`scripts/verify_doc_template.py`; do not restate them. The message names the one command that clears it. A handoff
already on `main` is `block-record-rewrite`'s business; say how the two meet. Tests first, red, with the honest case
(stamp, then commit handoff and ledger together) passing. The roster and coverage tests name every guard: update them
in the same commit.

### 6. commit50 — the two rules at `pre-commit`

Item 50 and line 45, the local half. A `git_precommit_check` in each of `require_evidence_before_fix.py` and
`require_consumer_enumeration.py` that loops the staged paths through the module's own `decide`, so no rule is
restated; then both in `git_hook.py`'s `_pre_commit`. `tests/test_enforcement_coverage.py` and
`docs/governance/enforcement.md` §"Enforcement reach" pin the present gap, so both change in the same commit, and one
paragraph of `CONTRIBUTING.md` (`:115`). Write the limits into `enforcement.md` as the program doc states them
("The commit-time check as proposed", its last bullet). Line 45's answer is this check: a shell write to a tracked
file is seen when it is staged. Before the live tree, on a throwaway repository: a `fix/` branch with no dossier is
refused; a gated surface with no `## Consumers` entry is refused; this run's own branch and dossier pass.

### 7. pr50 — the two rules in the pull-request check (after `commit50`)

Item 50, the other half; answer 10. **First** re-derive what every open `origin/dependabot/*` branch changes
(`git diff --name-only origin/main...<branch>`). If any path is a gated surface, park with the list and wire nothing
in. Otherwise extend `scripts/enforcement/ci_backstop.py` to judge the pull request's changed files against its head
branch name, with the same `decide` functions, inside the existing `quality` job; touch `ci.yml` only if the step
needs the branch name or the base passed in. No exemption by branch name. A run with no pull request (a push to
`main`) is judged how the unit finds safest and says. This run's own pull request is the first live run of the check,
and it must pass on the run's own dossier; `closeout` reads that result. Item 50 closes here, on both halves.

### 8. items6 — a commit is refused while `work_items check` fails

Line 6. A `pre-commit` check: when a file under `docs/dev/work/` is staged, run the check `scripts/work_items.py`
already has and refuse the commit on a failure, with its output. It judges the working tree, not the index; say so as
a limit. Record what one run costs, and run it only when a work file is staged. Tests first, red. The class it closes
is the commit `d6f52542` (the A2 handoff, "Recurrences", first bullet).

### 9. closeout — the handoff, the full gate, the pull request

As run `a2-guards`'s close-out: the CHANGELOG, a scoped wiki pass for the wiki-relevant files the run changed (decide
with `scripts/wiki_relevance.py`, not by eye), the run record `docs/dev/diagnosis/run-a3-commit-gate/closeout.md`, the
handoff from the template, the full gate, push, the pull request and `ci_wait` to exit 0. **Never a merge.** Carry:
part 1 lines 2, 3 and 7 to 28 of `docs/dev/handoffs/run-a2-guards.md`; lines 4, 5 and 6 only as far as their unit did
not settle them; item 248's limit as it applied to this run; any check this run added and then reverted, first.

## What is not in A3

Runs K1 to M and K2. Item 52's other mechanisms (a push guard, a second gate for the handoff commit). Item 248 and any
plan-gate change. Item 224's workflow half. The un-inspected wiki files beyond what this run touches (run M does the
full pass). The pointer for this run's own handoff and the prune of its branch, which follow the owner's merge.

## The monitor

The setup and prompt are in [`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only status report
every 30 minutes". That prompt assumes the run is in the main checkout and the monitor in the `sartor-monitor`
worktree. For this run both move, so change the prompt in this order before pasting it:

1. the monitor's own worktree, `C:/Dev/sartor-monitor`, becomes `C:/Dev/sartor-monitor2`;
2. every `/c/Dev/sartor/` and every `-C /c/Dev/sartor`, and "the run itself is in C:/Dev/sartor", become the
   `sartor-monitor` worktree;
3. `<run>` becomes `a3-commit-gate` everywhere. The branch it then names, `chore/run-a3-commit-gate`, is the run's.

Close the previous run's monitor session first, and every other session in the run's worktree.
