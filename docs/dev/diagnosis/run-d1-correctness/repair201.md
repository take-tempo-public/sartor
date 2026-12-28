# Run d1-correctness, unit repair201

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.
Item 201; the owner's pick `a1-201`, "Repair once at start-up". No paid call; no schema, migration, prompt, golden cell or
guard changed. The owner's own database was not opened; every run here used a temporary data folder.

## Which side is newer, checked first

The brief parks this unit if the copy could overwrite a newer row with an older config. It can't through the app. Every
writer of the six fields on a row, from `git grep` over the Python and SQL files outside `tests/` (`Candidate(`,
`setattr(cand`, `candidate.<field> =`, `UPDATE candidate`, `update(Candidate`):

| Writer | Where the values come from |
|---|---|
| `onboarding/corpus_import.py:import_candidate_from_config` | the config; fills empty fields only |
| `web_infra/provisioning.py:sync_candidate_profile` | the config just saved |
| `evals/seed_import.py`, `scripts/bench_corpus_scale.py` | their own seeds, not a user's profile |

`fetch_profile` writes `online_profile_text`, which is not one of the six. Both writers of a config file (Settings, and a
résumé upload that adds `latest_resume`) keep or renew the six fields.

**The limit:** a config replaced by hand with an older copy looks like a newer one. The item's measurement of 2026-12-13 said
the same: one stale profile on the owner's machine, and no way to tell from the data which side is newer. A next Settings
save would make the same copy.

## What changed

- `web_infra/provisioning.py:repair_stale_profile_rows`, called from `app.main()` once the port is claimed, and not in the
  reloader's child. It runs `sync_candidate_profile` for each `*.config`, each profile in its own transaction.
- **The marker** is a file, `db/resume.sqlite-profile-repair` in the data folder, ignored by git. (`.dockerignore` already
  covers `db/*.sqlite-*`.) The code has no other record of one-time steps except Alembic's, which the run's limits exclude.
  Beside the database, it goes where a copy of the data folder goes.
- It is written only when no profile failed. After a failure the next start tries every profile again; the copy is
  idempotent.
- A config that is missing or empty (`{}`) is skipped, so it can't blank a row. No row and no database is created.
- Neither `app.py` nor `web_infra/provisioning.py` is a gated surface, and `sync_candidate_profile` is unchanged.

## The cost, measured

Three temporary data folders with 6 stale profiles each, the call timed in a fresh process after `import app`:

```text
first start:  864.64 ms, 909.77 ms, 850.93 ms   (6 repaired, SQLAlchemy imported)
second start:   0.13 ms,   0.11 ms,   0.14 ms   (SQLAlchemy not imported)
```

It is eager so that the first AI call can't read a stale profile; the reason and the numbers are at the call in `app.py`. The
marker is checked before the database modules are imported, because `import app` does not load them.

## Why it does not run the migrations

Every route calls `init_db()` before opening a session; this does not. Observed, with `init_db` on a new file after
`logging.basicConfig(level=INFO)`:

```text
init s 0.5758184000151232 disabled True True root 30
```

The two `True`s are the `werkzeug` and `web_infra.provisioning` loggers, switched off by `fileConfig` in
`db/migrations/env.py`, and the root level went from INFO to WARNING. Run at start-up, that would have swallowed the repair's
own failure line and the server's. The candidate table last changed in migration 0010, so an older database than that fails
the repair, is logged, and is repaired at a start after a page has migrated it.

**A finding outside this unit, not fixed and no item filed:** the same thing happens today at the first request that reads
the database in a checkout, so the app's and the server's log lines should stop there. The disabled loggers were
observed; a running server going quiet was not.

## Red first, then the fix

`tests/test_profile_repair_at_startup.py` drives `app.main()`. Before the change: `8 failed, 2 passed`. The first failure:

```text
E   AssertionError: assert {'name': 'Ali...ice-old', ...} == {'name': 'Ali...ice-new', ...}
```

(These lines were captured again with the call stubbed out, because the first run's tail had cut them.) The two that passed
guard against doing too much: the reload child does not repair, and a first run makes no database. With the change, that
file and `tests/test_cli_setup.py`: `28 passed`.

After the first commit, the security-review hook pointed out that logging the exception would put profile values in the log,
because SQLAlchemy's message quotes what it was writing. True: a new test failed on the phone number being there. The
per-profile line now gives the profile's name and the error's type only.

## Stops and refusals

Two hook refusals, each followed by the way through its message names: `block-long-bash-command` (the test file, then written
with Write) and `block-doubled-backslash` (the function, then written with Edit). The item-87 pause fired once.

## Not seen

- The repair on the owner's data. It runs at the next start of Sartor from this code.
- A host that serves `app:app` without `main()`: it never repairs, and a Settings save remains the way.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.
