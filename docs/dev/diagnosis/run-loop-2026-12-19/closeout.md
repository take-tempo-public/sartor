# Run loop-2026-12-19, unit closeout

Branch `chore/run-loop-2026-12-19`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-19.md`.

This entry is the run record. The final status of `closeout` is the pull request's CI (`green` in the queue's
event); the exported queue in this branch holds `closeout` at `gated`, because it is committed before the push.

## The run

Run A1 of the alpha-readiness program. The sitting (session `bbbff93d`, 2026-12-20) merged PR #293 as `4ce70185` on
`ci_wait` exit 0 (the plan's answer 1), made the run-start commit and set up the queue. Eight units and this one, on
one branch, started by `scripts/run_loop.py` in queue order. Times UTC, from `logs/runs/loop-2026-12-19/loop.log`
(not committed); every unit's loop exit was 0.

| Unit | Status | Head | Started | Marked | Minutes | Entry |
|---|---|---|---|---|---|---|
| `picks` | done | `223050db` | 03:32:06 | 03:54:30 | 22.4 | `picks.md` |
| `closes` | done | `80730320` | 03:54:31 | 04:17:34 | 23.1 | `closes.md` |
| `limits` | done | `ddb7e65a` | 04:17:34 | 04:39:29 | 21.9 | `limits.md` |
| `file` | done | `4bbd4e06` | 04:39:29 | 04:55:59 | 16.5 | `file.md` |
| `tools1` | done | `be4c2b5b` | 04:56:00 | 05:18:51 | 22.9 | `tools1.md` |
| `tools2` | done | `4a1475e6` | 05:18:52 | 05:37:50 | 19.0 | `tools2.md` |
| `tools3` | done | `7549198e` | 05:37:50 | 06:16:06 | 38.3 | `tools3.md` |
| `wiki98` | done | `d0c0aa2a` | 06:16:07 | 06:36:22 | 20.3 | `wiki98.md` |
| `closeout` | see the queue | | 06:36:22 | | | this file |

**The units' fast-gate lines.** The queue keeps every card from `tools2` on (`tools3` built the history; earlier
cards were overwritten by design then). The first five are read from each unit's session transcript
(`logs/runs/loop-2026-12-19/<unit>.jsonl`, `grep -ao 'PASSED on this tree -- exit 0, failed step None, finished
[0-9T:-]*, HEAD [0-9a-f]*'`); free memory is from each entry:

| Unit | `gate --result --fast` | Non-UX tier | Free at start |
|---|---|---|---|
| `picks` | finished 2026-12-20T19:54:07-0800, HEAD 223050d | 5323 passed, 12 skipped, 1 xfailed in 756.12s | 2.6 GB |
| `closes` | finished 2026-12-20T20:16:57-0800, HEAD 8073032 | 5323 passed, 12 skipped, 1 xfailed in 528.24s | 3.20 GB |
| `limits` | finished 2026-12-20T20:38:42-0800, HEAD ddb7e65 | 5325 passed, 12 skipped, 1 xfailed in 509.51s | 3.33 GB |
| `file` | finished 2026-12-20T20:55:26-0800, HEAD 4bbd4e0 | 5325 passed, 12 skipped, 1 xfailed in 506.02s | 3.13 GB |
| `tools1` | finished 2026-12-20T21:18:17-0800, HEAD be4c2b5 | 5336 passed, 12 skipped, 1 xfailed in 531.24s | 2.96 GB |
| `tools2` (card) | finished 2026-12-20T21:37:09-0800, HEAD 4a1475e | 5347 passed, 12 skipped, 1 xfailed in 515 s | 2.92 GB |
| `tools3` (card) | finished 2026-12-20T22:15:35-0800, HEAD 7549198 | 5359 passed, 12 skipped, 1 xfailed in 666 s | 2.10 GB |
| `wiki98` (card) | finished 2026-12-20T22:35:54-0800, HEAD d0c0aa2 | 5362 passed, 12 skipped, 1 xfailed in 568 s | 2.84 GB |

Every line reads "PASSED on this tree -- exit 0, failed step None". `tools3`'s first fast gate failed on its own new
test and was fixed before `done` (its entry, "Stops and refusals"). No unit parked or stopped; no memory stop.

