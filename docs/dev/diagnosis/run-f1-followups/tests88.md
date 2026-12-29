# Run f1-followups, unit tests88

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Items 88 and 61 are closed. Tests only: no product code and no migration changed. No paid call.

## What changed

- `tests/test_live_preview_route.py`: ten cases for item 88 (three preview routes and two PDF entry points, each with an
  absent and a stale companion), and one strict expected failure (below).
- `tests/test_migrations_data_safety.py`: the upgrade tests of revisions 0015 and 0016 first put back the old shape, so
  the upgrade does its work. A new test covers revision 0011, which had none.

**Wider than the brief,** which named only 0016 for item 61. The item left 0011, 0013 and 0015 as an open question, so
each was checked.

## Observed: each test fails when its subject is broken

One product line at a time was broken in an exported copy of `019a161f` with the new tests added, never in this tree.
Unbroken: 77 passed. "Old" is the migration test file as it was at `019a161f`.

| Broken | New tests | Old tests |
|---|---|---|
| Application preview does not refresh | `application-absent` and `application-stale` fail | not run |
| Edited preview does not refresh | `edited-absent` and `edited-stale` fail | not run |
| User preview does not refresh | `user-absent` and `user-stale` fail; so does the older absent-only test | not run |
| PDF does not refresh | all four PDF cases fail | not run |
| 0016 without its ADD, or as a table recreate | upgrade test fails | **upgrade test passes**; downgrade test fails |
| 0015 upgrade does nothing | upgrade test fails | **upgrade test passes**; downgrade test fails |
| 0011 without its ADD, as a recreate, or without its backfill | new test fails each time | **nothing fails** |
| 0013 without its ADD | both pre-0006 tests fail | the same two fail |

The failure lines:

```text
routes and PDF, absent:  AssertionError: rendered with the Classic fallback, not the uploaded template
routes and PDF, stale:   AssertionError: rendered with the stale companion
0016 no ADD:      AssertionError: assert 'is_active' in {'candidate_id', 'company', 'created_at', ...}
0016 recreate:    AssertionError: experience_title row lost
0015 no-op:       AssertionError: assert ['candidate_i... 'updated_at'] == ['candidate_i... 'updated_at']
0011 no ADD:      sqlite3.OperationalError: no such column: is_active
0011 recreate:    assert 0 == 1   (the past run's chosen title is gone)
0011 no backfill: AssertionError: assert {'Staff Engin...e old way': 1} == {'Staff Engin...e old way': 0}
```

## Found, not fixed, for the close-out to carry

1. **For the owner: the cover letter ignores an uploaded template's font until a resume has been previewed.** Seen in
   the edited-letter preview, with an uploaded template that has no companion files: the font was
   `"Helvetica Neue", Helvetica, Arial, ...`, and after one resume preview of the same template it was `Georgia, ...`.
   The letter reads the template's `.css` without generating it. Pinned as a strict expected failure,
   `test_cover_letter_uses_the_uploaded_font_before_any_resume_render`; remove the marker with the fix. The other
   letter paths have the same line and were only read: `blueprints/templates.py:1221`, `generator.py:336` (.docx) and
   `generator.py:364` (.pdf). An upload normally generates the files at once, so this needs a template uploaded before
   that existed, or one whose generation failed.
2. Revision 0001 still builds from the live models, so the next "upgrade adds a column" test has to put the old shape
   back itself. Nothing enforces that.

## Stops and refusals

- `verify-binary-on-path` once: `free` is not on this machine. Not used again.
- `block-long-bash-command` once, on a long edit script. The Edit tool was used, as its message says.
- **The first fast gate failed**, on `2e5ec8ef`: 1 failed, 6457 passed. `tests/test_xfail_controls_gate.py` refused the
  new expected failure because it did not check its setup with `control` from `tests._controls`. It does now, and the
  gate was run again.
- The item-87 witness paused the first Edit once; the same call was run again.

## Not seen

- A real PDF from these tests: Chromium is replaced by the step before it.
- Revisions 0003, 0006 and 0010 were not broken one by one; item 61 does not name them.
- The browser tier; that is the close-out's full gate.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
