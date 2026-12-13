# Diagnosis — after a profile is created under a name the server changes, no profile is selected

> **Status:** root cause PROVEN for the one case driven (a username holding `@`).
> **Branch:** `fix/created-profile-selection`

---

## Symptom

A new profile is created, the form closes, and the profile picker shows no profile selected.
The person has to find and select the profile they have just made. Seen in the item 107 trace
(`docs/dev/work/items/0107-no-account-naming-step-on-first-run.md`, entry of 2026-12-13), where
the username field held an email address.

---

## Observed

All on 2026-12-13, local Windows, branch cut from `5df5496f`. No model call.

- **O-1. The committed trace pinned the symptom.** On this branch's base,
  `python -m pytest tests/ux/regression/test_20261213_first_run_account_name.py -m ux -p no:cacheprovider -o addopts= -q`
  printed `3 passed in 23.68s`. Its third test ended with
  `assert page.input_value(UserPicker.SELECT) == ""` and
  `assert page.evaluate("() => currentUser") == ""`, after a create under
  `pat.morgan@example.com` that the server stored as `pat.morganexample.com`.

- **O-2. With those two assertions turned around, the test fails before the fix.** The test is
  `tests/ux/regression/test_20261213_first_run_account_name.py::test_an_autofilled_address_in_the_username_field_becomes_the_profile_name`.
  The same command, with the test now waiting for the picker's value to be the stored name,
  printed:

  ```
  E           playwright._impl._errors.TimeoutError: Page.wait_for_function: Timeout 15000ms exceeded.
  1 failed, 2 passed in 53.91s
  ```

- **O-3. The page selects the name as typed.** At the branch base, `static/app.js:521` reads
  `document.getElementById('userSelect').value = data.username;`, followed by
  `onUserSelect();`, where `data.username` is the trimmed value of the form's username field.

- **O-4. The server answers with the name it stored.** `blueprints/users.py:161` reads
  `safe = secure_filename(username)` and, on success, `blueprints/users.py:232` reads
  `return jsonify({"username": safe, "config": config})`. The page does not read that answer
  on success.

- **O-5. After the fix the turned-around test passes, with the neighbouring first-run and
  profile tests.**
  `python -m pytest tests/ux/regression/test_20260707_first_run_flow.py tests/ux/regression/test_20261212_profile_delete_leftovers.py tests/ux/regression/test_20261213_first_run_account_name.py -m ux -p no:cacheprovider -o addopts= -q`
  printed `14 passed in 26.56s`. O-2 is the mutation check in reverse: the same assertion
  failed while the page still selected the typed name.

---

## Falsified

Nothing was tested and ruled out. One mechanism was read (O-3, O-4) and it is the one the red
test names.

---

## Inferred

- **Any username `secure_filename` changes ends the same way**, not only one holding `@`: a
  space, a slash, an accented letter. Read from O-3 and O-4. Only the `@` case was driven.
- **Setting a select's value to a string that matches no option leaves it empty.** That is
  how O-3 turns into "nothing selected". Standard browser behaviour, seen here only through
  its result in O-1.

---

## Falsification

O-2 is the experiment: the turned-around test fails on the base. After the fix the same
command must print `3 passed`. If the page still selected nothing, the mechanism in O-3 and
O-4 would be wrong or incomplete.

---

## The fix

`createUser` reads the success answer and selects `username` from it, falling back to the
typed value only if the answer carries none. One line of behaviour, no new request: the
answer is already on the wire.

### Limits, stated

- This does not stop an email address becoming a profile name. That is item 107's open
  question (a naming step, or the three other small changes listed there).
- The person is not told that the stored name differs from what they typed.
- A request in flight during a profile switch (item 133's closing list) is untouched.

---

## Acceptance bar

`tests/ux/regression/test_20261213_first_run_account_name.py` passes with its third test
asserting that the picker's value and `currentUser` are the stored name; the existing
first-run tests (`tests/ux/regression/test_20260707_first_run_flow.py`) still pass.
