```toml
schema = 1
id = 113
kind = "item"
title = "Triage the 18 out-of-scope findings from the pre-Epic-C console UX audit (UX-23, UX-25..UX-41)"
status = "deferred"
blocked_on = "owner triage after Epic C lands: which findings become items, which fold into a later epic, which are dropped"
decision_owner = "user"
branches = ["docs/epic-c-kickoff"]
refs = ["docs/dev/reviews/epic-c-console-ux-audit.md"]
summary = "18 console UX findings outside Epic C (6 major, 12 minor) await triage; UX-22 is item 112; UX-24 joined C1b."
```

The audit's "Findings — out of scope" section is the single home of the evidence. Every
row carries a `path:line` and quoted code, verified at `a078ca1`. I spot-checked the in-scope cites
against HEAD. I did not re-verify these out-of-scope rows individually; do that at
triage. Majors: UX-23 (a reload loses the tab and the Tuning draft), UX-25 (no way to
discard a draft), UX-26 (Score grounding reload restores a stale draft; code trace, not
reproduced), UX-27 (spend estimates contradict each other), UX-28 (Tuning constant switch
keeps stale text into a paid A/B), and UX-29 (groundedness fixture not shown).

Deliberately **not** folded into Epic C (C-10/scope discipline: sprint scope is quoted from
RELEASE_ARC, never derived).

**UX-24 left this item on 2026-09-23.** The owner folded it into C1b at the Epic C
invoker's step-0a preflight batch (session `1b9d9ef1`); the authorization record is
`docs/dev/handoffs/epic-c-design-brief.md` §"Goal + scope".

## Updates

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-113` (round 1, "The owner's picks, 2026-12-18"): "All eighteen fixed" (differs). The doc: "Run F grows; it may split in two".
- **Run:** F1 ("113's six majors"), then F2 ("its twelve minors"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-29 -- UX-23 and UX-28 fixed (run `f1-followups`, unit `tuning113`)

Both reproduced in a browser first; the failure lines are in
`docs/dev/diagnosis/run-f1-followups/tuning113.md`, and the tests in
`tests/ux/regression/test_20261229_tuning_tab_keeps_place_and_text.py`.

- **UX-23:** the open tab is kept in the address, so the reload after an eval comes back to it, and the
  Tuning text and its constant survive the reload. The message that told the reader to "reload the
  Quality tab" now names something they can do.
- **UX-28:** picking another constant loads its text, asking first when the text was edited; answering
  no puts the constant back. "Load current text" asks too. No A/B can start with one constant's text
  under another's name.

The item stays open for the rest.
