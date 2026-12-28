# Run item5-fix, unit closeout: the run record

Branch `chore/run-item5-fix`. The run's brief is `docs/dev/diagnosis/run-item5-fix.md`; the approved plan governs on
conflict. An unattended loop, one headless session a unit, started 2026-12-28T01:09Z (the evening of 2026-12-27, local).

## Units

| # | Unit | Outcome | Commit | Fast gate, from its card | Free memory at start |
|---|---|---|---|---|---|
| 1 | fix5 | Done. Item 5 fixed and closed. | `3a8e27d6` | 6337 passed, 17 skipped, 1 xfailed | 3.45 GB |
| 2 | leftovers | Done. Item 223's sighting; the loop's cap refusal. | `8dcd0698` | 6342 passed, 17 skipped, 1 xfailed | 2.81 GB |
| 3 | closeout | This entry. | | the full gate, below | below |

No unit parked. No paid call. No memory stop in the first two units.

## What this unit did

- **Merged `main` into the branch** (`968d2f65`), because the brief's pull request (#307) landed after the branch was cut
  and `main` only takes an up-to-date branch. It brought in no file change.
- **CHANGELOG:** one entry for the run.
- **Wiki, scoped pass:** one page. Details and the audit's result are in `docs/wiki/log.md`. The checkpoint is not advanced.
- **`docs/dev/diagnostics.md`:** `fix5` moved the lines this page cites in `blueprints/diagnostics.py`. Those cites now
  name the function. The page also says what the 409 means.
- **Item 257 filed:** the page says Reload discards a restored draft, and it does not. Found by `fix5`; this unit read the
  code again and agrees. Nobody has driven it in a browser. The board's open count is back at its ceiling, 10 of 10.
- **Handoff:** `docs/dev/handoffs/run-item5-fix.md`. It carries CodeQL alert 504, which had no home in the repo.

## Read again, not repeated

The two units' entries, their cards, the loop's log and the branch's diff of the product code were read, and nothing was
found that the entries do not state. Their measurements (the red runs, the 20 browser runs) were not repeated.

## Not seen, and left

- **The line cites to `dashboard.html` in `docs/dev/diagnostics.md` were already wrong before this branch.** Two were
  looked up at `main`: `:2494` and `:2979` do not show what the page says. The rest were not checked, and none was changed.
- The full gate and `ci_wait` run after this entry and the handoff are committed. Their results are added below, and in
  the queue's events.

## Refusals

- The one-time pause on the first Write (item 87). The identical call was re-run.

## The full gate

On `b4f54d3f`, started with 2.52 GB free. It passed on the first run:

- `6342 passed, 17 skipped, 1 xfailed in 1194.76s (0:19:54)` (the first tier)
- `227 passed, 6360 deselected in 792.97s (0:13:12)` (the browser tier)
- `gate: all steps passed.`

The queue is not exported here, though the brief lists it: `docs/dev/run-unit-orientation.md` leaves `export` to the owner.
