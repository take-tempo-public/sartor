# Run loop-2026-12-19, unit picks

Branch `chore/run-loop-2026-12-19`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-19.md`.

## What was done

Recorded the owner's picks of 2026-12-18 on the 77 items they name, as one `## Updates` entry per item headed
`2026-12-20 -- the owner's picks of 2026-12-18 recorded (run loop-2026-12-19, unit picks)`. Each entry quotes the
card id, the pick and the note (if any) from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, and the run
the revised program ("The program as revised, 2026-12-18 (current)") places the item in. The decisions page was not
read. Three items had no `## Updates` section and got one: 56, 113, 234.

- **No status changes.** The diff is insertions only (`git diff --numstat`: no deleted line in any file). Items 145
  and 216, whose scope the revised program supersedes, got their entries with a line saying so; status kept, run K1
  rewrites them.
- `python -m scripts.work_items check`: `work_items: OK (237 files)`. `board --write` rewrote `BOARD.md` with no
  change (no status moved).
- Items: 2, 3, 4, 5, 7, 16, 19, 24, 41, 42, 43, 46, 48, 49, 50, 51, 53, 56, 58, 59, 60, 61, 63, 64, 65, 67, 68, 70,
  71, 72, 73, 74, 81, 83, 84, 85, 88, 90, 91, 92, 97, 105, 107, 113, 114, 137, 139, 145, 168, 169, 171, 177, 178, 184,
  189, 194, 197, 199, 201, 204, 206, 207, 209, 215, 216, 217, 218, 220, 221, 223, 226, 227, 229, 230, 234, 235, 236.
- The script that wrote them lives outside the repo (scratch); every quote in it was copied from the program doc.

## Findings, and how each card was mapped

- **`a1-52` is handoff line 52, not item 52.** The program doc's handoff-line table routes "52 | `a1-52`", and that
  line asks "May item 184's run-size flags start before golden-v1 is frozen?" The pick ("Yes, code first, paid runs
  after the freeze") is recorded on **item 184**. Item 52 has no pick of its own.
- Cards whose id carries no item number were mapped only where the doc (or the 2026-12-18 handoff) routes them:
  `a1-c1` to `a1-c6` and `a1-tiers`, `a2-calib` onto 194; `a1-order-prompt` onto 207, 235, 220 (handoff lines 5, 13,
  19, 42; line 13 is item 205's remainder, now item 235); `a1-threaded` and `a2-tabhelp` onto 177; `a2-judge` onto
  189 and 137; `a3-45` onto 50 (the owner's "one commit-time check for both"); `a4-name`, the install method and the
  planning-session answers on signing and Linux onto 145; the planning-session CI answer onto 216; the install
  method's change to `a1-3` onto 3; item 71's round 2 card onto 84 and 97 ("71 (with 84 and 97)").
- **One labelled inference:** `a1-guards` on 53, 226, 229, 234 (and 227 beside its own cards). The doc's 2026-12-17
  run A row groups those guards with the cards it waits on; it does not say which card covers which item. Each such
  entry carries a "Mapping basis, stated" paragraph. Item 169's `a1-guards` entry is quoted from the handoff, not
  inferred.

## Not recorded, and why (not seen in any source the unit may read)

- **No mapping established:** `a1-later` ("All four before the alpha": steps 7 to 10, items 187-190, or handoff lines
  48, 60, 62, 63; the doc does not say), `a1-small` ("All in run A"), `a1-effort` ("Keep medium"; handoff line 29
  suggests item 194's author effort, but the doc does not route it), and `a1-guards` for items 77 and 98 (the brief
  says the card names item 98's message, but the brief is a paraphrase and units may not take a pick from it).
- **Cards with no item**, per the brief: `a1-order`, `a1-merge`, the spend caps (`a1-cap-*`), `a1-testers`,
  `a2-testers`, `a2-subscription`, `a1-b-file`, `a1-b-drop`, and the handoff-line cards `a1-skills` (line 26),
  `a1-race` (line 68), `a1-licence` (line 61), `a1-privacy` (lines 16, 39, 40; item 213, which held them, is closed).
  `closeout` carries these.
- The round 2 handoff-line limits and fixes (lines 7, 47, 9, 17, 55, 58, 59, 37, 38, 44, 45) name no item; not
  recorded on items.

## Gate

Free memory at the fast gate's start: 2.6 GB (`Win32_OperatingSystem.FreePhysicalMemory`). The gate's result lines
go in the card, not here (the entry is committed before the gate).

## Stops and refusals

The item-87 witness paused the first Write once; re-run, as designed. No other refusal.
