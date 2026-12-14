```toml
schema = 1
id = 208
kind = "item"
title = "Separate processes appending to the call log lose and tear rows"
status = "closed"
resolution = "analyzer._emit_call_log takes a lock on the log file for each append (fix/call-log-append-lock). Gated locally on Windows with the later-run picks and merged as PR #268 (bd68f3c4). Closed on the owner's pick 2026-12-14. Not decided by this close: whether eval runs may now go wider than one worker (a paid run)."
verified_by = [
  "tests/test_call_log_concurrent_append.py::test_three_processes_appending_at_once_keep_every_row",
  "tests/test_call_log_concurrent_append.py::test_threads_in_one_process_appending_at_once_keep_every_row",
  "tests/test_call_log_concurrent_append.py::test_a_stuck_lock_holder_delays_one_row_and_loses_none",
]
decision_owner = "user"
branches = ["chore/board-picks-2026-12", "fix/call-log-append-lock", "chore/run-picks-2026-12-14"]
refs = [
  "analyzer.py:_emit_call_log",
  "docs/dev/handoffs/call-log-rejection-reason.md",
  "docs/dev/diagnosis/owner-options-2026-12.md",
]
summary = "3 processes appending 3000 rows each kept 7383 of 9000, 43 torn. Spend is read from this log; eval runs stay one-wide."
```

Filed on 2026-12-11 at the owner's direction. Found on 2026-12-10 by a free check before the golden-v1 calibration
run; first written down in `docs/dev/handoffs/call-log-rejection-reason.md`.

**Observed** (a scratch stress script that writes the way `analyzer._emit_call_log` does: open for append, one
write, close; on the owner's Windows machine)

| Processes | Rows written | Rows kept | Torn lines |
|---|---|---|---|
| 3 | 9000 | 7383 | 43 |
| 4 | 12000 | 9650 | 174 |

The script was in a session scratchpad and is not in the repo. It has to be rewritten before this can be re-measured.

**Why it matters**

- Spend is read from `logs/llm_calls.jsonl`. A lost row is unbilled-looking spend; a torn row is an unreadable one.
- It applies to any two processes writing the log at once: three eval workers, or one eval run beside a running app.
- It is why the calibration run used one worker and took 4.5 hours.

**Not known**

- The loss rate at real pace. The stress test wrote as fast as it could; a real run writes a row every few seconds,
  so the rate is far lower. It was not measured. The calibration run's own log had no unreadable row.
- Threads inside one process. Not tested. The app server is threaded.
- Other platforms. Only Windows was tested.

**Candidates, neither designed:** a lock around the append; one log file per process, merged on read. The second
changes what every reader of the log opens (the dashboard, `/sartor:bench`, the eval spend readers), so its
consumer list comes first.

## Updates

### 2026-12-11 -- filed on `chore/board-picks-2026-12`

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:20 UTC: "Fix with a file lock in a later run". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. Not built in this session; eval runs stay one worker wide until it is.

### 2026-12-13 -- the lock is built (`fix/call-log-append-lock`)

Owner, question dialog, 2026-12-13, on the overnight run's scope: "Item 208 call-log lock". Full record:
`docs/dev/diagnosis/call-log-append-lock.md`.

- **Reproduced first**, by a test now in the repo (`tests/test_call_log_concurrent_append.py`): 3 processes writing
  400 rows each kept 1,076 to 1,098 of 1,200; 8 threads in one process kept 1,153 to 1,164 of 1,200. Three runs of
  three red. The thread case answers this item's "not tested": threads lose rows too.
- **Built:** `analyzer._emit_call_log` takes a lock on the log's own handle for its one write. Standard library only,
  no sidecar file. With it the same tests keep 1,200 of 1,200, three runs of three. If the lock is not got in 10 s, or
  cannot work at all, the row is written without it and the lock is skipped for 60 s.
- **Cost:** not distinguishable from noise with one writer: 604 against 504 microseconds per append in one sample,
  565 against 613 in the next.
- **Review:** one Sonnet subagent, told to refute. Its main finding was real and is fixed: every lock error was
  treated as "someone holds it", so a lock that cannot work would have added the full 10 s wait to every call.
- **Not tested:** more writers than 3 processes or 8 threads; a network share; Linux and macOS locally; the loss rate
  at real pace, before or after.
- **What this does not decide:** whether eval runs may now go wider than one worker. The lock removes the loss this
  item measured. Nobody has run a multi-worker eval with it, and that is a paid run.
- **Status stays `open`.** The item is the owner's to close.
- **Not gated, not pushed.** The local gate was stopped by the session harness for low memory and was not started
  again with the owner away. The fifteen test files that use the writer passed in one process (`368 passed`). The
  branch is committed locally only. It needs a full `python -m scripts.gate` before it is pushed.

### 2026-12-14 -- closed on the owner's pick (`chore/run-picks-2026-12-14`)

Owner, question dialog, 2026-12-14: "Close item 208 when the lock merges". It merged as PR #268 (`bd68f3c4`): the local gate on the stack's tip
passed (`gate --result` PASSED; 4,954 passed, 11 skipped, UX 221 passed, no retries) and `ci_wait` exited 0. The
record is `docs/dev/diagnosis/unattended-run-2026-12-14.md`. Stated limit, unchanged: CI is Linux only, and there the
reproduction passes with or without the lock, so the Windows local gate is the evidence for the fix.
