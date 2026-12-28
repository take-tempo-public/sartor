# Managing users — adding and switching

> **Purpose:** the user-facing explanation of using sartor with more than one person
> on a machine — adding a user, switching between them, and how each person's data
> stays separate.
> **Audience:** `user` — no technical background assumed.
> **Grounding:** the user selector + new-user form in `templates/index.html`
> (`#userSelect`, `#newUserForm`) driven by `static/app.js` (`loadUsers`,
> `createUser`, `onUserSelect`, `_slugify`); the deterministic `create_user` /
> `list_users` / `get_config` / `candidate_roster` routes in `blueprints/users.py`.
> The candidate search list: [`static/app.js`](../../../static/app.js)'s
> `loadCandidateRoster` and
> [`blueprints/users.py:candidate_roster`](../../../blueprints/users.py). The Settings
> pointer: `needs_onboarding` on
> [`blueprints/users.py:get_config`](../../../blueprints/users.py).
> Profile deletion: `#deleteProfileSection` in `templates/index.html`;
> [`static/app.js`](../../../static/app.js)'s `deleteProfile` and `cbConfirm`;
> and [`blueprints/users.py:delete_user`](../../../blueprints/users.py).

---

sartor supports more than one person on the same machine. Each user is a separate
profile with its own corpus, résumés, and settings.

## Adding a user
Use the user dropdown at the top of the app and choose **New user**. The form leads
with your full name — type it and sartor derives a username automatically (you can
still edit the username by hand if you want a different one). A new username cannot be
`example`, `testuser`, or `bundled` (letter case does not matter), and cannot be one
that already exists for another profile; if either is true, a pop-up message says why,
the form stays open, and no profile is created. A name is also refused if sartor's data
folder already has a folder or a file with that name, even an empty folder, or if records
are left under it; the pop-up message says what is there. A profile that got a reserved name
earlier, such as `Example`, is marked **(reserved name)** in the list and can still be
opened. Fill in your contact details and create the profile —
sartor sets up your own space and starts your first [[career-corpus]] when you import a
résumé (see [[importing-your-experience]]).

## Switching users
Pick a different name from the same dropdown to switch. sartor loads that person's
profile — their corpus, their settings, their tailored applications — and leaves yours
untouched. The job posting you pasted, the analysis, the clarifying questions and the
document in the editor are cleared from the page, so one person's work is not shown
under another's name. Once you have several people set up, a searchable list of candidates appears
above the dropdown so you can find someone by name instead of scrolling a plain list —
it's just a faster way to reach the same dropdown underneath, so nothing about switching
changes `[synthesis]`.

## Deleting a user
Select the person in the user dropdown, then open **⚙ Settings** and find **Delete this
profile**. Click the **Delete profile…** button. The dialog asks you to type the
profile's exact name; the **Delete profile** button in the dialog stays off until it
matches. The sample profiles that come with sartor (`example` and `testuser`) cannot be
deleted; the **Delete this profile** section does not appear in Settings for a sample
profile.

Deleting removes that person from this computer for good: their career corpus,
applications, uploaded résumés, generated documents, and templates. Other people's
profiles are not touched. There is no undo. Afterwards, the app returns to the user
selector with nobody selected. If sartor can only delete part of a profile, the message
says why (a file open in another program, or a database busy with other work) and what to do;
the person stays in the list, so you can delete them again to finish. Two things stay on your computer: the rows about that
person in sartor's log of AI calls, and any annotation fixture saved from one of their
runs in the diagnostics console.

## Settings stay honest about where your data lives
Before you've imported anything or touched your Career corpus, the Settings drawer's
Skills / Certifications / Education fields are where that information lives. The moment
you do either, your [[career-corpus]] becomes the real home for that data, and Settings
replaces those fields with a pointer to the Career corpus tab instead of a second,
silently-stale copy. Saving your profile in Settings also updates the record the AI
writing and the document header read, so an edit there is not left behind.

## Everyone's data stays separate
Each user's information is kept apart and **never shared between users** — the same
promise the [[career-corpus]] and [[candidate-memory]] pages make. It all stays on this
machine.

## Tracking more than one candidate
Once you're managing more than one person, the [[recruiter-pipeline-tab]] gives you a
single board of every candidate's applications grouped by status, instead of switching
users one at a time to check on each. Retired applications stay off the board unless
you tick **Show retired** there.

See [[using-sartor]] for the whole first run.
