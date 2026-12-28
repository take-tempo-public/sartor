# Record errata

> **Purpose:** the one list of known corrections to records. A record is never rewritten
> ([`docs-ia-design.md`](docs-ia-design.md) §3 rule 1); when one is found to be wrong, the
> correction goes here, and the record stays as it was written.
> **Audience:** `dev` — anyone, agent or human, who finds a false statement in a handoff, a
> diagnosis, a run log, a ledger, a review record, an archived doc or a released CHANGELOG entry,
> and anyone reading one of those before relying on it.
> **Authoritative for:** which records carry a known error, and what the correction is. Not for
> the definition of a record, which is [`docs-ia-design.md`](docs-ia-design.md) §3 rule 1.

## How to add an erratum

1. Leave the record alone. Add one row to the table below, newest last.
2. **Where:** the path and line as of the record's commit, and a few quoted words, so the spot can
   be found if lines move.
3. **What is wrong** and **Correction:** one sentence each. Cite what shows the correction (a
   path and line, a commit, a run id), the way a `## Observed` bullet would.
4. **Found by:** the branch, and the item if there is one.

A record still being written on an unmerged branch is not yet a record: correct it in place, and
say so in the record itself. That is what happened to the run log of 2026-12-14, whose compaction
entry was corrected on `fix/handle-strip` before any of the run's branches merged.

**Enforced for three kinds of record** (item 206, 2026-12-22): a handoff once it is on `main`,
a ledger file except by adding rows, and a changelog's released section. The
`block-record-rewrite` guard refuses an Edit or Write that would rewrite one, the git
`pre-commit` hook refuses a commit that would, and the gate checks the branch's commits, so a
rewrite by any tool fails before a merge. The rules are in
[`scripts/enforcement/record_rules.py`](../../scripts/enforcement/record_rules.py).

**Unenforced** (charter C-11): every other kind of record (a diagnosis, a run log, a review
record, an archived doc, a work item), by the owner's pick, since those are edited on most
branches.

**Checked since the first erratum row** (item 206, 2026-12-28): the words a row quotes must
still occur in the record it names, so **Where** needs the path in backticks and at least one
passage in double quotes (`tests/test_record_rules.py`). It shows that the quoted words are
still there, not that the rest of the record is unchanged.

## Rewrites the owner approved

The way through the enforcement above, and it is the owner's. A row here lifts the refusal
for the record it names, on the branch that adds the row and on no later branch. **A session
never adds a row on its own initiative:** the Decision cell quotes the owner's words and says
where they were given. Nothing can tell an owner's row from a typed one (a stated limit), so
the gate's record check lists every row a branch used.

Columns: the date, the record's path in backticks, why it must be rewritten and not corrected
by an erratum, and the owner's decision.

| Date | Record | Reason | Decision |
| --- | --- | --- | --- |

## Rewritten before this list existed

Two corrections were made by rewriting records, each by the owner's decision, before this file
existed. They are listed so the rewrites are found from one place. The original text is in each
commit's parent.

| Date | Commit | Records | What changed | Decision |
| --- | --- | --- | --- | --- |
| 2026-12-11 | `b0ad4384` | `docs/dev/archive/app-blueprints-design.md:41`, `docs/dev/perf/R1_PHASE2_RESULTS.md:3` | The phrase "portfolio-grade" removed (item 129) | Owner, chat, 2026-12-11: "we'll edit the lines as we are pre-release" |
| 2026-12-12 | `f1fdfa42` | Eight records listed on item 206 (seven diagnosis files and one released CHANGELOG entry) | The local account name replaced with `<acct>` (item 213) | Owner, question dialog, 2026-12-12: "Keep, record on item 206 (Recommended)" |

## Errata

| Date | Record and where | What is wrong | Correction | Found by |
| --- | --- | --- | --- | --- |
| 2026-12-28 | `docs/dev/handoffs/diagnostics-run-cancel.md`:72-76, "single-threaded dev server a real second" | It says a separate cancel request could not be served while the run's stream was open, because the server is single-threaded. | `Flask.run()` serves each request on its own thread by default (`tests/test_production_server_concurrency.py`, `docs/dev/diagnosis/threaded-server-claim.md`), so a second request could have been served. | `chore/run-d1-correctness`, item 177 point 13 |
| 2026-12-28 | `docs/dev/handoffs/context-write-lost-update-gap.md`:199-203, "request genuinely cannot be serviced while an SSE" | It gives the same false reason, as the settled design direction for the cancel branch. | `Flask.run()` serves each request on its own thread by default (`tests/test_production_server_concurrency.py`, `docs/dev/diagnosis/threaded-server-claim.md`), so a second request could have been served. | `chore/run-d1-correctness`, item 177 point 13 |
