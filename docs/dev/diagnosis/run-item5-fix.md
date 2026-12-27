# Run brief — item5-fix: the Annotate tab's lost grounding scores, and two leftovers of run B

> **Purpose:** the brief for run `item5-fix`: the fix for item 5's two faults, which run B reproduced and did not
> fix, plus two loose ends from run B's close-out. One run branch, one pull request, a close-out unit.
> **Audience:** `dev` — the units that run it, and the owner, who reads it after.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method and the stop rules. Each unit reads that plan, then its own section here. Each unit's log is its own entry
> file, `docs/dev/diagnosis/run-item5-fix/<unit>.md` (`python scripts/run_queue.py entry <unit>`). Units never
> edit this brief.

Run id `item5-fix`, branch `chore/run-item5-fix`. Written by session `19df8721` on 2026-12-27, at the sitting. The
method is [`../unattended-runs.md`](../unattended-runs.md), second method.

## Where every decision comes from

- **This sitting, 2026-12-27** (question dialogs): scope "Item 5 plus two small leftovers (Recommended)"; landing
  "Push and PR, you merge (Recommended)"; fix design "Both faults and the 409 (Recommended)"; method "Headless
  loop, you start it (Recommended)"; memory stop "Wait and retry once (Recommended)"; if the fix grows "Go on, add
  a failing test first".
- **Item 5's scope**, answered earlier and recorded on the item: fix it only if it still fails. It does
  ([`run-b-evalprep/repro5.md`](run-b-evalprep/repro5.md)).
- **Spend** was not offered at the sitting. No paid call.

## Limits for every unit of this run

- **No paid call.** No prompt or `PROMPT_VERSION` change. No golden cell, rubric or eval change.
- Nothing from part 1 of the handoff `docs/dev/handoffs/run-b-evalprep.md` (items 105, 41 and 194, the tiers).
- No fix for item 223's cause, and none for CodeQL alert 504.
- No tag, release workflow, version bump, Dependabot merge or schema migration. No edit to the plan gate or a
  guard.
- Records are not rewritten; a correction goes in `docs/dev/record-errata.md`.
- `done` needs `python -m scripts.gate --fast`; the full gate is the close-out's. The entry is committed before the
  gate.
- A hook refusal stops the unit, except a way through named in the refusal's own message. Two failed attempts park
  it. A gate stopped for low memory: wait 10 minutes, confirm nothing of the run's is running, retry once, then
  park. Free memory is recorded at every gate start.
- A test is red first, its failure line quoted in the entry, before the edit it covers.
- A unit that parks commits only its entry and leaves the tree clean. Only `closeout` writes the CHANGELOG, pushes,
  opens the pull request and waits for green. **Never a merge.**

## Units

### fix5 — item 5's two faults, and the 409

Read [`run-b-evalprep/repro5.md`](run-b-evalprep/repro5.md) first: it has the orderings that fail, the two
mechanisms as observed, and the proposed fix. The files are `blueprints/diagnostics.py`,
`dashboard/templates/dashboard.html`, `tests/test_annotation_routes.py` and
`tests/ux/regression/test_20261226_grounding_score_persistence.py`. None is on the gated-surface list
(`scripts/enforcement/blast_radius.py`); list the consumers of each route's answers in the entry before the first
edit all the same.

- **Fault 1, Save then Score locks the fixture.** In `annotation_score_grounding`: when the annotation's
  `bootstrap_fingerprint` matched the pinned file before the rewrite, store the new fingerprint
  (`evals/annotation.py:fingerprint`) with the scores. When it did not match, refuse. Item 13's guard keeps its
  full strength: a stale pin is still refused.
- **Fault 2, a restored draft saves empty scores.** In `annotation_save`: fill the score fields from the pinned
  bootstrap, not from the browser, and keep the current fingerprint, not the draft's.
- **The 409.** Load, Save and Score answer a stale pin as `annotation_collate` does (409, "Stale bootstrap pin",
  with the reason), in place of 404 "No bootstrap.json". A fixture with no bootstrap at all stays 404. The page
  shows the reason.
- **Tests.** Both strict expected-failure markers come off, and both tests pass. Red first for the 409 and for
  anything else added. Before the gate, loop the browser test file whole, at least 20 runs. Check that the two
  tests fail again with the production change taken out.
- **If the fix needs more than this** (the owner: "Go on, add a failing test first"): the unit may widen it once
  it has written a test that fails without the wider change. The entry says what was widened and why.
- **Park** if either pinned test cannot pass without weakening item 13's guard. The harm that prevents: a fixture
  graded against another posting's ground truth.
- Close item 5 when both tests pass, citing them. What happened to `robert-bootstrap` stays not established; say
  so on the item.
- Leave the wiki to `closeout`.

### leftovers — item 223's sighting, and the loop's cap

- **Item 223.** Add a dated section with the CI sighting of 2026-12-27. Its words are in the parked `closeout`
  note of run `b-evalprep` (`python scripts/run_queue.py show --run b-evalprep`, or
  `docs/dev/diagnosis/run-b-evalprep.queue.json` if that run is closed, where the note may be missing: the export
  was made before the park). In short: pull request #306, `ci_wait` exit 3, CI run 52175206361, job 161339450194;
  `tests/ux/regression/test_20260611_wizard_flow_polish.py::test_iterate_clarify_questions_scroll_into_view`
  failed 1 of 3 attempts at setup in `tests/conftest.py:_fail_if_real_db_opened`, "tried to open the checkout's
  own database 1 time(s) ... the connect was refused (item 219)". It is the second sighting of the class and the
  first in CI. If the run's log can still be read (`gh run view 52175206361 --log`), quote from it; if not, say
  the words come from the queue note. Status unchanged. The entry says that the owner's memory note
  `project-item223-ci-sighting-to-record` can go after the merge.
- **The loop's cap.** Run `b-evalprep` had 13 units and `scripts/run_loop.py` defaults to `--max-units 12`, so
  the loop stopped before the close-out and nothing said so at the sitting. Make `run_loop.py` refuse, before any
  unit is launched and in `--dry-run`, when the units still waiting outnumber `--max-units`: exit 6, nothing
  launched, both numbers in the message. Tests first, in `tests/test_run_loop.py`: a refusal at 13 waiting and a
  cap of 12, none at 12. One sentence in `docs/dev/unattended-runs.md`. This run has three units, so the change
  cannot stop it.

### closeout — the handoff, the full gate, the pull request

CHANGELOG, wiki pass, run record, handoff, then the full gate, the queue export, push, pull request and `ci_wait`.

- The wiki paragraph "A known fault in this pin" in `docs/wiki/pages/diagnostics-console.md` describes the fault
  `fix5` fixes: rewrite it to what the code now does, or leave it and say why if `fix5` parked.
- The handoff's owner list carries part 1 of `docs/dev/handoffs/run-b-evalprep.md` as it stands, less line 5
  (item 5's fix) if `fix5` finished, and any unit that parked. Part 3's line on the loop's cap is settled if
  `leftovers` finished.
- `ci_wait` exit 0 marks the unit green. Exit 3, or any other, parks it with the verdict as the note.
- **Never a merge.**

## The monitor

Optional. The setup and prompt are in [`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only
status report every 30 minutes", with `<run>` replaced by `item5-fix`.
