# Proposal — a shorter carried ledger in the handoff (a draft change to charter W-1.4)

> **Purpose:** the draft, for the owner, of a change to how a handoff carries open observations.
> **Adopted 2026-12-15** on `chore/handoff-ledger-shrink`. The owner's answers: "Rule + owner list
> now (Recommended)" (the migration is split; see
> [`handoff-ledger-shrink-migration.md`](handoff-ledger-shrink-migration.md)), and "Yes, 150 lines
> (Recommended)" (the size check and its limit). The text below is the proposal as drafted.
> **Audience:** `dev` — the owner, who decided it, and the sessions that build it.
> **Authoritative for:** nothing. Charter W-1.4, as amended, governs.

Drafted on 2026-12-14 on the owner's answer "Draft a ledger-shrink amendment".

## Observed

- `docs/dev/handoffs/later-run-picks.md` is 1,385 lines. Lines 161 to 1158 are blocks carried by
  byte copy from earlier handoffs: 998 lines, 72% of the file.
- Its own text says which of them were checked: "Everything after them is carried by byte copy
  from the previous handoff" (line 122), and the carried headings say "this session re-verified
  none of it".
- The session that wrote it read part of the handoff before it: "lines 1 to 364 and 1105 to
  1334" (line 153). The plan it ran on told it to read narrowly.
- The same file names the board as the home of the open set: "The authoritative home is
  `docs/dev/work/BOARD.md`" (line 111).

## Why it is this size

Charter W-1.4 says every handoff "renders the full still-open subset, not just the authoring
session's own additions". The carried blocks are that rule being followed. Each session adds two
blocks and removes none, because removing a line means deciding it is closed, and a session that
did not re-verify a line cannot honestly do that.

## What the rule is for, and what the copy does not give it

The rule exists so nothing falls out of attention between sessions. A byte copy keeps the text
in the file. It does not keep it in attention: the next session reads the first few hundred
lines. An open question on line 900 is carried and unseen.

## The draft change

Replace "every handoff renders the full still-open subset" in W-1.4 with three parts:

1. **Every handoff renders, in full, what awaits the owner's decision.** One list, newest
   first, each line naming the session that raised it. This is the part a person acts on.
2. **Every other open observation lives on a work item, and the handoff points at the board.**
   A "declared, not filed" line is filed on an item, or added to an existing one, in the session
   that would otherwise copy it forward a second time.
3. **The authoring session's own declared-not-filed block stays in the handoff,** as now.

## What it gains

- A handoff a session can read whole. On tonight's figures, about 390 lines in place of 1,385.
- One home for each open observation, which is what W-1.4's first sentence already asks for.
- The owner's open decisions in one list, not spread over dozens of blocks.

## What it risks

- **A one-time migration.** The carried blocks hold several hundred lines. Each has to be filed,
  matched to an item, or closed with a reason. Done carelessly, that is where things get lost.
  It needs its own run, with the count of lines in and the count of homes out reconciled.
- **More items.** The board is at 24 open against a ceiling of 10. Most carried lines would
  attach to existing items or go to `watching`, but the count will not fall.
- **A weaker record of who said what, when.** The blocks are a per-session record today. The
  old handoffs stay in git, so the record survives; it stops being repeated.

## What could enforce it

`scripts/verify_doc_template.py` already refuses a handoff without its required sections. It
could also refuse one whose carried section is longer than a set number of lines. That is a
check on size, and it cannot tell whether the right lines were kept.

## What the owner decides

- Whether to change W-1.4 at all. It is a working-model clause, so the lighter amendment rule in
  the charter applies.
- If yes: whether the migration is one run or spread over several handoffs.
- Whether the size check is wanted.
