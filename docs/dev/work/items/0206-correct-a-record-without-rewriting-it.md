```toml
schema = 1
id = 206
kind = "item"
title = "There is no way to correct a record without rewriting it"
status = "watching"
decision_owner = "user"
branches = ["chore/board-picks-2026-12", "chore/run-a2-guards"]
refs = [
  "docs/dev/docs-ia-design.md",
  "docs/dev/moved-paths.json",
  "docs/dev/work/items/0129-personal-framing-in-frozen-records.md",
]
summary = "Records are never rewritten, yet item 129 needed a correction and got a one-time edit. Owner wants a standing way."
```

Filed on 2026-12-11 at the owner's direction: "we should note this in the git record that we changed this before
release but should have a way of addressing this in the future."

**The problem.** `docs/dev/docs-ia-design.md` §3 rule 1 says "Records are never rewritten" and has no exception
clause. Item 129 found two records carrying wording the owner wanted gone. The only choices were to leave it or to
break the rule. The owner chose a one-time edit because the project is pre-release (commit `b0ad4384`), and asked
whether a correction could be carried without losing the original. Today it cannot.

**What the repo already does in two neighbouring cases** (both read on this branch)

- **A side file the checker reads.** §3 rule 3 of the same design keeps record links unedited and resolves a moved
  target through `docs/dev/moved-paths.json`. The record stays byte-identical; the correction lives beside it.
- **A dated erratum in place.** `docs/dev/RELEASE_ARC.md` carries "*[Erratum 2026-10-18: ...]*" after a sentence that
  was found false, and leaves the sentence. `RELEASE_ARC.md` is a live doc, not a record, so this is a pattern, not a
  precedent for records.

**Candidates, none designed or chosen**

| Option | Gain | Risk |
|---|---|---|
| A. An errata side file: record path, line, what is wrong, dated reason | Records stay byte-identical; one place lists every known correction | A reader of the record alone never sees it unless something surfaces it |
| B. A doc lint that bans named terms in live docs, with listed exceptions for records | Fails closed if the wording comes back; the exceptions list is the machine-readable "known" | Covers wording only, not a false statement of fact |
| C. An appended erratum block allowed in a record | The correction travels with the record | It is a rewrite of the file, so the rule needs an exception clause and a way to tell an erratum from an edit |
| D. Leave the rule absolute, decide each case | No new machinery | The next case is decided the way this one was |

