# Run f1-followups, unit pipeline72

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Item 72 is built on the owner's pick "Restore it" and closed. No paid call. No schema, prompt, metric or guard changed.
The consumer list, written before the first product edit, is `docs/dev/blast-radius/run-f1-followups.md`.

## Observed

At `0f7dc092`, with only the new tests and the new selector in place:

```text
FAILED tests/test_users_routes.py::TestCandidateRoster::test_applications_carry_their_pending_proposal_count
E   assert {1: None, 2: ...None, 5: None} == {1: 2, 2: 0, 3: 0, 5: 3}
FAILED tests/test_users_routes.py::TestCandidateRoster::test_avoids_n_plus_1_query_growth
E   KeyError: 'pending_proposals'
FAILED tests/ux/regression/test_20261229_pipeline_row_pending_count.py
E   AssertionError: Locator expected to have count '1'
E   Actual value: 0
```

**Wider than filed.** Item 72 says the count was still visible in the detail window. It was not:
`git grep pending_proposals -- static` had no hit, so nothing in the page showed it. The item is corrected.

## What changed

- `GET /api/candidates/roster`: each row of `applications[]` carries `pending_proposals`, over all of that
  application's runs, the same meaning as the per-profile list route. `candidates[]` is unchanged.
- **The query's shape:** one `COUNT` for the whole roster. `application_run` joined to `proposal_review` and to
  `application`, filtered by the same candidate and retired conditions as the application query and by
  `decision = 'pending'`, grouped by `application_id`. The route goes from two queries to three, whatever the roster's
  size. The existing test that compares 2 candidates with 6 now seeds proposals and still finds equal counts.
- The row shows "N to review", with a tooltip that names Career corpus. Nothing is shown at 0. A retired row shows its
  own count too, when "Show retired" is ticked.
- `docs/user/iterating.md` explains the badge.

## Measured

The query alone, on an in-memory database with 20 profiles, 500 applications, 1,500 runs and 15,000 proposals, a third
of them pending: median 12.6 ms over 15 runs. SQLite's plan searches an index at each of the three tables
(`ix_application_candidate_status_updated`, `ix_application_run_app_iter`, `ix_proposal_review_run`), so no table is
scanned and no index was added. Synthetic data; the whole route was not timed.

## Found, not fixed, for the close-out to carry

1. The roster picker calls the same route and reads only `candidates[]`, so it pays for the count without using it.
   Accepted: one short query, against a second route to keep in step.
2. The badge says how many proposals wait but the card opens the application, not the place to review them; the detail
   window neither shows the count nor links to Career corpus. A possible next step, not asked for by item 72.
3. `docs/wiki/pages/recruiter-pipeline-tab.md` describes this board and its route, for the wiki pass.

## Checked

- The new browser file, looped as a whole with reruns off, two lanes side by side: 20 of 20 runs passed, no ERROR line,
  8 to 9 s a run.
- The browser files that open the board (item 74's test among them, unchanged), and the accessibility folder, reruns
  off: 20 passed, once. The accessibility folder does not open the Pipeline board with a badge on it.
- `tests/test_users_routes.py`, `tests/test_profile_delete.py` and `tests/test_application_routes.py`: 153 passed.
  `python -m ruff check .` and `python -m mypy .` are clean.
- A screenshot of the board with one badge, looked at.

## Stops and refusals

- The item-87 witness paused the first Write once; the same call was run again. No other refusal.

## Not seen

- The board with a real roster, and any browser other than Chromium.
- The whole browser tier; that is the close-out's full gate.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
