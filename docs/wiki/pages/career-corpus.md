# Career corpus — the pool sartor writes from

> **Purpose:** the user-facing explanation of the career corpus — what it is, how
> it fills up, and how reviewing it improves your résumés.
> **Audience:** `user` — no technical background assumed.
> **Grounding:** the Career corpus tab in `templates/index.html` (`#panelCorpus`,
> `#educationEditorSection`, `#certificationsEditorSection`) + its review/accept
> flow in `static/app.js`; the accept routes in
> `blueprints/corpus/curation.py`; the Education/Certification CRUD in
> `blueprints/corpus/career_assets.py`; the corpus-wide skill suggestion route in
> `blueprints/corpus/skills.py`; role retire/restore in
> `blueprints/corpus/experiences.py` (`delete_experience`, `update_experience`),
> whose exclusions land in `blueprints/corpus/skills.py` and
> `blueprints/corpus/curation.py`; mirrors the in-app corpus help.

---

Your **career corpus** is the pool of experience sartor draws from when it writes
a tailored résumé — the roles and bullet points it built from the résumé you
imported. It's yours, it stays on your machine, and it's never shared between
users.

## Building it
Import a résumé and sartor extracts your experience for you (see
[[importing-your-experience]]); you can also add experiences by hand, or mix both.
Each experience holds one or more **titles** (one
official, optional alternates) plus its **bullets**, and you can **tag** things to
organize them.

When you enter a role's start and end dates, they must include a month (`YYYY-MM`
format) — year-only dates aren't accepted. Imported résumés sometimes have
year-only dates; those roles show a **`MONTH NEEDED`** badge so you know which
ones to fix by editing the dates `[synthesis]` (grounded in
[`blueprints/corpus/experiences.py:create_experience`](../../../blueprints/corpus/experiences.py)
and [`blueprints/corpus/experiences.py:update_experience`](../../../blueprints/corpus/experiences.py)
month validators, and [`static/app.js`](../../../static/app.js) badge rendering).

## Reviewing it
Everything new starts as **pending review**. Accept items one at a time, by role,
or all at once. Reviewing and accepting is worth the few minutes: it's how sartor
learns which of your accomplishments are real and ready to use, which sharpens
every résumé it writes afterwards.

## Retiring roles

Some roles stop being worth showing — an early job, a short contract, something
that no longer fits the work you're going after. Retire the whole role with the
**Soft-retire experience** button on its card.

A retired role drops out of everything sartor writes from: it can't appear in a
résumé, it stops seeding skill suggestions, and it no longer turns up in duplicate
or merge suggestions. It also disappears from the corpus list — tick **Show
retired** to see it again, dimmed and flagged. While retired roles are showing,
the experience count beside the list adds how many are retired.

Nothing is deleted. Click **Restore experience** to bring the role back whenever
you want. One thing to know: restoring the role doesn't un-retire bullets you had
retired individually beforehand — those stay retired, and you restore them the
same way you always have, one at a time. `[synthesis]`

## Skills
Skills are candidate-level, not tied to any one role. Import a résumé and any skills
it lists land here as pending too, ready to accept. If your corpus is still light on
skills, click **Suggest skills from my corpus** — sartor reads your whole career
corpus (no job posting needed) and proposes skills it can point to real evidence for;
each proposal shows up as pending, for you to approve or deny individually. Denying
a suggestion (pending or approved) is reversible — it moves to the collapsible
**Denied / retired skills** section and won't be re-suggested on future passes, but
you can restore it anytime via the Restore button `[synthesis]` (grounded in
[`blueprints/corpus/skills.py:delete_skill`](../../../blueprints/corpus/skills.py),
which soft-tombstones via `is_active=0`, and
[`static/app.js:_denySkill`](../../../static/app.js) which fires the delete, and
[`static/app.js:_renderDeniedSkillRow`](../../../static/app.js) which renders the restore
affordance). This skill-review flow is separate from the job-specific skill suggestions
sartor makes while composing a résumé for a particular posting (see [[tailoring-a-resume]]).

## Education & certifications
Below your roles, dedicated **Education** and **Certifications** sections hold your
degrees and credentials — add, edit, reorder, or remove entries directly. Entries you
type need no review. Education entries that a résumé import found are listed under
your accepted ones as "from your résumé to review", each with **Accept** and
**Reject**; sartor does not use one until you accept it, and a rejected one is not
offered again by a later import (the pending rows come from
[`onboarding/corpus_import.py:_insert_pending_education`](../../../onboarding/corpus_import.py)
and are drawn by [`app.js:_renderPendingEducationRow`](../../../static/app.js)).
Certifications are not imported. Removing one retires it rather than deleting it outright, so nothing is ever
lost by accident `[synthesis]` (grounded in
[`blueprints/corpus/career_assets.py`](../../../blueprints/corpus/career_assets.py),
which soft-retires both entities the same way as everything else in your corpus).

## A role's Summary
The **Summary** box on a role card saves what you type as a role intro, ready to use, and it
appears in the role's list of intros. No intro already in the list is reworded: new words add
another one, and words the list already holds make that one ready to use ([`blueprints/corpus/experiences.py:_save_role_summary`](../../../blueprints/corpus/experiences.py)).
A résumé shows a role intro only when you turn on **Add role intros** in Compose and choose one.
An intro marked **Pending** waits for your review: **Accept** makes it available for any job
([`app.js:_renderExperienceSummaryRow`](../../../static/app.js)). **Accept all pending** covers
bullets and titles, not intros ([`app.js:acceptAllPendingCorpus`](../../../static/app.js)).

## How it's used
When you tailor to a job (see [[tailoring-a-resume]]), sartor selects and orders
the strongest bullets — plus your accepted skills, education, and certifications —
from your accepted corpus for that posting. Edits you make *inside* a tailored
application affect only that application — your corpus changes only when you edit it
here, or when you accept a clarifying answer as a new bullet.

See [[using-sartor]] for the whole first run, [[candidate-memory]] for where
clarifying answers are kept, and [[frontend-wizard]] for how the corpus panel
itself is built.

## Related

- [[education-degree-field-rendering]] — how education entries are rendered across different output formats.
- [[document-rendering]] — how corpus data becomes downloadable documents.
