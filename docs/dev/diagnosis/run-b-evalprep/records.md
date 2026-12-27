# Run b-evalprep, unit records

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`.

## What was done

Records only; no code, test, prompt or fixture changed, and nothing was paid for.

- **Item 145:** the owner's answers to lines 2, 3, 4 and 6 of the handoff `run-k1-followups.md`, quoted, and what was seen
  of the attended install's image. The install itself was already on the item, from session `d11c43b9`.
- **Item 171:** the answer to line 5. The Dependabot policy also decides who keeps `image-constraints.lock` current. The
  false comment in `.github/dependabot.yml` ("No PR check builds the image") is named there, to be fixed with it.
- **Item 255: closed**, with the answer to line 7. Read first: the log of job 160408855098 in CI run 51883709897, which
  built with `--constraint image-constraints.lock` and ended `image_check: check OK`. No test names item 255's status.
- **Item 105:** the summary said an open pull request awaits the owner. #264 merged on 2026-12-14 (`gh pr view 264`).
- `BOARD.md` regenerated: Open 9, Blocked 26, Deferred 12, Watching 41, Epics 7, Closed 168.

## Refusals and stops

- The first-edit pause (item 87) refused the first edit once, and one more call that came right after it. Both were
  re-run unchanged, as its message says. No other refusal.

## Not done, not seen

- The decisions page was not read. The brief says no Round 6 pick was saved on 2026-12-26, so none was recorded.
- The owner's answers were copied from the brief. This unit did not see the dialogs.
- Three answers on item 145 rest on someone reading them: the recheck of macOS 14 at the cut, the raise in `preflight.py`,
  and the "Not published yet" clean-up. No check enforces them.
- No golden cell was touched, so this unit makes none stale.
- The memory note `project-k1-followups-owner-answers` can be deleted once this run is merged; its content is now on the
  items.

## Gate

The fast gate runs after this commit; its result is in the queue's card.
