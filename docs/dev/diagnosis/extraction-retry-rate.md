# Diagnosis — why 13 of the calibration run's extraction calls were retried

> **Purpose:** the durable evidence record for one question left open by item 194's calibration sweep: `analyze_extraction_retry` fired on 13 of 24 cells, and the cause was "not examined". This file records what the surviving local logs say about why the first extraction reply was rejected, what they cannot say, and the smallest instrument that would settle the rest.
> **Audience:** `dev` — the agent or human deciding whether the retry rate is a cost to fix before the full golden-v1 run.
> **Authoritative for:** the counts and the rejection reason as they can be read from `logs/llm_calls.jsonl` and `evals/results/calibration-2026-10/*/runner.log`. Not authoritative for any fix: none is proposed as fact here.
> **Status:** read-only investigation. No model call, no rerun, no edit to an existing file. Candidate and résumé text was not copied from the local data; only call kinds, counts, model ids, token counts, field paths, guard names and timestamps are quoted.
> **Branch:** `feat/eval-keep-generated-text`

---

## Question

The calibration sweep's plan figure is "13 `analyze_extraction_retry` rows out of 24 extraction calls" (`docs/dev/blast-radius/eval-calibration-subset.md:144` and `:154`). What do the surviving logs record about why the first extraction reply was rejected each time?

## Observed

All of this was read from local gitignored data by two scratch scripts (a JSON scan of the call log and a regex scan of the run logs). The call log is `logs/llm_calls.jsonl` (2271 rows, 2026-05-06 to 2026-12-08). The calibration window is the rows dated 2026-11-01 UTC, lines 1748 to 2157 for the extraction rows.

- **The 13 is verified, and the denominator in the plan is not the whole story.** The sweep made 28 first-pass extraction calls, not 24: 24 cells plus 4 pairs. Quoted from the scan: `first-call rows 28 distinct traces 28`, `cells first 24 pairs first 4`.

  | call kind | `parse_outcome` | model | rows |
  |---|---|---|---|
  | `analyze_extraction` | `accepted_first_try` | `claude-haiku-4-5-20251001` | 15 |
  | `analyze_extraction` | `rejected_retried` | `claude-haiku-4-5-20251001` | 13 |
  | `analyze_extraction_retry` | `accepted_after_retry` | `claude-haiku-4-5-20251001` | 12 |
  | `analyze_extraction_retry` | `accepted_soft_leak` | `claude-haiku-4-5-20251001` | 1 |

  So 13 of 24 cells (54.2%) and 0 of 4 pairs, 13 of 28 first-pass calls in all (46.4%). All 41 extraction rows are on one model (the Haiku tier, the pin for the extraction pass at `analyzer.py:2414`), one `prompt_version` (`2026-10-17.2`), `status` `ok`. The 13 rejected first replies are on 13 distinct fixtures, all cells, one each: `accounting-entry--tax-firm`, `data-ml-mid--health-research`, `hr-entry--food-processing`, `hvac-technician-mid--residential-hvac`, `logistics-driving-senior--produce-hauler`, `medical-assistant-lead--medical-group`, `mobile-entry--fitness-startup`, `product-mgmt-mid--commerce-enterprise`, `project-mgmt-senior--medical-center`, `registered-nurse-lead--childrens-hospital`, `sre-ops-lead--hospital-network`, `visual-design-senior--home-goods`, `web-backend-lead--freight-startup`.

- **The call log carries the verdict but not the reason.** The 2026-11-01 rows carry `parse_outcome` (written by `analyzer.py:2104-2119`, `_emit_deferred_row`), `attempt`, `stop_reason`, `request_settings`, `latency_ms` and token counts. It has no error-class, error-text or guard-name field on those rows. The only two keys in the whole file that name an error are `error_type` and `error_message`, and they appear on 1 of 2271 rows. `parse_outcome` exists on 209 rows, all dated 2026-11-01; the 9 earlier retries (8 on 2026-10-17, 1 on 2026-10-18) predate the field.

