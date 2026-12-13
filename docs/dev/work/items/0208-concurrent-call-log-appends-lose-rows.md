```toml
schema = 1
id = 208
kind = "item"
title = "Separate processes appending to the call log lose and tear rows"
status = "open"
decision_owner = "user"
branches = ["chore/board-picks-2026-12"]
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
