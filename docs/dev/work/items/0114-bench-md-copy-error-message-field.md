```toml
schema = 1
id = 114
kind = "item"
title = "commands/bench.md doesn't explicitly call out the new error_message/error_type fields"
status = "deferred"
blocked_on = "low value until logs/llm_calls.jsonl accumulates real status=\"error\" rows with the new fields; revisit once there is real data to summarize"
decision_owner = "agent"
branches = ["feat/llm-call-error-capture"]
refs = ["docs/dev/blast-radius/llm-call-error-capture.md", "commands/bench.md:11-27", "analyzer.py:1427-1448"]
summary = "bench.md already summarizes error rows generically; naming error_message/error_type explicitly is a nice-to-have."
```

C1c (`feat/llm-call-error-capture`) added `error_type`/`error_message` to
`logs/llm_calls.jsonl` rows where `status == "error"`. `commands/bench.md:11-27` already
instructs summarizing "Any `status: \"error\"` rows" generically, so it will surface the
new fields once they're populated without any edit — this item is purely about tightening
the slash command's instructions to explicitly ask for `error_message`/`error_type` by
name, which is a nice-to-have and not required for C1c's scope
(`docs/dev/blast-radius/llm-call-error-capture.md` row 14 and "Deferred" section).

Filed per the C1c closer's obligation enumeration (`docs/dev/blast-radius/llm-call-error-capture.md`,
row 14 + "## Deferred" — both say "filed as a work item rather than folded in here").

## Updates

- 2026-09-24: filed by the C1c closer.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-b-defer` (round 1, "The owner's picks, 2026-12-18"): "Pull some in (note which)". Note: "need to review these to know which". Each deferred item became its own card in round 2. This item is on the card's list ("Deferred until alpha feedback").
- Its round 2 card (round 2, "Round 2 picks, 2026-12-18", "Deferred, one by one"): "Keep deferred until alpha feedback".
- **Run:** none. the revised run sequence ("The program as revised, 2026-12-18 (current)") lists it as "Still deferred until alpha feedback".
