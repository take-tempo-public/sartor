# Diagnosis — concurrent appends to the call log lose rows

> **Purpose:** the evidence record for item 208: what was seen when several writers append to
> `logs/llm_calls.jsonl` at once, before and after a lock around the append.
> **Audience:** `dev` — whoever next touches `analyzer._emit_call_log` or reads spend from the log.
> **Authoritative for:** the measurements below, on one Windows machine, on 2026-12-13.

> **Status:** the loss is reproduced on demand, by processes and by threads. The mechanism under
> "Inferred" is not proven. The fix is judged by the reproduction, not by the mechanism.
> **Branch:** `fix/call-log-append-lock`

---

## Symptom

Rows are missing from `logs/llm_calls.jsonl` when more than one writer appends at the same time.
Spend is read from that file. Item 208 recorded it on 2026-12-11 from a scratch script that no
longer exists: 3 processes writing 3,000 rows each kept 7,383 of 9,000, with 43 torn lines.

---

## Observed

- **O-1. The log has one writer.** `analyzer.py:1038-1046`, `_emit_call_log`, at `e7895fa0`:

  ```python
  LOG_DIR.mkdir(parents=True, exist_ok=True)
  with LOG_PATH.open("a", encoding="utf-8") as f:
      f.write(json.dumps(record) + "\n")
  ```

  A search of the tree outside `tests/` and `docs/` for `llm_calls.jsonl`, `LOG_PATH` and an
  append-mode `open` finds no other writer of this file. The other append-mode opens are
  `evals/runner.py:1997` (an eval results file) and three ledger shards under
  `scripts/enforcement/` and `scripts/verify_doc_template.py:332`.

- **O-2. Three processes lose rows, three runs of three.** The reproduction is
  `tests/test_call_log_concurrent_append.py::test_three_processes_appending_at_once_keep_every_row`
  (3 child processes, 400 rows each, released together), run against the writer in O-1:

  ```
  run 1: 3 writers x 400 rows: kept 1086 of 1200, 0 torn line(s), 114 missing, 0 written twice
  run 2: 3 writers x 400 rows: kept 1098 of 1200, 0 torn line(s), 102 missing, 0 written twice
  run 3: 3 writers x 400 rows: kept 1076 of 1200, 0 torn line(s), 124 missing, 0 written twice
  ```

- **O-3. Threads in one process lose rows too.** Item 208 listed this as not tested.
  `tests/test_call_log_concurrent_append.py::test_threads_in_one_process_appending_at_once_keep_every_row`
  (8 threads, 150 rows each), same three runs:

  ```
  run 1: 8 writers x 150 rows: kept 1153 of 1200, 0 torn line(s), 47 missing, 0 written twice
  run 2: 8 writers x 150 rows: kept 1154 of 1200, 0 torn line(s), 46 missing, 0 written twice
  run 3: 8 writers x 150 rows: kept 1164 of 1200, 0 torn line(s), 36 missing, 0 written twice
  ```

- **O-4. No torn line in these runs.** Every row in the reproduction has the same length. Item
  208's table records torn lines (43 and 174) from rows written by its own script, whose row
  lengths are not recorded.

- **O-5. What one append writes today.** The file is opened in text mode, so on Windows each row
  ends in a carriage return and a line feed.
  `tests/test_call_log_concurrent_append.py::test_a_row_is_one_line_ending_in_the_platform_newline`
  passes against the writer in O-1 and pins those bytes.

---

## Falsified

Nothing yet.

---

## Inferred

**Not proven.** On Windows the C runtime implements append mode as a seek to the end followed by a
write, two steps with nothing holding the file between them. Two writers that both seek before
either writes put their rows at the same offset, and the second overwrites the first. Rows of
equal length would then vanish whole (O-2, O-3: missing, never torn), and rows of unequal length
would leave torn lines (item 208's table). This fits what was seen and was not observed directly:
no run recorded the offsets.

What would show it: logging each write's offset and length and finding two writes at one offset.
It is not needed to judge the fix. A lock held across the seek and the write removes the loss or
it does not, and the reproduction says which.

---

## The fix and its measurements

Recorded under "Updates" below once built.

---

## Not known

- The loss rate at real pace. The reproduction writes as fast as it can. A real run writes a row
  every few seconds.
- Linux and macOS. Only Windows was run locally. CI runs the same tests on Linux.

---

## Updates
