```toml
schema = 1
id = 199
kind = "item"
title = "The monthly capture-smoke workflow has never passed: it needs an Anthropic API key and the repo has none"
status = "blocked"
decision_owner = "user"
blocked_on = "the owner's pick of the three"
refs = [
  ".github/workflows/capture-smoke.yml",
  "scripts/capture_screenshots.py:209-241",
  "onboarding/corpus_import.py:453-457",
  "docs/dev/work/items/0171-*.md",
  "docs/dev/work/items/0139-*.md",
]
summary = "capture-smoke failed all 5 scheduled runs (no API key). Schedule stopped 2026-12-13 until the owner decides."
```

**Observed 2026-12-08** (item 171 noted three failures and did not examine the cause).

- `gh run list --workflow capture-smoke.yml` shows five runs, all failed: `30690692877` (2026-08-01),
  `33498064751` (09-01), `36858103525` (10-01), `41304815116` (11-01), `46779502468` (12-02). There
  has never been a passing run.
- The log of run `46779502468` ends with `RuntimeError: corpus_import reported errors: ['No Anthropic
  API key found. Set ANTHROPIC_API_KEY, pass --api-key, or place key in .api_key at repo root.']`. The
  October and November logs show the same error; the two older logs have expired.
- `gh secret list` shows `SFTP_HOST`, `SFTP_KEY`, `SFTP_REMOTE_PATH` and `SFTP_USER` only. Whether an
  organization-level secret exists was not visible.
- The script calls `run_import(DEMO_USER, with_llm=True)` in its own process
  (`scripts/capture_screenshots.py:239`) before the `--smoke` stop, and it has no key-free mode. The
  test suite's `install_llm_stubs` is a pytest helper, not something the script can use.

**The owner's choice (2026-12-08: file it, decide later):**

1. Add an `ANTHROPIC_API_KEY` repository secret and accept a small monthly spend (one import with
   Haiku plus whatever the smoke step calls). Not measured.
2. Build a key-free path: seed the demo corpus from a committed fixture, so the smoke needs no model
   call. Real design work; size unknown.
3. Remove the monthly schedule and keep manual runs, so it stops failing unseen.

Nothing in the workflow was changed when this was filed.

## Updates

### 2026-12-08 — filed during fix/wheel-install

### 2026-12-13 -- the owner's pick on the decisions page (`feat/first-run-account-name`)

Owner, decisions page, saved 2026-12-13 07:16 UTC: "Stop the schedule until decided". Recorded only: owner, question dialog, 2026-12-12, on picks that ask for work outside this run's four branches, "Record only (Recommended)". Nothing was done on this item in this run. The schedule was not stopped: that is a change to a workflow file, outside this run's branches.

### 2026-12-13 -- the schedule stopped, on the owner's pick (`chore/board-picks-sweep`)

`.github/workflows/capture-smoke.yml` no longer has a `schedule:` trigger; `workflow_dispatch` stays. A comment in the
file gives the cron line to put back and names this item. **Not run:** the workflow, by dispatch or otherwise; it
would still fail without a key. **Left stale on purpose:** the docstring of `scripts/capture_screenshots.py` (near
line 44) still says "monthly cron + manual workflow_dispatch". It was not edited because the schedule may come back
when this item is decided; correct it then, whichever way the decision goes. The item stays open: the three choices
above (a key, a key-free path, or no schedule for good) are still the owner's.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "the owner's pick of the three"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:58`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)".

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-199` (round 1, "The owner's picks, 2026-12-18"): no pick. Note: "let's discuss this for best method".
- `a2-199` (round 2, "Round 2 picks, 2026-12-18"): "Key-free monthly check, real capture by hand at release".
- **Run:** M ("199's key-free monthly check"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
