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

Under "Updates" below.

---

## Not known

- The loss rate at real pace. The reproduction writes as fast as it can. A real run writes a row
  every few seconds.
- Linux and macOS. Only Windows was run locally. CI runs the same tests on Linux.

---

## Updates

### 2026-12-13 — the lock, on `fix/call-log-append-lock`

**Consumers, listed before the edit.** `analyzer.py` is on the acknowledged-not-gated list in
`scripts/enforcement/blast_radius.py`, so no blast-radius dossier is required; the list is here.

- Writers of the log: one, `analyzer._emit_call_log` (O-1). Changed.
- Readers that open the file while it may be written: `dashboard/routes.py:55` (`LLM_LOG`),
  `evals/runner.py:623-694` (size, then a binary read from an offset), `evals/golden_author.py:448-464`
  (the same shape), `evals/corpus_drafting_probe.py:119`, `evals/eval_catalog.py:361`,
  `scripts/perf_baseline.py:30`, `scripts/smoke_phase_b1.py:205`. Not changed. What they need from
  the writer is that a row's bytes are unchanged and that a read is never refused; both are pinned
  by tests below.
- Tests that replace `analyzer.LOG_PATH`: unaffected, the function still reads the module
  attribute at call time.

**What was built** (`analyzer.py`, `_lock_call_log`, `_unlock_call_log`, `_emit_call_log`):

- The row is encoded first, then the file is opened for append and written with one `os.write`,
  inside a lock taken on that same handle: a one-byte range lock at offset 2^40 on Windows
  (`msvcrt.locking`), `flock` elsewhere. No sidecar file. Standard library only.
- The lock is asked for without blocking, with a backoff from 0.5 ms to 20 ms, for up to 10 s.
  If it is not got, the row is written without it.
- Only "someone else holds it" is waited on (`EACCES`, `EAGAIN`, `EWOULDBLOCK`). Any other error
  from the lock call means it cannot work here, and the row is written at once.
- After either failure the lock is skipped for 60 s (`_LOG_LOCK_RETRY_AFTER_S`), so a stuck
  holder or an unlockable disk costs one wait and not one per call. The append runs inside each
  LLM call's `finally`.
- A short write is finished in a loop under the lock.
- The bytes of a row are what text mode wrote before: the JSON, then the platform's line ending.
- One behaviour change besides the lock: a record that cannot be encoded as JSON no longer leaves
  an empty file behind, because the encoding now happens before the open.

**Seen with the lock** (`tests/test_call_log_concurrent_append.py`, eleven tests, three runs of
the final code):

```
run 1: 11 passed in 4.97s
run 2: 11 passed in 4.63s
run 3: 11 passed in 4.70s
```

The two reproductions (O-2, O-3) keep 1,200 of 1,200 rows in each run.

**Mutation check, nine mutants of the writer:**

```
[lock never taken] exit=1 -> KILLED
[lock never released] exit=0 -> SURVIVED
[row dropped when the lock is not got] exit=1 -> KILLED
[short write not finished] exit=1 -> KILLED
[every error is contention] exit=1 -> KILLED
[no skip after a failure] exit=1 -> KILLED
[skip never runs out] exit=1 -> KILLED
[lock byte inside the file] exit=1 -> KILLED
[bare line feed] exit=1 -> KILLED
```

The survivor: the handle is closed straight after the write, and closing it releases the lock, so
no test can tell an explicit unlock from none. The explicit unlock is kept.

**Cost, one writer, no contention** (a scratch script, best of 3 runs of 3,000 appends of a
430-byte row, Windows):

```
first sample, before the review fixes:
old text-mode append: 504 us per append
new locked append   : 604 us per append
second sample, the final code:
old text-mode append: 613 us per append
new locked append   : 565 us per append
```

The two samples disagree in direction, so the lock's cost with one writer is inside the noise of
this measurement.

**Review.** One Sonnet subagent, told to refute; it ran the test file once and four scratch
scripts of its own. Fixed from its report: every `OSError` from the lock call was treated as
contention, so a lock that cannot work made each append wait the full 10 s (it measured 10.01 s
with `msvcrt.locking` patched to raise `EINVAL`); a short write was not finished; a test
docstring said "about a fifth" of rows were lost where the runs show about a tenth; a timing
assertion that could flake on a slow runner now counts sleeps; killed children are reaped; a
stale comment. Its own runs, not repeated by me: a seek to 2^40 and a lock there leave the file
its size and the write lands at the end; a second handle gets `PermissionError`; 8 processes of
300 rows kept every row with a longest lock wait of 35 ms.

**The tests do not tell the fix from no fix on Linux** (the reviewer's point, from reading): an
append-mode write is atomic there without a lock, so the two reproductions pass either way, and
`flock` is advisory, so the reader test cannot fail. The Windows run is the one that shows it.

**Not tested by me:** more than 3 processes or 8 threads; a log on a network share, where byte-range
locks and `flock` behave differently; the 10 s wait running out for real (the test shortens it to
0.2 s); Linux and macOS locally.

### 2026-12-13 — the local gate did not complete

**This branch's tree has not passed the quality gate.** `python -m scripts.gate` was started on the
staged tree and was stopped by the session harness part of the way through the default tier, with
the notice "stopped because the system is running low on memory". The notice says not to start it
again without being asked, and the owner was away, so it was not started again. No test had failed
in the part of the log that was written. Free physical memory read 3,171 MB of 16,103 MB just
after.

What was run in its place, in one process: the fifteen test files that use `_emit_call_log` or
this branch's fixtures (thirteen that name `_emit_call_log`, plus `tests/test_eval_run_identity.py`
and `tests/test_db_isolation.py`):

```
368 passed in 45.32s
```

`ruff check`, `ruff format` and `mypy` were run on `analyzer.py` and the test file only, and passed.
That is not the gate: the rest of the default tier, the whole-tree lint and type check, the doc
checks and the UX tier were not run on this tree. The branch is not pushed.
