```toml
schema = 1
id = 128
kind = "item"
title = "Stray python3.13 processes from earlier sessions left running"
status = "closed"
resolution = "Re-checked once on 2026-12-13: no python process older than the day remained. Closed on the owner's pick."
closure_exception = "Owner, decisions page pick saved 2026-12-13 07:14 UTC: 'Re-check once, then close'. No falsifiable artifact: the item records an observation of processes, not a defect with a fix."
decision_owner = "user"
branches = ["feat/docs-ia-design"]
refs = ["AGENTS.md"]
summary = "D1 close-out saw several python3.13 processes started 2026-09-18..25 (~0 MB), not that session's own."
```

**Observed.** At D1 close-out, `Get-Process` showed several `python3.13` processes started
between 2026-09-18 and 2026-09-25, each with about 0 MB working set. They weren't that
session's, so they were left for the owner. Ledger item 20 is the precedent for orphaned
processes causing a later test failure.

## Updates

### 2026-09-28 — filed on `feat/docs-split` (Epic D D2), carried from the D1 handoff

### 2026-10-02 — inventory (read-only, `chore/release-v1.1.0`)

`Get-CimInstance Win32_Process -Filter "Name like 'python%'"` found 13 stale processes, dated
2026-09-18 to 2026-10-01. Every one shows a 0 MB working set.
- 2× `security_reminder_hook.py`, the `security-guidance` plugin's hook.
- 11× one-line `python3 -c` stdin-JSON readers:
  - 9 print `tool_input.command`;
  - 1 prints `tool_input.file_path`;
  - 1 counts `is_wiki_relevant()` paths.

All of them read stdin, which fits a process blocked on a stdin that never reached EOF. **That
mechanism has not been verified:** parent liveness and pipe state weren't checked. Nothing was
killed.

### 2026-12-13 -- the owner's pick on the decisions page (`feat/first-run-account-name`)

Owner, decisions page, saved 2026-12-13 07:14 UTC: "Re-check once, then close". Recorded only: owner, question dialog, 2026-12-12, on picks that ask for work outside this run's four branches, "Record only (Recommended)". Nothing was done on this item in this run. The re-check and the close it asks for are the next run's.

### 2026-12-13 -- re-checked once and closed, on the owner's pick (`chore/board-picks-sweep`)

`Get-CimInstance Win32_Process -Filter "Name like 'python%'"` printed two processes, both started 2026-12-13 02:58
and both `python.exe -m isidium.store.client.cli mcp` from another project's environment (one the parent of the
other). No `python3 -c` stdin reader, no `security_reminder_hook.py`, nothing dated before today. The 13 processes
of the 2026-10-02 inventory are gone; what ended them was not established (a restart of the machine is the
likely cause, not checked). Nothing was killed in this session.

**Not established, and closed without it:** why those processes were left blocked on stdin in the first place.
If stray hook processes are seen again, that is a recurrence and wants a mechanism (C-11), not a new note.
