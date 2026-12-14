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

**Unenforced** (charter C-11): nothing refuses an edit to a record, and nothing checks that a
record listed here has not changed since its erratum was written. Item 206 holds the check as
the remaining work.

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
