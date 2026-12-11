# Blast radius — call-log-rejection-reason

> **Branch:** `feat/call-log-rejection-reason` (item 203)
> **Status:** enumeration complete at `5d37ef30`; written before the first production edit. A site found later is appended as a new row or under `## Deferred`, not folded in silently.

---

## Surface

`analyzer.py` is not on the C-10 gated list (`scripts/enforcement/blast_radius.py` `ACKNOWLEDGED_NOT_GATED["analyzer.py"]`), but the call-log row it writes is a shared shape with many readers, so the enumeration is done anyway (item 203 asks for it).

- `analyzer.py`: `_parse_or_retry` and `_parse_or_retry_streaming` (compute the reason where the validation error is caught and hand it to the row), `_emit_deferred_row` (gains one optional argument and writes one new key), a new helper beside `_retry_reason` that turns a rejection into the field, `HandleLeakError` (gains a class-level `guard` name so the guard identifies itself structurally), and, after review, `_declared_names` (the per-response-model schema vocabulary, cached) and `_PROMPT_SUBKEYS` (a fixed, test-checked list of the keys our own prompts ask for inside untyped fields) that together bound what a path may contain.
- New row key, `rejection`, and only on a row whose `parse_outcome` is `rejected_retried`, `refused` or `accepted_soft_leak`. An accepted-first-try or accepted-after-retry row, a judge row, an avatar row and an error row gain nothing.
- No prompt text changes, so no `PROMPT_VERSION` bump; the field holds no reply text and no candidate text.

---

## Enumeration

Run in Git Bash at the repo root with `git grep -l -E '<pattern>'` (tracked files; docs, handoffs and archives included). Counts are files.

| Pattern | Files | Code / test / command / doc-of-the-row's-fields files among them |
|---|---|---|
| `parse_outcome` | 14 | `analyzer.py`, `commands/bench.md`, `CHANGELOG.md`, `SECURITY.md`, `docs/wiki/pages/llm-call-catalog.md`, `docs/wiki/pages/deterministic-llm-boundary.md`, `docs/dev/eval-redesign-design.md`, `tests/test_call_record_identity.py`, `tests/test_golden_reachability.py`; the rest are diagnosis / blast-radius / item records |
| `rejected_retried` | 16 | the same plus `evals/TUNING_LOG.md` (prose count of retries, read by a human) |
| `llm_calls` | 145 | code readers: `analyzer.py`, `dashboard/routes.py`, `dashboard/__init__.py`, `evals/runner.py`, `evals/eval_catalog.py`, `evals/corpus_drafting_probe.py`, `hardening.py` (comment), `blueprints/analysis.py` (comment), `scripts/perf_baseline.py`, `scripts/probe_call_provenance.py`, `scripts/smoke_phase_b1.py`; the rest docs and tests |
| `_emit_call_log` | 41 | `analyzer.py` (the one writer, 4 call sites), `scripts/probe_call_provenance.py`, ~20 test files that redirect it |
| `LOG_PATH\|LLM_LOG` | 54 | `analyzer.py`, `dashboard/routes.py`, `evals/runner.py`, `evals/golden_author.py`, `evals/corpus_drafting_probe.py`, `sartor_home.py`, `tests/conftest.py` (autouse redirect) and tests |
| `_emit_deferred_row` | 8 | `analyzer.py` and docs/wiki only; no test calls it by name |
| `HandleLeakError` | 2 | `analyzer.py`, `tests/test_handle_guard.py` |
| `"rejection"` as a call-log key (`git grep -n -E '\brejection\b' -- '*.py' '*.js' '*.html'`) | 0 as a row key | negative result: the hits are unrelated prose (JS promise rejection, `_TITLE_NOUNS` rejection, golden-author cell rejection, a UI outcome label). No name collision with the new key. |
| `parse_outcome` read by code | 2 sites | `tests/test_golden_reachability.py:252` (set-inclusion on first-try rows) and `tests/test_call_record_identity.py`. No production code reads `parse_outcome`. |

