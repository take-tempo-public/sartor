# Run d1-correctness, unit profiles

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.
The program's handoff lines 37 and 38. No paid call; no schema, prompt or guard changed. No file of anyone's is moved, renamed
or removed by anything here.

## Consumers (C-10), listed before the edit

`blueprints/users.py`, `static/app.js` and `templates/index.html` are not gated surfaces.

- **`_profile_leftovers`, `_folder_holds_something`, `_LEFTOVER_WORDS`:** used in `blueprints/users.py` only
  (`git grep`). The one caller is `create_user`. The answer's `leftovers` labels are read by `tests/test_profile_delete.py`
  and by nothing on the page, which shows `error`. The labels stay as they are.
- **Who posts to `/api/users`:** the page's `createUser`, `tests/image_check.py`, `tests/test_profile_delete.py`,
  `tests/test_profile_edits_reach_context.py`, `tests/test_users_routes.py`. None makes a folder first, except the one
  test that pinned the looser reading; that test is reversed here.
- **The delete's 500 answer:** read by `deleteProfile` in `static/app.js` (shows `error`) and `tests/test_profile_delete.py`
  (`removed`, `remaining`). Both lists stay; only `error` changes. `docs/user/coaching.md` paraphrases it.
- **`GET /api/users`:** the page (`loadUsers`, `_copyPersonaToCandidate`), the dashboard, `tests/image_check.py`, the OpenAPI
  schema. It stays a list of names, so the flag does not go in it.
- **`#userSelect`'s options:** every reader uses the value, never the text (`static/app.js`, `ui_pages/user_picker.py`,
  `scripts/bench_corpus_scale.py`, the browser tests). So a flagged option changes its text and keeps its value.
- **`_RESERVED_PROFILE_NAMES`, `_SAMPLE_PROFILES`:** `create_user`, `delete_user`, `index`; unchanged.

## What changed

1. **A leftover refuses the name.** `POST /api/users` now answers 409 also for an empty folder or a same-named file under
   `resumes`, `output` or `personas`. The message says what is there and where ("the empty folder resumes/ghost"). It offers
   removing it only when folders are all that is in the way: records have no control for that, and a same-named file can be
   one Sartor ships (`personas/cover_letter.html`). A name freed by a finished delete can be used again; a test holds that.
2. **The delete's message names its cause.** Four cases, each with its own way out: a folder that could not go, a busy
   database, another database error, the settings file. "Busy" is read from SQLite's result code, not from the wording.
3. **An older profile with a reserved name is marked** "(reserved name)" in the picker and on its roster card, with a note
   under the picker. The check ignores letter case and leaves out the exact sample names `example` and `testuser`. So an old
   profile named exactly `bundled` is marked too, one step wider than line 38's wording: it is as reserved as `Bundled`.
4. `docs/user/coaching.md`, "Removing a person", says all three.

## The busy delete, reproduced: no data is lost

A temporary data folder, another connection holding the write lock for the whole delete:

```text
REPRO seconds 5.54 500 {... 'remaining': ['database', 'config'], 'removed': ['resumes', 'output', 'personas']}
REPRO rows unchanged True tables 9 rows 13
REPRO on disk {'config': True, 'resumes': False, 'output': False, 'personas': False}
REPRO again 200 {'kept': [], 'ok': True, 'removed': ['database', 'config'], 'username': 'alice'} 0
```

The folders the person asked to delete are gone; every row and the config are whole; the profile stays listed; a second
delete finishes. The profile lock is still held for the wait of about 5.5 seconds, unchanged.

## Red first

`tests/test_profile_delete.py` before the change: `10 failed, 39 passed`. Among the lines:

```text
E       AssertionError: assert 'busy' in 'Some of this profile could not be removed. Close any program that has its files open, then delete it again.'
E       assert 200 == 409      (an empty folder; a file under output or personas)
E       assert 500 == 409      (a file under resumes)
```

The last was a defect line 37 does not name: with a file at `resumes/<name>`, Create answered a bare 500. The route writes
the config before it makes that folder, so the profile would have been left listed (read, not checked on disk). It is now
refused before anything is written.

The browser file `tests/ux/regression/test_20261228_reserved_profile_flag.py`: `3 failed` before. Two failed because the new
selector did not exist yet, so only the roster test's failure shows the page itself:

```text
E       AssertionError: Locator expected to contain text '(reserved name)'
E       Actual value: BundledNo applications yetNo applications
```

After: the whole file passed 20 of 20 runs, in four parallel sets of five, reruns off. The eight browser files around the
picker: `14 passed` and `14 passed`. The accessibility scan: `5 passed`; it has no marked profile in it.

## For the owner

- **Nothing in the product removes leftovers**, and this was not built: it is a new feature. With the stricter reading more
  names are refused, and records left without a profile can't be cleared from the app at all. Choosing another name is the way.
- The rename tool for a marked profile is run D2's.

## Not seen, and limits

- The four messages in a browser: the page shows the route's `error` text as it did before.
- A folder with a file really open in another program: the test fakes the failure, as before.
- On a filesystem that tells letter case apart, a leftover `Ghost` does not refuse `ghost`. Unchanged.
- The dashboard's user lists and the "Copy to candidate" list show names without the mark.
- The full browser tier was not run.

## Stops and refusals

`block-long-bash-command` (the edit script, then written with Write), `require-consumer-enumeration` on
`ui_pages/selectors.py` (the dossier `docs/dev/blast-radius/run-d1-correctness.md`, written before that edit), and the item-87
pause once. The gate's lines and free memory are in the unit's card, because `mark done` binds the commit.