- **The reason survives for 12 of the 13, in the run logs, and it is one reason.** Each cell's `runner.log` holds the `logger.warning` that `_parse_or_retry` writes when attempt 1 fails (`analyzer.py:2335-2340`). 12 of the 13 cells have a `runner.log` with that warning for `call=analyze_extraction`; the 13th, `web-backend-lead--freight-startup`, is the pilot, whose directory holds only the result file (`ls` of that directory: `20261101_001009Z.jsonl`, no `runner.log`). Example: `evals/results/calibration-2026-10/accounting-entry--tax-firm/runner.log:22`, whose text is `LLM response validation failed on attempt 1 — call=analyze_extraction err=1 validation error for AnalyzeExtractionResponse`, then on the next line `Value error, Prose contains internal id handle(s) ... (first at keyword_placement[1].suggested_location). Ids belong only in id fields; ...`. The pydantic `input_value=` fragment on that line is a truncated piece of the rejected reply; it was not copied here.

  | what the warning's second line says (12 warnings, 12 fixtures) | count |
  |---|---|
  | `Value error, Prose contains internal id handle(s)` (the handle-leak guard, `HandleLeakError`) | 12 |
  | any other validation error (missing key, bad shape, enum) | 0 |
  | `Expecting value ... (char 0)` or any other JSON decode error | 0 |

  Field of the first leak in each: `keyword_placement[].suggested_location` 9, `keyword_placement[].how` 3. Every handle named is a `b`-prefixed id (22 handle mentions across the 12, none of another prefix).

- **Truncation is ruled out by the call log, for all 41 extraction rows.** `request_settings` is `{"model": "claude-haiku-4-5-20251001", "max_tokens": 8192}` on all 41. `stop_reason` is `end_turn` on all 28 first-pass and all 13 retry rows. Output tokens of the 13 rejected first replies range 702 to 1241 (median 876); accepted first replies 732 to 1342 (median 895). The largest extraction output in the whole log (192 first-pass rows, all dates) is 2167 tokens, 26% of the cap.

  | first-pass rows | n | output tokens min / median / max | latency ms min / median / max |
  |---|---|---|---|
  | `rejected_retried` | 13 | 702 / 876 / 1241 | 8360 / 10048 / 13680 |
  | `accepted_first_try` | 15 | 732 / 895 / 1342 | 7862 / 9955 / 14569 |

  Rejected and accepted first replies are indistinguishable on size and latency.

- **What the retry did.** 13 retry rows, all `attempt` 2, all `end_turn`, output tokens 785 to 1311. 12 were accepted clean. 1 (`registered-nurse-lead--childrens-hospital`, call-log line 1996) was accepted by the soft-leak carve-out: the same run log records at line 28 `Accepting response after 2 attempts: handle leak in a non-shipped field only`, with `keyword_placement[2].suggested_location` and `e`-prefixed handles (`e101, e102, e103`) on the second reply. So the retry fixed 12 of 13; one leak survived and was accepted by design (`analyzer.py:321-337`, extraction passes no `hard_fields`, so every extraction leak is soft). Retry rows read 0 cache tokens (`cache_read_input_tokens` 0 and `cache_creation_input_tokens` 0 on all 13), the same as the first-pass rows.

- **Cost of the 13.** `hardening.compute_call_cost` summed over the 13 retry rows is $0.0939, which matches the plan's figure; the 13 rejected first replies, which are also paid for and were not counted as retries, are $0.0896.

- **The code path that can reject an extraction reply.** `analyzer.py:2254-2373` (`_parse_or_retry`, `max_attempts=2`) catches `json.JSONDecodeError` and pydantic `ValidationError` from `json.loads(_strip_fences(raw), strict=False)` plus `AnalyzeExtractionResponse.model_validate` (`analyzer.py:458-` for the model; required keys are plain `Any`, `hidden_qualities` is typed). `analyze()` builds the validation context with `_corpus_guard(context_set)` (`analyzer.py:2404`), which makes `_LLMResponse.reject_handle_leaks` raise `HandleLeakError` on any internal handle in prose outside an id field. Candidate causes, therefore: (a) unparseable JSON; (b) a missing key or wrong type or enum; (c) a handle leak; (d) a send failure (not a parse rejection; it would show as non-ok status, and all 41 rows are `ok`).

## Inferred

Labelled unproven. None of this was tested.

