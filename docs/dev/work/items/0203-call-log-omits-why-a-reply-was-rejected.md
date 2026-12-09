```toml
schema = 1
id = 203
kind = "item"
title = "The call log records that a model reply was rejected and retried, but not why"
status = "open"
decision_owner = "agent"
branches = ["feat/eval-keep-generated-text"]
refs = [
  "analyzer.py:_parse_or_retry",
  "docs/dev/diagnosis/extraction-retry-rate.md",
  "docs/dev/work/items/0140-llm-output-leaks-bullet-ids-and-invents-letter-date.md",
]
summary = "A rejected_retried call-log row carries no rejection reason; it survives only in per-run logs, and one run had none."
```

Found on 2026-12-09 by a read-only look at the 2026-11-01 calibration sweep's logs (no model call). Evidence, counts and citations: `docs/dev/diagnosis/extraction-retry-rate.md`.

- A call-log row for a rejected first reply carries `parse_outcome = "rejected_retried"` and nothing about the reason: no error class, no guard name, no field path.
- The reason is written only as a logger warning, so it survives only where a run kept its `runner.log`. For 12 of the sweep's 13 rejected extraction replies that log exists; for the 13th it does not, and its reason cannot be recovered.
- The text of a rejected reply is kept nowhere once the retry succeeds.

**To build (small):** on the `rejected_retried` row, record the rejection's error class and guard name, and when the handle-leak guard fired, the field path and the matched handle strings. No reply text and no candidate text. `analyzer.py` is a gated surface, so the consumer list for the call-log row's shape comes first (the dashboard, `/sartor:bench`, the eval telemetry readers). No prompt changes, so no `PROMPT_VERSION` bump.

**Worth doing before the paid calibration run (item 194):** that run is the next chance to observe the retry rate, and without this field it will again be readable only from per-run logs.

**Two things the same look saw and did not examine** (recorded as not verified; each needs its own look before anyone acts on it):

- All 41 extraction rows in the sweep, first-pass and retry, report 0 cached and 0 created input tokens. A code comment says the retry hits the prompt cache. Why it does not was not examined.
- 0 of the 4 pair fixtures had a rejection. The pair prompts may ship no corpus handles, in which case the guard is inert for them and "no rejection" does not mean "no leak". Not checked against the pair fixtures.

## Updates

### 2026-12-09 -- filed on feat/eval-keep-generated-text
