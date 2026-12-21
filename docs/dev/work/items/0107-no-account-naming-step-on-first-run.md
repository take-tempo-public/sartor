```toml
schema = 1
id = 107
kind = "item"
title = "First run offers no account-naming step; the account is named after the email address"
status = "blocked"
decision_owner = "agent"
blocked_on = "the design sitting, with the owner present"
branches = ["docs/first-run-account-naming-finding", "feat/first-run-account-name"]
refs = ["onboarding/corpus_import.py", "docs/walkthrough.md"]
summary = "Traced: an address in the username field becomes the profile name. The picked naming step needs a new flow."
```

**Observed by the owner on a first-run install** (2026-09-02, macOS native install, fresh
data directory).

1. Opening the app for the first time offered **no opportunity to name the account**.
2. A résumé was imported.
3. The account was named after the **email address**.
4. The **name was set correctly in settings** — so the résumé's name field was extracted fine;
   it just wasn't what the account got called.

**Two things wrong, and they're separable.** There is no onboarding step where a user chooses
the account name, and the fallback picks the email address over the name the import already
has in hand. Either could be fixed without the other; both are worth fixing.

**Why the account name matters more than a label.** It is the per-user directory segment
(`configs/<user>`, `resumes/<user>/`, `output/<user>/`), so a user who never chose it ends up
with an email address in their folder paths, visible in Finder and in every generated file's
location. Renaming later is not a settings edit.

**No mechanism claimed.** A grep of `onboarding/corpus_import.py` and `blueprints/corpus/`
turned up no obvious email-to-username derivation, so where the account name is actually
assigned has not been located. **This item records the observation only** — the mechanism is
unknown, not withheld (C-7/C-12). Whoever picks it up should trace the first-run account
creation path before proposing a fix.

**Related.** The onboarding flow is what a first-time user meets before anything else; this
sits alongside item 100's finding that the install path assumes knowledge the user does not
have, and item 105's education-import gap found in the same session.

## Updates

### 2026-09-02 — filed from a live first-run install session

Owner's report, verbatim in substance: never had a chance to name the account; it imported a
résumé and made the account name the email address, though settings had the name set.

### 2026-12-13 -- the creation path traced; the picked naming step not built (`feat/first-run-account-name`)

Owner's scope, 2026-12-12: "Item 107 account naming". Pick read from the decisions page before this branch started:
"Ask for a name, pre-filled from the résumé" (saved 2026-12-13 04:12 UTC). The committed trace is
`tests/ux/regression/test_20261213_first_run_account_name.py` (`3 passed in 7.29s`).

**Where a profile's name comes from (read from code, then driven in a browser).**

- One place creates a profile: `POST /api/users` (`blueprints/users.py`, `create_user`), called by the new-profile
  form. A grep for an email-to-username derivation in the product found none; the item's own grep was right.
- The name is whatever the form's username field holds when **Create** is clicked. The form asks for the full name
  first and fills the username from it, and has done since `de8d6c9f` (2026-07-07), before the owner's observation.
- **Seen in the browser:** when the username field already holds an email address, typing the name no longer
  changes it. Any input in that field, a keystroke or not, stops the fill from the name (`_onNewUsernameInput`). The
  field is marked `autocomplete="username"`, which is what a browser or a password manager fills with an address.
  The profile is then created under the address with its `@` dropped, and its settings hold the real name. That
  matches the owner's report line for line.
- **Also seen:** after that create, no profile is selected. The page selects the name as typed (`createUser`,
  `static/app.js:521`), and the server stored a different one.
- **Not shown, and not showable from here:** that an autofill is what happened on the owner's machine on 2026-09-02.
  The trace shows the form allows it with no keystroke in the username field. The commit the owner's install was
  built from is not recorded.

**Why the pick was not built.** Pre-filling the name from the résumé needs a résumé in hand before a profile
exists. Every upload and import route today is under `/api/users/<username>/` and needs the profile first, and
reading a name out of a résumé is a new parser step or a model call. That is a new import-before-create flow. Owner,
question dialog, 2026-12-12, for exactly that case: "Stop that branch, report (Recommended)". Nothing was built.

**Smaller changes that would stop an address becoming the name, without the new flow** (none built; none is what the
pick says; for the owner):

1. Mark the username field so browsers do not fill it as a login name.
2. Count only a keystroke as "the person edited the username", not an autofill.
3. Refuse a username that holds `@`, or fill it from the name instead.
4. After a create, select the name the server answered with. This one is a defect whichever way the rest is decided.

**Stays open**, waiting on the owner: build the new flow for the pick, or take some of the four smaller changes.

### 2026-12-13 -- the owner's decisions; the fourth small change built (`fix/created-profile-selection`)

Asked in a question dialog whether to build the new flow or take the smaller changes, the owner: "Design the new flow now". Before leaving for some hours the owner was asked how to hold the design sitting without them and answered: "Wait for me". So **no design was written in this session**; the sitting is the next session's, with the owner present. The owner also chose, in the scope dialog, "Small fix: created-profile name".

**Built: small change 4.** After a create, the page selects the name in the server's answer, not the name as typed (`static/app.js`, `createUser`). Red first: with the trace test's last two assertions turned around, `1 failed, 2 passed in 53.91s`; after the fix, with the neighbouring first-run and profile tests, `14 passed in 26.56s`. Evidence: `docs/dev/diagnosis/created-profile-selection.md`.

**Not built:** the naming flow (waits for the design sitting) and small changes 1 to 3 (not chosen). An email address in the username field still becomes the profile name. Status unchanged.

### 2026-12-17 -- blocked on the owner (run `loop-2026-12-18`, unit reclass)

Status `open` to `blocked`, `blocked_on = "the design sitting, with the owner present"`, from the report's row (`docs/dev/diagnosis/board-reduction-options-2026-12-16.md:52`). The owner's answer 8 in the sitting of 2026-12-17 (plan of run `loop-2026-12-18`): "The report's list (Rec.)".

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-107` (round 1, "The owner's picks, 2026-12-18"): "Full flow only" (differs). The doc: "No small changes first; the flow's design is drafted for the owner's confirmation before run D".
- `a3-107-flow` (round 3, "Round 3 picks, 2026-12-18"): "By rule, empty when unsure".
- `a3-107-guard` (round 3, "Round 3 picks, 2026-12-18"): "Refuse '@' now and build the rename tool before the alpha" (differs: "the rename tool joins run D").
- **Run:** D2 ("107's naming flow (name read by rule, `@` refused) and the rename tool for existing profiles"), per the revised run sequence ("The program as revised, 2026-12-18 (current)").
