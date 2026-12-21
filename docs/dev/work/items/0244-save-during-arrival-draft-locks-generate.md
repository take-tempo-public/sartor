```toml
schema = 1
id = 244
kind = "item"
title = "Save and continue during an in-flight arrival draft locks Generate with a message blaming the user"
status = "blocked"
decision_owner = "agent"
blocked_on = "run E (concurrency, a fix/* branch, evidence first), per the revised program; not started in run A1"
branches = ["chore/run-loop-2026-12-19"]
refs = [
  "static/app.js:7765",
  "tests/test_composition_staleness.py:217",
  "docs/dev/work/items/0140-llm-output-leaks-bullet-ids-and-invents-letter-date.md",
  "docs/dev/diagnosis/capture-generate-stall.md",
  "docs/dev/handoffs/run-loop-2026-12-18.md",
]
summary = "A draft landing after the freeze stales the approval; Generate then blames the user for a change they did not make."
```

Filed on 2026-12-20 on `chore/run-loop-2026-12-19` (unattended run `loop-2026-12-19`, unit `file`), by the owner's
pick `a1-b-file` "File them in run A", quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md` (line
245). The line is `docs/dev/handoffs/run-loop-2026-12-18.md` part 1 line 68, quoted: "**An app-side race:**
Save-and-continue during an in-flight arrival draft can lock Generate behind "You changed your composition after
approving it". No item. Earlier sessions [1086]".

`blocked`, not `watching`: a user can hit it, and the board is at its ceiling, so it is not started here.

## Seen (on record, not reproduced here)

- Item 140's 2026-10-17 entry (`fix/capture-generate-stall`) observed the mechanism in the capture script: Save and
  continue was clicked while Compose's arrival `draft_summary` call was in flight; "The freeze stamped its digest
  first, the draft then wrote `composition_overrides.summary_text`, the approval went stale, and `wizardGoTo(5)`
  refused with the app's own "You changed your composition after approving it" toast." The capture fix waited for
  `Compose.SETTLED`; no app code changed. The same entry: "**Declared, not fixed (the owner's call):** a real user who
  clicks Save and continue while an arrival draft is in flight hits the same lock, with a message saying they changed
  something they did not."
- The message today: `static/app.js:7765`. `tests/test_composition_staleness.py:217`, `TestDraftLandingAfterTheFreeze`,
  pins today's behaviour (item 140: "it is not a statement that it is right").
- Read at `ddb7e65a`: no open item holds it (`grep -il "arrival draft"` over the items finds 140 only).

## Where it goes

Run E, "Concurrency and data" (`fix/*`, evidence first): "the Save race" (the program doc, "The program as revised,
2026-12-18 (current)"). The owner's pick `a1-race`: "Reproduce and fix in run E". The program doc does not print
that card's question; it is this line's card by the 2026-12-17 run table, whose run E row lists the race and waits on
`a1-race`. That pick settles item 140's "the owner's call"; hence `decision_owner = "agent"`. The reproduction is the first commit (C-7).

## Updates

### 2026-12-20 -- filed on `chore/run-loop-2026-12-19` (unit `file`)