- **Probable mechanism for the whole 13:** the model writes a corpus bullet id (`b…`) into `keyword_placement` prose when asked where a keyword belongs, because the prompt shows bullets only as id-tagged markup. `docs/dev/diagnosis/llm-handle-leak-and-letter-date.md` (lines near 140) records the same mechanism for the same field family in October, and a prompt-wording change at `PROMPT_VERSION 2026-10-17.2` reduced but did not remove it. That is an association with an earlier diagnosis, not an observation of these 13 replies.
- **The 13th (the pilot) is probably the same cause**, by 12 of 12 in the same sweep and identical call-log shape (`rejected_retried`, then `accepted_after_retry`, output 871 and 997 tokens). The logs hold no reason text for it.
- **Why 0 of 4 pairs:** possibly the pair fixtures ship no corpus handles, so `_corpus_guard` returns `None` and the guard is inert (`analyzer.py:370-371`, `_handle_guard` returns `None` when no handle was shipped). The sweep's 4 pair extractions would then have been unguarded, not leak-free. Not checked against the pair fixtures' context.
- **Rate:** 12 of 12 known reasons the same is strong for "the guard is the cause of the retries seen here", but it says nothing about how often the first reply is clean in the mode where the guard is off.
- **Retries as a cost lever** could matter (the 13 retries are 3.2% of the run's spend per the blast-radius note), but no change was investigated.

## Not determinable from the logs

- **The reason for the pilot's (`web-backend-lead--freight-startup`) rejected reply.** Its `runner.log` does not exist; the call log has only `rejected_retried`. Plausible reasons from the code are (a) to (c) above; the logs cannot rule any in or out for this one row.
- **Whether any rejected first reply also had a second defect** (for example a missing key in the same reply). `_retry_reason` returns the guard's text alone when the failure is made up of leaks (`analyzer.py:340-350`), and the warning shown by the logger prints pydantic's `str(e)`, which would list every error: all 12 showed exactly `1 validation error`, so the 12 had one error each. For the pilot this is not knowable.
- **The text of any rejected reply.** `_parse_or_retry` does not keep the raw reply on success of the retry (`LLMResponseError(raw, ...)` only on a final refusal), and the call log stores no response text, so which bullet, which keyword and which wording led to a leak cannot be read afterwards. The pydantic `input_value` in the run log is truncated and was not used.
- **Whether the pair fixtures' extraction prompts shipped handles at all** (see the last inference). Not recorded in the call log or result records.
- **Why 13 fixtures and not the other 11 cells.** The logs show no feature that separates them: input tokens, output tokens and latency overlap (input tokens rejected 2015 to 2625, accepted 1984 to 2658). Whether it is chance at an underlying per-call rate near one half, or a property of the corpus bullets, is not determinable from one run per fixture (n=1 per cell). A rate would need repeated calls on the same fixtures.
- **The cache behaviour of the retry.** The code comment says the retry hits the prompt cache. Every extraction row, first-pass and retry, reports 0 cached and 0 created input tokens (`cache_read_input_tokens` 0, `cache_creation_input_tokens` 0 on all 41). Why was not examined; the prefix is about 2.6k characters (`runner.log`: `cached_prefix=2590 chars`), which may be under the model's cache minimum, but that is a guess.

## What would settle it

The smallest instrument is one field on the call-log row for a rejected reply: the rejection's error class and guard name, plus the field path and the matched handle strings when the guard fired, written in `_parse_or_retry` where `_emit_deferred_row(sink, "rejected_retried")` is called (`analyzer.py:2341`), for example `parse_rejection: {"kind": "handle_leak", "paths": ["keyword_placement[].how"], "handles": ["b304"]}`, or `{"kind": "json_decode"}` or `{"kind": "validation", "locs": ["hidden_qualities"]}`. That keeps no candidate text (only ids and field paths), costs nothing per call, and turns the 12-of-13 reading from run-log archaeology into a column that survives a run whose stdout was not captured, as the pilot's was. With it, the full golden-v1 run would show the cause for every retry and, with a count of the calls where the guard was inert, whether the pairs are really clean.

If the retry rate itself is the thing to settle (is it chance or the corpus), the instrument is repeated extraction on the same fixtures, which is a paid run and was not done.

## Falsification

The reading "the 13 are handle leaks" would be falsified by any rejected-first row, in a run that records the new field, whose kind is not `handle_leak`. In this sweep it fails to be falsified for 12 of 12 observable cases and is untested for 1.
