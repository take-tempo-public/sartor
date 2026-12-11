---
description: Aggregate logs/llm_calls.jsonl to summarize cache hit rate, latency, and rough token cost.
argument-hint: [--since YYYY-MM-DD] [--user USERNAME]
allowed-tools:
  - Bash
  - Read
---

Read the LLM telemetry log and print a summary table.

1. Run a Python one-liner that reads `logs/llm_calls.jsonl`, applying optional filters from `$ARGUMENTS`:
   - `--since YYYY-MM-DD` — UTC date floor
   - `--user USERNAME` — exact match on the `username` field
2. Aggregate by `(call, model, prompt_version)`:
   - count of calls
   - mean `latency_ms`
   - sum of `input_tokens`, `output_tokens`, `cache_creation_input_tokens`, `cache_read_input_tokens`
   - cache hit ratio = `sum(cache_read) / (sum(cache_read) + sum(cache_creation))` — undefined when both are zero
   - rough cost estimate using current Anthropic pricing (state the assumed rates in the output so the user can verify)
   - rows also carry `answered_model`, `api_request_id`, `request_settings`, `served_as`, `thinking_tokens` and `attempt` (not aggregated here); `judge_grade` / `judge_distinctiveness` are eval-judge calls, so read them as their own groups
   - rows also carry `prompt_sha256` (hash of the system text as sent) and `producer_id` (a hash of call kind, prompt hash, model and settings, the same for a call and its `_retry`), so two `prompt_version` groups with the same `producer_id` ran identically; `parse_outcome` appears only on rows written by a parse loop; `rejection` (error class, failing field paths, error codes, handle-leak guard name and matched handle ids; a path holds only names the response schema declares or a fixed list of keys our own prompts ask for, so any other name shows as `?`; no reply text) only on a parse-loop row whose reply failed validation (`rejected_retried`, `refused`, `accepted_soft_leak`), so count rejections by `rejection.errors[].guard` and `.loc`; `trace_id`, `span_id`, `parent_span_id` and `case_id` appear only on eval-run rows
3. Print the table sorted by `count` descending.
4. After the table, surface any anomalies:
   - Cache hit ratio < 30% on `generate` calls (caching may not be working — likely the system block isn't structured correctly)
   - p95 `latency_ms` > 60_000 (calls timing out)
   - Any `status: "error"` rows
5. Do not modify the log file. Read-only operation.

If `logs/llm_calls.jsonl` doesn't exist, report that the LLM pipeline hasn't been run since instrumentation landed and exit.
