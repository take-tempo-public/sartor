```toml
schema = 1
id = 230
kind = "item"
title = "The call-log rejection field: an untested keyless row, unverified subkey coverage, and a nameless validator error"
status = "watching"
decision_owner = "agent"
branches = ["chore/a3-frozen-lines-migration"]
refs = [
  "docs/dev/work/items/0203-call-log-omits-why-a-reply-was-rejected.md",
]
summary = "Item 203's rejection field: no test for a keyless row, unchecked subkey coverage, no guard name on a ValueError."
```

Filed 2026-12-15 by unit a3-3 of run `loop-2026-12-15`, from three frozen declared-not-filed lines. Item 203
(closed) built the field; its closing fixed none of these.

## Seen (carried, not re-run)

- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:761 (session `corpus-prompt-field-issuer`): **No test pins the call-log row for a keyless client inside a parse loop** (the wiki sentence about it was verified by reading the code).
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:728 (session `call-log-rejection-reason`): **Not verified:** `_PROMPT_SUBKEYS` covers every prompt skeleton (the implementer read the skeletons of the untyped fields, not every template); behaviour on a pydantic release below 2.12 (2.12.5 is installed; the helper cannot raise either way).
- `docs/dev/handoffs/run-queue-loop.md@0b449e16`:727 (session `call-log-rejection-reason`): **Known gap in the new field:** a custom `ValueError` from a model validator (for example the `ClarifyResponse` composition rules) records only an empty path and `value_error`, with no guard name. In the item 203 file.

## What it means

Watching. None is a known fault in use. The first to act on is the missing test for a keyless client inside a
parse loop. The other two are worth settling when the rejection field is next touched.

## Updates

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Keep deferred until alpha feedback".
- **Run:** none. the revised run sequence ("The program as revised, 2026-12-18 (current)") lists it as "Still deferred until alpha feedback".
