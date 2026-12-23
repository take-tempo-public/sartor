# Run a2-guards, unit closeout: the run record

Branch `chore/run-a2-guards`, cut from `main` `17017b75`. Session `8ac950d2-39ed-477e-b185-17c9f4ee16e5`. The run's
brief is `docs/dev/diagnosis/run-a2-guards.md`; the approved plan governs on conflict. Dates in this run's entries
are UTC where they follow a ledger timestamp; the owner's local date for the close-out is 2026-12-22.

## Units

| # | Unit | Item | Outcome | Entry |
|---|---|---|---|---|
| 1 | dispatch227 | 227 | Done. Both dispatchers isolate each guard and block on a guard's own error. Closed. | `dispatch227.md` |
| 2 | heredoc229 | 229 | Done as a documented limit: the owner accepted the seventh over-block after three rounds of ways past. Closed. | `heredoc229.md` |
| 3 | quote53 | 53 | Done. Fixed red-first. Closed. | `quote53.md` |
| 4 | commit226 | 226 | Done. Renames seen; one shared commit pattern (the owner's follow-on, recorded in `wiki245.md`). Closed. | `commit226.md` |
| 5 | witness169 | 169 | Done in part: hand-backs and task notifications no longer arm the pause; a cron firing still does; two shapes unseen. Stays `watching`. | `witness169.md` |
| 6 | precompact234 | 234 | Done. The owner picked the transcript check. Seen reading the right branch live. Closed. | `precompact234.md` |
| 7 | wiki245 | 245 | Done. Closed in its unit. | `wiki245.md` |
| 8 | record206 | 206 | Done, after a stop. The guard, the pre-commit check and the gate's branch check. The owner changed the ledger rule on evidence. Item 206 to `watching` (the quote check). | `record206.md` |
| 9 | stub77 | 77 | Done. A runtime tripwire, not the brief's static check. Closed in its unit. | `stub77.md` |
| 10 | exit4docs | 224 | Done. Exit 4 in step 4, both copies. Item 224 stays open. | `exit4docs.md` |
| 11 | closeout | | This entry. | |

## What the owner decided during the run (quoted in the unit entries and on the items)

- The sitting's answers, in the plan. Unit 2: "accept the over-block as a limit". Units' gate: "1" (every unit's
  gate is the close-out's full gate). Unit 6: "Transcript check (Recommended)". After unit 7: "add the shared commit
  pattern then proceed to unit 8". Then "run as far as you can without me. i'm afk".
- Unit 8: "yes, read the three ledger diffs", then "yes, change the ledger rule and resume unit 8".
- Close-out status calls: "Close all four (Recommended)" (227, 229, 53, 226); 169 "Keep watching (Recommended)";
  234 "Close it (Recommended)"; 206 "Watching (Recommended)".

## Stops

- **Unit 8, a hook refusal.** `block-merge-to-main` refused a read-only loop over `git merge-base`; its message named
  no way through that was the session's. The unit stopped for the owner; units 9 and 10 went on. Filed as item 249.
- **Memory, three times.** The harness stopped a background browser-suite run at 31% and a background full gate in
  its first minute, each "because the system is running low on memory" with the session idle; free memory read 2.6
  to 2.9 GB each time. Each time: no orphaned process of the session's, a 10-minute wait, one retry. The
  browser-suite retry was run in the foreground in four parts.

## Gates

- At `28680992`: stopped by the harness (above); the retry **failed**, `2 failed, 5619 passed`, on two registry
  checks tripped by this run's own new files (a fan-in threshold and the reviewed list of directory walks). Fixed in
  `378f4031`. The harness's task notification called that failed run "exit code 0"; the gate's own result said
  exit 1.
- At `378f4031`: `python -m scripts.gate --result` said `PASSED on this tree -- exit 0, failed step None, finished
  2026-12-22T19:06:39-0800`. 5621 passed in the non-browser tier, 222 in the browser tier. **Stale since:** unit 8's
  resumption and the close-out's commits came after it.
- The close-out's final gate is run after the handoff commit; its result is in the pull request and in the
  session's last message, not here, since writing it here would change the tree it binds.

## Two mistakes of the session's, recorded

- Two tests of unit 8's resumption named a file the fixture does not hold, so their first "red" was the test's own
  assertion. Found when they kept failing after the fix; corrected, then shown red against the old code in a scratch
  worktree.
- Commit `d6f52542` went in with `work_items check` failing (two new items' summaries over the 120-character cap),
  because the command chained the commit after the failed check with `;`. Repaired in `5f2adb23`. Nothing refused
  that commit: see the handoff's recurrences section.

## Left for the owner

Listed in full in the handoff, `docs/dev/handoffs/chore-run-a2-guards.md`, part 1.
