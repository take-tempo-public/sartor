# Run loop-2026-12-18, unit closeout

Branch `chore/run-loop-2026-12-18`. The run's brief is `docs/dev/diagnosis/run-loop-2026-12-18.md`.

This entry is the run record. The final status of `closeout` is the pull request's CI (`green` in the queue's
event); the exported queue in this branch holds `closeout` at `gated`, because it is committed before the push.

## The run

Attempt 1 stopped 1.1 minutes in (brief, "Attempt 1, stopped"; queue kept as `attempt-1.queue.json`). The restart
session added `65245a1d` and `4ba4f89b` (the `run_loop.py` preflight) and re-initialised the queue. Attempt 2: four
units and this one, on one branch, started by `scripts/run_loop.py` in queue order (times UTC, from the live
queue's events and `logs/runs/loop-2026-12-18/loop.log`, which is not committed).

| Unit | Status | Head | Started | Marked | Entry |
|---|---|---|---|---|---|
| `u177b` | done | `f191d900` | 19:42:29 | 19:58:19 | `u177b.md` |
| `i264` | done | `ee31cb80` | 19:58:29 | 20:45:14 | `i264.md` |
| `motion` | done | `72eb97df` | 20:45:26 | 21:01:57 | `motion.md` |
| `reclass` | done | `7416d91a` | 21:02:08 | 21:13:08 | `reclass.md` |
| `closeout` | see the queue | | 21:13:24 | | this file |

**The four units' fast-gate lines.** Each unit put them in its card, and each card replaced the one before, so the
queue keeps only reclass's. The other three are quoted from the `run_queue.py card` command in each unit's session
transcript (`logs/runs/loop-2026-12-18/<unit>.jsonl`, read by `grep -o 'run_queue.py card [^}]*'`):

- u177b: "gate --result: PASSED on this tree -- exit 0, failed step None, finished 2026-12-17T11:58:05-0800, HEAD
  f191d90". Free memory at gate start 2.4 GB (its entry).
- i264: "gate --result: PASSED on this tree -- exit 0, failed step None, finished 2026-12-17T12:44:59-0800, HEAD
  ee31cb8". Its first fast gate, on `08b44d30`, failed (its entry, "Stops"). Free memory at the second gate's start
  2.41 GB.
- motion: "gate --result: PASSED on this tree -- exit 0, failed step None, finished 2026-12-17T13:01:39-0800, HEAD
  72eb97d". Free memory 3.11 GB.
- reclass (the live card): "gate --result: PASSED on this tree -- exit 0, failed step None, finished
  2026-12-17T13:13:00-0800, HEAD 7416d91". Free memory 3.39 GB.

In short, from the entries:
- **u177b**: six doc scripts import as `python -m` (test red first: 6 `ModuleNotFoundError`); `evals/README.md`
  rubric heading, table and `--subset` row say seven. Item 177 status unchanged.
- **i264**: item 236 filed; three fixes, each red first; the seeded-school case `xfail(strict=True,
  raises=AssertionError)`. One step wider than the brief, stated in its entry: a PUT retire is refused too.
- **motion**: item 237 filed and closed; five sites, not four (`goHome`'s `window.scrollTo`, found by its source
  check). UX test 5/5 alone, 23 passed beside its neighbours.
- **reclass**: ten items `blocked`; 171 re-measured at 20 PRs, 217 at 311 alerts (48 high); board Open 10 / 10.

## What closeout did

1. Read the four entries and recovered the cards (above). CHANGELOG under `[Unreleased]`: item 236's three fixes,
   item 237's reduced-motion scrolls, and the restart's `run_loop.py` preflight (developer tooling; the brief did not
   list it, but it is in this pull request's diff and had no entry). u177b's fix is not user-visible: instead of a
   new entry, the existing item-177 entry's "listed, not fixed" sentence now says run `loop-2026-12-18` fixed them.
   Commit `707a392d`.
2. Wiki pass, scoped to `35a5cdfd..7416d91a` (`git diff main...HEAD`). Twelve wiki-relevant paths. One edit:
   `pages/education-degree-field-rendering.md` cited `career_assets.py:104-106`, already stale on `main` (the check
   sat at 111) and moved again by i264; re-anchored to `:150-152` and `:245-247` by hand, no scribe. A fresh
   `wiki-grounding-auditor`: 6 SUPPORTED / 0 DRIFTED / 0 UNSUPPORTED. `wiki_cites.py --base HEAD --strict-removed`:
   "OK (0 violation(s), 0 removed cite(s) listed)". The rest verified no-edit (reasons in `docs/wiki/log.md`).
   Coverage: "wiki_freshness record: appended 12 path(s) at 7416d91a". Commit `707a392d`.
3. This record and the handoff `docs/dev/handoffs/run-loop-2026-12-18.md` (stamped at `707a392d1b2e`;
   `verify_doc_template ... --event generated`: "generated (fingerprint 67a1de321814)"), with its ledger file,
   committed before the full gate, as the brief's step 4 and the orientation §4 step 1 order.
4. Full gate, `mark closeout gated`, the gate lines below, `run_queue.py export`, push, pull request, `ci_wait`,
   `mark green`. `run_queue.py close` is left to the loop (`close_run`, which the loop calls when every unit
   finished; the orientation says a unit never runs it, the brief's step 6 lists it; it is idempotent either way).

## Gate

Added after the full gate (§4 step 1 allows only these lines and the export after it).

`python -m scripts.gate` (full), started on `2af39f2a` with 2.79 GB free physical memory
(`Win32_OperatingSystem.FreePhysicalMemory`):
- non-UX: "5323 passed, 12 skipped, 1 xfailed in 490.29s";
- UX: "222 passed, 5336 deselected in 564.78s"; pre-drain "2 stall(s) in 115 reach(es), 32.0 s waiting". The log
  does not name the two tests; last night's gate had the same count, both in the tests that stall on purpose. Not
  verified for this run; CI's `ci_wait` judges unintended stalls;
- "gate: all steps passed."

`gate --result`: "PASSED on this tree -- exit 0, failed step None, finished 2026-12-17T13:37:05-0800, HEAD 2af39f2".
`mark closeout gated`: "closeout: gated @2af39f2a". The pull request number and the CI verdict are in the queue's
`green` event and the card, not here: nothing is committed after the push.

## Stops and refusals

- The item-87 witness paused the first Edit after the prompt once, and once more after the auditor's hand-back
  re-armed it; each re-run as designed. No other refusal.
- No unit parked or stopped in attempt 2. No memory stop.

## Not seen

- The units' gate lines other than reclass's were read from session transcripts, not from the queue; the `done`
  marks (which `run_queue.py` refuses without a fast pass on the tree) are the queue's own evidence.
- `docs/dev/diagnosis/b1-education-render.md:352-353` holds the same stale `career_assets.py` anchors the auditor
  reported; a record, not rewritten.
- The full UX tier ran only in this unit's full gate; no unit ran it.