In short, from the entries:
- **picks**: the owner's picks recorded on 77 items, insertions only; three mappings stated as inference.
- **closes**: 2, 46, 56, 60, 65, 85, 139, 218 closed (`a1-b-fixed`), each test seen red with the fix undone in
  memory (60's red cited from its record).
- **limits**: 48, 67, 70, 73, 81, 83, 221 closed as accepted limits; `ci.yml`'s browser job `timeout-minutes: 30`
  (red first); the merge guard's sixth over-block documented; a seventh found and left for the owner.
- **file**: items 238 to 244 from the 2026-12-18 handoff's lines (`a1-b-file`); Updates on 236 and 237.
- **tools1**: item 82 (one header population) and item 242 (a user item's close needs the owner's word), red first.
- **tools2**: item 79 closed (`gh` read retries, safe prints); item 224's half: a non-`main` base exits 4.
- **tools3**: items 49 and 47 closed; `app.py` names `threaded=True`; `run_queue.py` keeps every card.
- **wiki98**: item 98 closed (the guard's message); item 245 filed; the paid-run rule (`a2-calib`) written.

## What closeout did

1. Read the eight entries and the cards, and recovered the earlier gate lines (above). CHANGELOG under
   `[Unreleased]`: six entries (item 49's PDF render; `ci_wait`, items 79 and 224; the merge guard's message, item
   98; the board header and the user-owned close, items 82 and 242; the browser job's time limit, item 48; and one
   for the smaller tooling and the board work). The existing item-98 ledger entry's "Not changed yet" sentence now
   says this run changed the guard's wording and the reminder's is item 245.
2. Wiki pass, scoped to `origin/main...HEAD` (`4ce70185`, whose tree is `2fad5753`'s, to `d0c0aa2a`). Twelve
   wiki-relevant paths. The wiki cites these files by symbol, not line, so no cite moved
   (a scratch script mapping every `path:line` cite through the diff's hunks found none). Three passages edited by
   the orchestrator, no scribe: `document-rendering.md`'s `.pdf` section (it said `render_pdf` writes a temp file
   beside the template, false since item 49), and `code-module-map.md`'s `work_items.py` row (items 242, 82) and
   `ci_wait.py` row (items 224, 79), both incomplete, the two rows unit `tools1` and `tools2` left for this pass.
   Auditor results and the rest are in `docs/wiki/log.md`'s entry for this branch.
3. Filed what the units left for the close-out: item 246 (the orientation names no gate-launch method; unit
   `limits`), and an Updates entry on item 229 (the seventh over-block, unit `limits`). Board after `board --write`:
   `Open 8 / 10 ceiling | Blocked 29 | Deferred 13 | Watching 44 | Epics 7 | Closed 152`.
4. This record and the handoff `docs/dev/handoffs/run-loop-2026-12-19.md`, committed before the full gate.
5. Then the full gate, `mark closeout gated`, the gate lines below, `run_queue.py export`, push, pull request,
   `ci_wait`, `mark green`.

## Gate

Free memory just before the full gate: 2.8 GB (`scripts.gate._available_memory_gb`). The result lines are added
below after the gate (orientation §4 step 1 allows only them and the queue export after it).

`python -m scripts.gate` (full), started on `cd05b338`:
- non-UX: "5362 passed, 12 skipped, 1 xfailed in 570.02s (0:09:30)";
- UX: "222 passed, 5375 deselected in 725.67s (0:12:05)"; pre-drain "2 stall(s) in 115 reach(es), 23.1 s waiting".
  The log does not name the two tests; the last two runs' gates had the same count. CI's `ci_wait` judges unintended
  stalls;
- "gate: all steps passed."

`gate --result`: "PASSED on this tree -- exit 0, failed step None, finished 2026-12-20T23:09:44-0800, HEAD cd05b33".
`mark closeout gated`: "closeout: gated @cd05b338". The pull request number and the CI verdict are in the queue's
`green` event and the card, not here: nothing is committed after the push.

## Found while reading, not acted on

- **The brief's `a1-b-drop` list is not the program doc's.** The brief lists handoff lines 11, 21, 23's scroll part,
  36's settled picks, 39, 41 and 67. The program doc's table "The handoff lines" drops 11, 21, 23 (its scroll part),
  36 (its settled picks) and 41 on `a1-b-drop`, and routes 39 to `a1-privacy` (run M) and 67 to memory (run M,
  `a1-7`). The handoff follows the doc.
- Unit `tools2`'s deferral stands: `docs/dev/maintainer-lane.md:79` and its verbatim copy in the handoff template do
  not list exit 4. This run's handoff is written from the template as it is; the edit is the owner's (part 1).

## Stops and refusals

- The item-87 witness paused the first Edit after the prompt once, and once more after the auditor's hand-back
  re-armed it (item 169); each re-run as designed. No other refusal.

## Not seen

- The first five units' gate lines come from session transcripts, not the queue; the `done` marks (which
  `run_queue.py` refuses without a fast pass on the tree) are the queue's own evidence.
- The UX tier ran only in this unit's full gate; no unit ran it, so `limits`' docstring edits to
  `ui_pages/prior_apps.py` and `tests/ux/flows/test_output_surface_seeded.py` were first exercised there.
- `ci.yml`'s new `timeout-minutes` and `ci_wait`'s retries are first met by this unit's pull request.
- The decisions page: not read.
