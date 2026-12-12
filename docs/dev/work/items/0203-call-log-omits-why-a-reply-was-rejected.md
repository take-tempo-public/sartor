```toml
schema = 1
id = 203
kind = "item"
title = "The call log records that a model reply was rejected and retried, but not why"
status = "closed"
resolution = "A rejected call-log row records the error class, the guard and, for a handle leak, the field path and handles (built 2026-12-10); 94 real rows carry the field. Closed at the owner's direction on 2026-12-11. The two unexamined observations moved to item 212."
verified_by = [
  "tests/test_call_record_identity.py::test_a_leak_rejection_names_the_guard_the_path_and_the_handles",
]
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

### 2026-12-10 -- built on feat/call-log-rejection-reason

Built, unmerged at the time of writing. `analyzer.py`: `_rejection_fields` builds a `rejection` field on a call-log row whose reply failed validation, and `_emit_deferred_row` writes it. Shape: `{"error": "JSONDecodeError"}`, or `{"error": "ValidationError", "errors": [{"loc": "keyword_placement[].how", "type": "value_error", "guard": "handle_leak", "handles": ["b12", "b14"]}], "more": N}`. `guard` and `handles` appear only when the handle-leak guard raised the error; `HandleLeakError` carries its own `guard` name and its `(path, handle)` pairs were already structural, so nothing is parsed out of a message. It rides on `rejected_retried`, `refused` and `accepted_soft_leak` rows, and on no accepted row. Privacy (hardened after an independent review showed the first version kept identifier-shaped reply keys): only class names, pydantic error codes, the guard name, field paths and the handle ids the guard matched, re-checked against the id shape (a handle is an id the prompt shipped); never `input`, `msg` or `str(exc)`. A path keeps a segment only if the response model's schema declares it at any depth (`_declared_names`, cached per class) or it is one of a fixed list of keys our own prompts ask for inside untyped fields (`_PROMPT_SUBKEYS`; a test checks each is a quoted JSON key in a prompt template); at the first other segment (a dict key, an invented key, a fragment of a dotted key) the path ends in `?`, array indexes are folded to `[]`. So a leak in `keyword_placement[1].how` reads `keyword_placement[].how` (what item 140 counts by), and one under an invented key reads `keyword_placement[].?`. A reply key that equals one of the list's words reveals nothing, the word is ours. No residual path for a reply-chosen name is known. `errors` is capped at 8 and `handles` at 8 per entry. `_rejection_fields` cannot raise: on any failure the field is `{"error": <class name>}` and the failure is logged by type only. No prompt text changed, so `PROMPT_VERSION` did not change.

Known gap, left as is: a custom `ValueError` from a model validator (for example `ClarifyResponse`'s composition rules) records only `{loc: "", type: "value_error"}` with no guard name, so its rules are indistinguishable in the field.

Tests: `tests/test_call_record_identity.py` (both parse loops: leak, JSON decode failure, missing key, refused, soft leak, retry send failure, caps, no reply text in the row). Consumer enumeration: `docs/dev/blast-radius/call-log-rejection-reason.md`. Docs listing the row's fields updated: `SECURITY.md`, `commands/bench.md`, `docs/wiki/pages/llm-call-catalog.md`, `docs/wiki/pages/deterministic-llm-boundary.md`, `CHANGELOG.md`.

Not done, and why this item stays open: no real call has produced a row with the field (item 194's calibration run is the first chance), and the two observations under "not examined" above (0 cached tokens on retries; whether the pair fixtures ship handles) are untouched.

### 2026-12-11 -- real rows carry the field (read-only look at the call log, no model call)

Observed on `fix/merge-guard-heredoc-continuation`, by a scratch script that reads `logs/llm_calls.jsonl` and prints counts and key names only:

- 94 rows carry `rejection`, all dated 2026-12-10, across 76 run ids: 64 `rejected_retried`, 29 `refused`, 1 `accepted_soft_leak`. All 94 have an `api_request_id` beginning `req_`, non-zero input and output tokens and `status = "ok"` (90 Haiku, 4 Sonnet), so they are real calls and not test rows.
- Shapes: 48 are `{"error": "JSONDecodeError"}`; 46 are `{"error": "ValidationError", "errors": [...]}` and every one of those names the `handle_leak` guard.
- Every `rejected_retried` row written after the feature commit (`c01e55fb`, 2026-12-10T17:37Z) carries the field: the 64 with it run from 19:27Z to 23:54Z. The 7 rows of that day without it run from 08:10Z to 08:38Z, before the commit. The 22 rows of 2026-11-01 predate it too.

So the first "not done" above is now done. **Left open, for the owner to close or split:** the two observations under "not examined" at the top (0 cached tokens on retries; whether the pair fixtures ship handles) are still untouched, and closing this item would drop them from the board. Proposed `verified_by` if it is closed: `tests/test_call_record_identity.py::test_a_leak_rejection_names_the_guard_the_path_and_the_handles`.

### 2026-12-11 -- closed; the two observations moved to item 212 (`chore/session-wrap-2026-12-11`)

Owner, in chat, 2026-12-11: "close 203 and file new item with 2 new issues". The field is built and seen on 94 real rows (entry above). The two observations under "did not examine" at the top are now item 212 and are still unexamined.
