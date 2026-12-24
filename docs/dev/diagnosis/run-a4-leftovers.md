# Run brief — a4-leftovers, run A4 of the alpha-readiness program: what run A3 left, and the K1 draft

> **Purpose:** the brief for run A4: land item 50's pull-request half, build item 52's refusal, fix three gaps a
> review found in run A3's checks, close items 246 and 250, and draft run K1 for the owner to read. One branch, one
> pull request, a close-out unit, run as an unattended loop.
> **Audience:** `dev` — the headless session that runs each unit, and the owner, who reads the result afterwards.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method, the limits and the stop rules. Each unit reads that plan, then its own section here. Units never edit this
> brief.

Run id `a4-leftovers`; its branch is `chore/run-a4-leftovers`, its units' entries are
`docs/dev/diagnosis/run-a4-leftovers/<unit>.md`. Written on 2026-12-24 as the first commit of the run branch, at
`main` `14e687c4`, after run A3 (#300) merged. The sitting was held the same day, in the main checkout.

## The owner's answers

Question dialogs, 2026-12-24, quoted in full in the run's plan, which the queue names. The ones a unit acts on:
"All in one short run first (Recommended)"; "Draft K1 for you (Recommended), Item 250 (Recommended), Item 246"; on
hook refusals, "No, keep the current rule" (only a way named in the refusal's own message); terms, "Same terms
(Recommended)"; K1's install test, "Image built locally (Recommended)".

## Not re-read at this sitting

The three review gaps below come from one read-only reviewer that ran nothing. Its line numbers are at `bf8e108a`.
Each unit checks its finding before it acts; one that does not hold is recorded and not acted on.

## Limits for every unit

- No paid call, prompt or model-pin change, migration, tag, release workflow, Dependabot merge or plan-gate edit.
  Escape hatches are the owner's. No hand-made marker file. Records are not rewritten.
- A red test first on every code change; the entry quotes its failure line.
- One blast-radius dossier for the branch: `docs/dev/blast-radius/run-a4-leftovers.md`. List a gated surface under
  `## Consumers` before editing it, and edit it with Edit or Write.
- An item goes to `open` when its unit starts, and is closed with `verified_by` or set back before the unit ends.
  Open never passes 10 (it is 9 at the start).
- Do not type `git merge`, or a push to `main`, in any command, in a throwaway clone or not.
- Build no container image on this machine.
- Units write no CHANGELOG line; their cards tell `closeout` what to write.

## Units

Queue order. Every unit is independent.

### 1. k1draft — the K1 draft, for the owner to read

Docs only. Read the program doc (`alpha-readiness-program-2026-12-17.md`, "The alpha's install method, decided
2026-12-18" and "The program as revised"), items 145, 216, 99 and 3, `Dockerfile`, `docker.yml`, `release.yml` and
`docs/user/install.md`. Rewrite the scope of items 145 and 216 around the starter (add to each; remove nothing
recorded; change no status). Write `docs/dev/diagnosis/run-k1-draft.md`: K1's units in order, what each needs from the
owner, what cannot be tested without the owner, and the open questions, each with a recommendation. It must cover: no
image is published, so the attended test uses a locally built one and the starter takes an image override;
`release.yml` publishes to PyPI on a `v*` tag under a name that is not ours, and changes only with the owner; this
laptop is short of memory and the Podman machine holds up to 2 GiB, so unattended units build no image and CI does; a
starter's download from GitHub is not proven before a publish. Also say which of run B's work does not depend on K1.

### 2. orient246 — item 246

`docs/dev/run-unit-orientation.md` §4 says "start the gate in the background" and names no method. Make it cite the one
method, read from `docs/dev/n1-baseline-pipeline.md` and what the units actually did (the A3 logs). If the two pages
truly conflict, say so in the entry and park.

### 3. ci250 — item 250

`scripts/enforcement/ci_backstop.py`: `_tracked_files` returns an empty list when `git ls-files` fails, so the secrets
scan passes over nothing. Fail the run instead.

### 4. prcheck — item 50, the pull-request half

The owner's word to take commit `12830462` (local branch `chore/run-a3-pr50-parked`) is the leftovers answer above.
Cherry-pick it and resolve against the current tree; `ci250` edits the same file. Run its tests red against the tree
without it, then green. Re-derive what every open `origin/dependabot/*` branch changes: if any path is a gated
surface, park. Read `docs/dev/diagnosis/run-a3-commit-gate/pr50.md`. Close item 50. Do not prune the parked branch.

### 5. gaps3 — three review gaps

- `scripts/enforcement/adapters/git_hook.py`, `_pre_merge_commit`: a clean merge runs it and not `pre-commit`, so
  `block_failing_work_items` is skipped. Call it there.
- `block_stale_handoff_stamp.py`: `gitutil.staged_blob_ids` returns `[]` when git fails, so the guard allows the
  commit, against its own docstring. Refuse instead. `gitutil.py` is gated: list every caller first.
- `require_evidence_before_fix.py` and `require_consumer_enumeration.py`: a dossier that is not UTF-8 raises
  `UnicodeDecodeError`. Refuse with a message that names the encoding.

### 6. gate52 — item 52's narrow fix

`scripts/gate.py` refuses before any step while `git ls-files --others --exclude-standard` lists a file, names them and
says to `git add` or ignore them; and runs `mypy --platform linux .` with its own `--cache-dir` when the host is not
Linux. A compacted session's ledger shard is such a file, and committing it is the intended answer
(`run-a3-commit-gate/gate52.md`). Item 52 gets an Updates entry and returns to `watching`.

### 7. closeout — the handoff, the full gate, the pull request

CHANGELOG, a scoped wiki pass (`scripts/wiki_relevance.py` decides), the run record
`docs/dev/diagnosis/run-a4-leftovers/closeout.md`, the handoff from the template, the full gate, push, one pull
request, `ci_wait` to exit 0. **Never a merge.** This pull request is the first live run of the pull-request check, if
`prcheck` landed: read its result. Carry the open lines of `docs/dev/handoffs/run-a3-commit-gate.md` part 1 (line 1 is
settled: #300 merged; lines 2 and 3 as far as their units did not settle them), and point the owner at the K1 draft
first.

## The monitor

[`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only status report every 30 minutes", with
`<run>` replaced by `a4-leftovers`.