Also found by reading, not by grep: a row-key whitelist or schema file does not exist (no `schemas/` entry or validator names `stop_reason` / `parse_outcome`; `git grep -l 'stop_reason'` outside tests, docs and `evals/golden/**` data lists only `analyzer.py`, `dashboard/routes.py`, `dashboard/templates/dashboard.html`, `evals/eval_catalog.py`, `commands/*.md`). The dashboard embeds the last 200 raw rows into the page (`dashboard.html:2060`, `CALLS`) but renders fixed columns only.

---

## Consumers

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `analyzer.py:871` `_emit_call_log` | no change | Single writer; it never raises, and `json.dumps` of the row happens after the file is opened (comment at `:885`). The new field is built from `str`, `list` and `dict` of `str`, so it serialises; no reply object or exception reaches the row. |
| 2 | `analyzer.py:2123` `_emit_deferred_row` | update | Gains an optional `rejection` argument, written only when given. Default `None` keeps every other row byte-identical. |
| 3 | `analyzer.py:2157` `_parse_or_retry_streaming`, `:2273` `_parse_or_retry` | update | The one place the error is in hand. Compute the field where the error is caught and pass it to the three rows that follow a failed validation (`rejected_retried`, `refused`, `accepted_soft_leak`). |
| 4 | `analyzer.py:262` `HandleLeakError` | update | Add a class-level `guard = "handle_leak"` so the field names the guard from the exception, not from parsing its message. The leaked `(path, handle)` pairs are already structural (`.leaks`). |
| 5 | `analyzer.py:308-349` `_leak_errors`, `_accept_soft_leaks`, `_retry_reason` | no change | Existing behaviour (what is retried, accepted, shown to the user and fed back) is untouched; the new helper sits beside them and reads the same error. The retry prompt text is unchanged. |
| 6 | `analyzer.py:1915-2060` `_call_llm_streaming` row builder | no change | Builds the row without the key; the key is added only after the reply is judged. Rows with no sink (every other caller) are untouched. |
| 7 | `analyzer.py` `avatar_answer_streaming`, `check_refinement_scope`, `log_judge_call` | no change | Do not pass through the parse loops with a validation error (avatar), or never carry a `parse_outcome` of these three kinds (judge). No `rejection` key. |
| 8 | `dashboard/routes.py` row readers (`_filter_calls`, `_summarize_calls`, `_cost_by_call_kind`, `_reliability`, `_run_trace`, `/api/run/<id>` at `:1160-1215`) | no change | All read named keys with `.get`; the run-detail error list names seven keys explicitly and `rejection` is not among them. A new key is ignored. |
| 9 | `dashboard/templates/dashboard.html:2060` `CALLS` and its table renderers | no change | Embeds whole rows but renders fixed columns. The field is small (at most 8 entries, 8 handles each, short strings) and only on rejected rows. Surfacing it in the UI is not asked for. |
| 10 | `evals/runner.py` (`LLM_LOG_PATH`, cost selection by `trace_id` + `case_id`) and `hardening.py:compute_call_cost`, `is_candidate_record` | no change | Read token fields, `prompt_version`, `model_overrides`, `trace_id`, `case_id`; none enumerates keys. |
| 11 | `evals/eval_catalog.py:361` `measure` | no change | Aggregates token counts per call kind; ignores other keys. |
| 12 | `evals/corpus_drafting_probe.py`, `scripts/perf_baseline.py`, `scripts/smoke_phase_b1.py`, `scripts/probe_call_provenance.py` | no change | Read latency / tokens / the row the probe itself captured; none enumerates keys. |
| 13 | `commands/bench.md:21` | update (doc) | Names the optional row fields; add `rejection`. The command aggregates by call kind and ignores unknown keys. |
| 14 | `commands/replay.md:18` | no change | Reads the latest line's `latency_ms` and `cache_read_input_tokens` only. |
| 15 | `SECURITY.md:182-193` | update (doc) | Enumerates the row's fields and states "no request or response content is written". The new field must be listed with its privacy limits, or the claim reads wider than the data. |
| 16 | `docs/wiki/pages/llm-call-catalog.md:125` (`parse_outcome` paragraph) | update (doc) | Describes the row's optional fields. `docs/wiki/pages/deterministic-llm-boundary.md:68` says the deferred path stamps `parse_outcome`; it stays true, a clause is added. Whether this diff is wiki-relevant is the close-out wiki check's call (`scripts/wiki_relevance.py`), not decided here. |
| 17 | `evals/README.md` (lines naming `llm_calls.jsonl`) | no change | Names the file and join keys (`run_id`, `trace_id`, `judge_request_id`), not the row's optional fields. |
| 18 | `docs/governance/enforcement.md`, `docs/governance/metrics.md:103` | no change | Neither enumerates call-log fields (`git grep -n llm_calls` shows only a latency / cost source note in `metrics.md`). |
| 19 | `docs/dev/eval-redesign-design.md:401` | no change | Design record of the five `parse_outcome` values; the value set does not change. The new field is recorded in the item and the changelog. |
| 20 | `CHANGELOG.md` | update | Product-visible telemetry change under `[Unreleased]`; recent entries (item 181's parse outcome, `CHANGELOG.md:310-320`) do the same. |
| 21 | `docs/dev/work/items/0203-call-log-omits-why-a-reply-was-rejected.md`, `docs/dev/diagnosis/extraction-retry-rate.md` | update / no change | Item gets an `## Updates` entry; the diagnosis is an evidence record of 2026-12-09 and is not edited. |
| 22 | `tests/test_call_record_identity.py` | update | Home of the `parse_outcome` tests; the new red tests go here. Existing assertions (`"parse_outcome" not in row`, outcome lists) stay valid. |
| 23 | `tests/test_golden_reachability.py:252` | no change | Set-inclusion on first-try rows; a new key does not affect it. |
| 24 | `tests/conftest.py:33,41` autouse `LOG_PATH` redirect; ~20 tests that patch `_emit_call_log` | no change | They capture or redirect the row; none compares a whole row's key set. |
| 25 | `evals/TUNING_LOG.md:267` | no change | Human-read prose about retry counts. |
| 26 | `static/app.js` retry handlers | no change | They render the `("retry", reason)` event text, which is unchanged. |

---

## Deferred

- **Reply text or a snippet of it is not recorded.** Item 203 forbids it; the field holds field paths, pydantic error codes, the guard name and handle ids only. Which wording led to a leak stays unrecoverable by design.
- **Showing the field on the dashboard** is not asked for and is not built. The row carries it for a reader of the JSONL.
- **A rejection on a send-failure row** is not recorded: there was no reply to judge (`parse_outcome` is absent there too).
- **Item 203's two "not examined" observations** (0 cache tokens on retries; pair fixtures possibly shipping no handles) are separate looks, filed in the item; this branch does not touch them.

---

## Verification

- Red tests first in `tests/test_call_record_identity.py`: a leak on both the streaming and non-streaming loop, a JSON decode failure, an ordinary missing-key failure, soft-leak and refused rows, an accepted-after-retry row with no key, and a privacy test that no fragment of the fake reply's prose appears in the serialised row.
- A missed reader would surface in the readers' own tests: `tests/test_call_record_identity.py`, `tests/test_golden_reachability.py`, the dashboard tests (`tests/test_dashboard*.py`), `tests/test_eval_runner.py`, `tests/test_eval_catalog.py`, and `tests/test_handle_guard.py` for the guard.
- `python -m scripts.prompt_lock` check (no prompt changed), and `tests/test_doc_links.py` for the docs touched.
