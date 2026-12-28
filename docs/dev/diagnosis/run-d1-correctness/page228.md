# Run d1-correctness, unit page228

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.
Item 228, closed; item 64, answered and not reopened. No paid call; no schema, migration, prompt, golden cell or guard
changed.

## The trace

After "Start new tailoring" the rail is locked until the next analysis, which replaces the application id. Two paths
outside the rail still used the old one. Each was observed in a browser, after a real analysis:

- Selecting the same profile again reloads the template picker, and its preview was
  `GET /api/applications/1/preview?template_id=1`, answered 200.
- "Skip to Compose" saves its answers, then asks for recommendations. With a new run started in between, it sent
  `POST /api/applications/1/recommend`, answered 400, because the context path was already empty.

No write that succeeded was found. "Mark submitted" needs only the id, but its panel is step 6, which is locked.

## What changed

- `static/app.js:_resetRunState` clears `_composeApplicationId` beside `lastContextPath`. `onUserSelect` calls the same
  function, so its own two lines are gone.
- The comment on the hold guard in `_fireRecommendThenCompose` said no live path to its state was known. It now names one.
- `tests/ux/serving.py`: the browser suite's server waits for its own requests (see item 223 below).
- New file `test_20261228_new_run_drops_application_handle.py`, one test for each path.
- Two clicks on Create: `test_two_clicks_on_create_send_one_request` holds the first request while the second click lands.
- A real run then a switch: `test_switching_after_a_real_run_leaves_nothing_of_it` goes through Analyze and Compose.
- The early wait: the delete test takes the settle mark off first, so only the delete's own selection can set it. The mark
  was seen present before any delete.

## Consumers (C-10), listed before the edit

`static/app.js` is not a gated surface. `_resetRunState` has two callers, `startNewTailoring` and `onUserSelect`.
`git grep _composeApplicationId` gave every reader in `static/`, with none in `templates/`, `ui_pages/` or `scripts/`.
Setters: the analysis answer, the resume, and the profile switch. Every reader checks for null, or uses the profile's own
preview when it is null (`_refreshLivePreview`). A profile switch already put the page in that state.

## Red first, then the fix

```text
E   AssertionError: assert ['POST applic.../1/recommend'] == []
```

The preview test failed too; its server log shows the application route above. With the change both pass. The other
tests cover code that was already right, so each was run against a deliberate break: without the in-flight check,
`assert 2 == 1` (requests sent); with the switch's reset turned off, the real-run test and the delete test both failed on
the handles.

## Item 223's teardown failure, seen here and its cause shown

Looping the three files failed a teardown in 6 of 22 runs, always in a test whose body passed: `this test tried to open the
checkout's own database 1 time(s) ... (item 219)`. A temporary recorder at the refused connect named who made it, 3 of 3:

```text
REFUSED thread=Thread-109 (process_request_thread) request=GET /api/users/leftover_new_228/pending-counts?
REFUSED thread=Thread-110 (process_request_thread) request=GET /api/users/leftover_new_228/corpus/merge-suggestions?limit=25&offset=0
REFUSED thread=Thread-232 (process_request_thread) request=GET /api/users/switch_two_133/preview?template_id=1
```

These are server threads still answering a request when `ux_app` puts the database path back. The first two come from this
unit's create test; the third from a test that was already there. The failure can land on the next test.

`tests/ux/serving.py` now holds the suite's server, and its exit waits for the request threads, at most 5 seconds in all.
The page is closed before that, so no new request can start. `tests/test_ux_server_drain.py` tests it without a browser;
with the wait taken out it fails on `assert False`. Item 223 (the path into `Config`) is not touched and keeps its
status: its product change is still run E's.

With the wait, the three files passed 20 of 20 runs as whole files, reruns off, in the same time as before (about 34 s).
The whole browser tier passed once with it: `233 passed, 6423 deselected in 761.09s`, no rerun, and only the two stalls made on
purpose. The fast gate does not run that tier.

## Found, not fixed, no item filed (the board is at its ceiling)

1. **An undecided refinement proposal survives into the next run.** `startNewTailoring` does not clear
   `_composeLoopbackNote` or `_composeRefinementProposal`; only a profile switch does. Observed: with both set by hand,
   then a new run and a second real analysis, Compose for application 2 showed the first run's proposal with its Accept
   button. By reading, Accept posts it to the new application. The way there needs no race: refine at step 6, leave the
   proposal undecided, start a new run. The likely fix is to move those two lines into `_resetRunState`.
2. **A generate that answers late lands in whatever is on the page.** Observed with a held request: after a switch from
   profile A to profile B, A's finished run opened step 6 with B selected. A new run started mid-generate does the same.
   This is older than this unit.

## Limits

- **This unit changes case 2 for a new run.** Before, the late generate brought the old run back whole. Now it comes back
  without its application id: by reading, no styled preview and no "Mark submitted", and Compose says to run ANALYZE.
  A profile switch already behaved this way.
- A new run started mid-analysis has the same shape: the late answer sets both handles. Read, not run.
- `_resetRunState` does not clear the cover letter's editor. Read, not run.

## Stops and refusals

`block-long-bash-command` refused one command that wrote this entry. Its message names the Write tool, which was used.

## Not seen

- The refinement in finding 1 driven from step 6, and its Accept clicked: the two variables were set by hand.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
