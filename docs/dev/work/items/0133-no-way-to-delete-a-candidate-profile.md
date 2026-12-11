```toml
schema = 1
id = 133
kind = "item"
title = "There is no way to delete a candidate profile"
status = "open"
decision_owner = "user"
branches = ["feat/user-docs"]
refs = ["blueprints/users.py", "templates/index.html:102-168"]
summary = "No route, UI or script removes a user. Product decision: wanted, and when?"
```

**Observed in code (2026-09-29).** `blueprints/users.py` defines list, create, config, fetch and
roster routes only. The User selection panel offers **New user** and nothing else
(`templates/index.html:102-168`). The only removal in the product is retiring an
*application*.

**Why the owner decides.** Deleting a profile removes corpus rows, `configs/`, `resumes/` and
`output/` data. That's a destructive, user-visible behavior (failure pattern 5c), not a doc
fix. `docs/user/coaching.md` states the gap plainly and links here.

## Updates

### 2026-09-29 — filed on `feat/user-docs` (Epic D D3)

### 2026-12-10 — the owner's pick: a route and UI before 1.1.0 (`chore/board-picks-2026-12`)

The owner chose "Route and UI before 1.1.0" from the three options in `docs/dev/diagnosis/owner-options-2026-12.md`
(the page recommended deferring; the owner did not take that). So the product decision in the summary is answered:
wanted, and before the 1.1.0 cut.

- Nothing was built or designed on this branch. The item stays `open`.
- What the build has to cover, from that page: a destructive action reachable from the UI, touching four data locations.
  The four locations were named by a read-only agent and were not re-checked here.
- Item 10's `depends_on` does not list this item. Whether it should is the owner's call; it was not changed.

### 2026-12-11 — design decided, data locations read from the code (`feat/profile-delete`)

**The owner's decisions (question dialog, 2026-12-11):** "Hard delete, type name (Recommended)"; for the last or
the active profile, "Allow, return to start (Recommended)"; call-log rows are left as they are; "Add 133 to item
10's depends_on".

**Where one user's data lives, read from the code on `main` `b452c226` before the first edit:**

1. `CONFIGS_DIR/<user>.config`. This file is what makes a user exist: `list_users` globs it
   (`blueprints/users.py:123`) and `_safe_username` requires it (`web_infra/security.py:34`).
2. `RESUMES_DIR/<user>/` (`blueprints/users.py:151`, `blueprints/corpus/curation.py:75`).
3. `OUTPUT_DIR/<user>/` (`blueprints/applications.py:495`, `onboarding/corpus_import.py:280`).
4. `PERSONAS_DIR/<user>/` (`blueprints/templates.py:659` and `:885`). **Not `personas/owned/<user>`:** that path,
   which `scripts/capture_screenshots.py:502` cleans, has no writer in the app
   (`docs/dev/diagnosis/capture-cleanup-demo-state.md:54` says the same). The survey for this session's plan
   repeated it as a fifth location; it is the fourth, under a different name.
5. The database: one `candidate` row keyed by `username` (`db/models.py:48`). Every foreign key that leads to it is
   `ON DELETE CASCADE` or `SET NULL`, with one exception, `application_bullet.bullet_id` (`db/models.py:888`, no
   action). Both ends of that one are removed by the same cascade, so the delete has to be proven on a candidate
   that owns an `application_bullet` row; a test does that.

**Not per-user, so not removed:** `ANNOTATION_ROOT` is keyed by fixture slug, not by username
(`blueprints/diagnostics.py:120-130`); a fixture bootstrapped from a user's run stays. `logs/llm_calls.jsonl` rows
stay by the owner's decision.

**Found while reading, not fixed here:** `create_user` accepts the name `bundled` (`blueprints/users.py:134`), and
that user's uploaded templates would land in `PERSONAS_DIR/bundled`, the directory of the shipped templates in a
checkout. The delete route therefore never removes a personas directory that is the bundled one.

**Declared limit:** nothing stops a delete while a request for the same user is still running; no per-user lock
exists in the app (`_take_run_slot` in `blueprints/diagnostics.py:64` covers eval runs only).
