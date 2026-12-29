# Run f1-followups, unit ground113

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 113's finding UX-29 is fixed; item 197's browser check is done, with nothing about the check changed. Both items
stay open. No paid call. No eval metric, help text, schema, prompt, golden cell or guard changed.

## Consumers, listed before the first product edit

- `_latest_groundedness_detail` (`dashboard/routes.py`) returns the dict the change adds `run_id` to. Its readers: one
  call in `index()`, `dashboard/templates/dashboard.html` (18 lines), and `tests/test_dashboard_routes.py`. Two docs
  name it (`dashboard/README.md`, `docs/dev/diagnostics.md`). No reader compares the whole dict, so a new key is safe.
- The template is read by `tests/test_dashboard_copy.py`, `tests/test_dashboard_cost_copy.py` and the console's browser
  tests, all run below. Neither file is a gated surface.

The list was made by grep before the edit, and written down here after it.

## Observed

At `b944e79b`, in a browser. New file `tests/ux/regression/test_20261229_groundedness_names_its_run.py`; two of its three
tests failed, on the tile and on the panel. The third (the prose lines) passed, since it records what already works:

```text
E   AssertionError: Locator expected to contain text 'sre-mid'
E     - waiting for locator(".tile[data-detail='groundedness']").first
E   AssertionError: Locator expected to contain text 'sre-mid'
E     - waiting for locator("#detailBody")
```

**Item 197's check.** The tab was opened on one kept record of the 2026-12 calibration, fixture
`accounting-mid--manufacturer` (local data, not committed), by a throwaway probe:

```text
FLAGGED SPECIFICS 0 of 4 specifics in 8 bullets · 2 more flagged of 5 specifics in 4 other lines (not in the score)
Other lines (2) — summary, role intros, cover letter; not in the score
At Harborview Community Clinic, I prepare audit schedules [...] cutting auditor fol          3   —
I hold a Bookkeeping Certificate and a B.S. in Accounting, [...] to organize ledger detail   2   SAP, CPA
```

The figures are the ones in the record, prose stays out of the score, and the table opens. Two things read badly:

1. **The flagged words are often not in the line shown.** `SAP` and `CPA` above are in neither row: the check stores
   the first 120 characters of a line, and a summary or letter paragraph is longer. Over the 132 kept records: 194
   prose rows, all cut at 120; 24 rows have a flag, and in 15 of them at least one flagged word is not in the text
   shown. So the reader can't see what was flagged without the kept text.
2. **The tile and the table count different things:** "4 other lines" and "Other lines (2)". The table holds only the
   lines that have a specific in them. The two counts differ in all 132 records. "Per-bullet breakdown" does the same.

## What changed

- The score tile and the first line of its panel name the fixture, the run and its time in UTC. In the panel the run is
  the same link to the run's calls that other tables use. A record without a fixture or run id reads "not recorded".
- The flagged-specifics tile beside it is about the same run and opens the same panel; it was left alone.
- `docs/dev/diagnostics.md` says the same in one sentence.
- The third browser test keeps item 197's check: tile and table show what `compute_fabricated_specifics` returned for a
  text with prose flags. It takes its numbers from the check, so it does not pin the rule.

## Item 113's UX-25, UX-26 and UX-27

Each test read, and run here with the rest: already fixed at `a565b331`. The detail is in item 113's update.

## Found, not fixed, for the close-out to carry

1. Both points under item 197's check above. The first needs the check to store more text, or the text around a flag;
   that is `compute_fabricated_specifics`, which this unit may not touch.
2. By reading, and seen in a screenshot: the trend chart joins runs of different fixtures into one line, and a point's
   tooltip names the prompt version but not the fixture, though the data sent to the page has it.
3. `docs/wiki/pages/diagnostics-console.md` describes this tab, for the wiki pass.

## Checked

- The new file, looped as a whole with reruns off, two lanes side by side: 20 of 20 runs passed, 3 tests each, no ERROR
  line, 14 to 23 s a run. One earlier run, started beside the unit tests, took 120 s and passed.
- All 17 other browser files that open the console (axe among them), reruns off: 62 passed, once.
- `tests/test_dashboard_routes.py`, `tests/test_dashboard_copy.py` and `tests/test_dashboard_cost_copy.py` pass.

## Stops and refusals

- The item-87 witness paused the first Write once; the same call was run again.
- `block-long-bash-command` refused one command that wrote this entry. Way through taken, as its message names: the
  Write tool.

## Not seen

- The tab after a live eval, and any browser other than Chromium.
- The whole browser tier; that is the close-out's full gate.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