**Not verified:** whether `scripts/doc_lints.py` can take a banned-term rule without new machinery (it has reviewed
exceptions with reason text, by an agent's report); how many records would need an entry today.

## Updates

### 2026-12-11 -- filed on `chore/board-picks-2026-12`

### 2026-12-12 -- a second exception: the account-path scrub rewrote eight records (`docs/next-run-handoff`)

The scrub on `feat/personal-detail-check` (commit `f1fdfa42`, PR #252) replaced the local account name with the
placeholder `<acct>` in every tracked file the item 213 check listed. Eight of those files are records under
`docs/dev/docs-ia-design.md` section 3 rule 1:

- `docs/dev/diagnosis/console-smoke-cost-copy.md`
- `docs/dev/diagnosis/eval-results-test-leak.md`
- `docs/dev/diagnosis/plan-approval-marker-pr-merge.md`
- `docs/dev/diagnosis/python-direct-hooks-plan-gate.md`
- `docs/dev/diagnosis/skill-line-parenthetical-split.md`
- `docs/dev/diagnosis/unattended-run-2026-12-09/s3-implementer.md`
- `docs/dev/diagnosis/unattended-run-2026-12-09/s4-implementer.md`
- one released entry in `CHANGELOG.md`

**It was done without knowing the rule.** The handoffs carried the rule as one line, "Do not edit another record",
with no statement of what a record is. The session that ran the scrub did not know what the line referred to, said so
in its handoff, and exempted only the four handoffs whose text the provenance ledger fingerprints. The plan the owner
approved for that branch named handoffs and ledger files as the records to leave alone, and no others.

**The owner's decision (question dialog, 2026-12-12): "Keep, record on item 206 (Recommended)".** The eight edits
stay. Putting the text back would put the account path back at the tip, where the item 213 check now fails the gate.
The four handoffs stay as committed, on the owner's word the same day: "we keep the handoffs for provenance and
informing future agents if necessary".

**What this adds to the question above.**

- The item 213 check (`scripts/enforcement/personal_detail.py`) is a lint of option B's kind for one class of text.
  Its `EXEMPT_PATHS` table, each entry with a reason, is the machine-readable list of records known to hold that text.
- Two cases have now been decided by hand (item 129's wording, this scrub), which is option D in practice.
- The one-line form of the rule failed: an agent that could not tell what a record was broke it. The handoff written
  on this branch states the rule with the list of record kinds. That is prose, and it is **unenforced**: nothing
  refuses an edit to a record.

**Not verified:** whether any of the eight files is read by a check that compares its text to a stored value. The gate
and CI passed on the scrubbed tree.

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:16 UTC: "An errata file beside the records". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. The errata file is not designed or built in this session.

### 2026-12-14 -- the errata file, built (`chore/run-picks-2026-12-14`)

The owner's pick of 2026-12-13 ("An errata file beside the records"), option A above, carried into this run's plan.

- **The file:** `docs/dev/record-errata.md`. One row per correction: the record's path and line with a few quoted
  words, what is wrong, the correction with a cited source, and who found it. The record stays byte-identical.
- **The rule's home:** `docs/dev/docs-ia-design.md` §3 rule 1 now says a record found to be wrong is corrected there.
- **First entries:** the two rewrites made before the file existed (`b0ad4384`, item 129; `f1fdfa42`, the eight
  records above), listed so they are found from one place. No erratum row yet: no record is known to be wrong today.
- **A record still being written** on an unmerged branch is corrected in place and says so; the run log of
  2026-12-14 is the case that prompted the line.

**Left open on this item:** the file is **unenforced** (charter C-11). Two checks would make it bind, neither built:
a guard that refuses an edit to a record path (the record classes already exist as data,
`scripts/doc_registry.py:is_record`; it needs an exemption for a record still being written on its own branch), and a check that each errata row's quoted words still occur at the named record.
Status stays `open`, `decision_owner` stays `user`: which check, if any, is the owner's call.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "the owner's pick of the two checks, or none"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:61`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)". Unenforced until then (C-11), as the item says.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-206` (round 1, "The owner's picks, 2026-12-18"): "A guard on record paths" (rec.).
- **Run:** A2 ("206's guard on record paths"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-22 -- the guard built, the unit stopped for the owner (run `a2-guards`, unit `record206`)

**The sitting's answers (2026-12-21, quoted in the run's plan).** Scope: "Handoffs, ledger, released CHANGELOG (Recommended)". Form: "Both". The quote check: the owner asked "do we watch this until theres data?" and picked "Watch plus a tripwire test (Recommended)": the check that each errata row's quoted words still occur at the record is **not built**; `tests/test_record_rules.py::test_the_quote_check_tripwire` fails when the Errata table gets its first row and says to build it then.

**Built on `chore/run-a2-guards`:** one rule module (`scripts/enforcement/record_rules.py`) read by an Edit|Write guard (`block-record-rewrite`), a git pre-commit check and the gate's branch check. Frozen: a handoff once on `main`, a ledger file except by appending, a changelog's released section. A file the branch's merge-base does not hold is the branch's own. The way through is the owner's row under "Rewrites the owner approved" in `docs/dev/record-errata.md`, counted only on the branch that adds it. Every other record class stays **unenforced**, by the owner's pick.

**Not done.** A replay over 30 days of merges passes 156 of 159 changes and refuses three ledger changes that are not yet explained; the command that would have shown them was refused by `block-merge-to-main` (a false block on a read-only loop), which under the run's stop rule stops the unit for the owner. Status `open` back to `blocked` until the owner answers. Evidence, the session's four design decisions and the question: `docs/dev/diagnosis/run-a2-guards/record206.md`.

### 2026-12-23 -- the ledger rule changed by the owner; the unit finished (run `a2-guards`, unit `record206`)

The owner approved reading the three refused ledger changes ("yes, read the three ledger diffs"). In all three, no row was changed or removed: `compacted` rows had landed, in time order, between rows `main` already held. The owner then approved the rule change ("yes, change the ledger rule and resume unit 8"): **a ledger file only gains rows; every row `main` holds stays, unchanged and in order.** The 30-day replay now passes 159 of 159 changes.

Fixed in the same pass, each shown failing first: letter case on Windows (a respelled folder or file name), text above the changelog's released section that hides or shadows it, and git reads that failed open. Mutation check 16 of 16. `f1fdfa42`'s changelog edit turned out to be in the unreleased section, so the rule never treated it as a released rewrite.

**For the owner:** this item's status (set back to `blocked` on that call, as the run's plan requires before the next unit); and the session's design calls, listed in `docs/dev/diagnosis/run-a2-guards/record206.md`. The quote check stays unbuilt and watched.

### 2026-12-23 -- status `watching`, by the owner (run `a2-guards`, close-out)

the owner, question dialog, 2026-12-23: "Watching (Recommended)". The record guard is built and done (`block-record-rewrite`, the pre-commit check, the gate's branch check). What this item now watches is the quote check: unbuilt by the owner's pick of 2026-12-21, with `tests/test_record_rules.py::test_the_quote_check_tripwire` failing on the first erratum row. The session's design calls in unit `record206` stand unless the owner overrules them; they are listed in the run's handoff.

### 2026-12-23 -- two open notes from the A2 handoff kept here (run `a3-commit-gate`, close-out)

Both are from that handoff's own block, which the next handoff does not copy forward. How the mid-file ledger rows get where
they are (the hook's ordering, or a branch that took `main` in) was not traced. The guard had six weaknesses found by two
automated reviews, all fixed, and that handoff recorded no human review of it. No status change.

### 2026-12-28 -- the quote check built (run `d1-correctness`, unit `copy`)

Item 177's point 13 needed the first two erratum rows, and the tripwire test asks for the check at that point. It is built in
`tests/test_record_rules.py` (`test_every_erratum_row_still_quotes_its_record`, `test_the_quote_check`) in the tripwire's
place. I know of nothing left for this item to watch; the status is the owner's and is unchanged.
