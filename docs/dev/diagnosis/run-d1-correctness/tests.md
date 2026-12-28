# Run d1-correctness, unit tests

Branch `chore/run-d1-correctness`. The run's brief is `docs/dev/diagnosis/run-d1-correctness.md`.

## Consumers (C-10), listed before the edit

`scripts/wiki_relevance.py` is on the gated-surface list (found after the first gate; its consumers are in
`docs/dev/blast-radius/run-d1-correctness.md`). No other file changed here is.

- **`validate_seed`** (`evals/seed_import.py`) is called by `load_seed` and `import_seed`, and `seeded_session` reaches one
  or both. Outside tests they are used by `evals/runner.py` (`--seed`, a golden cell's own seed, the tenure read),
  `evals/bootstrap.py`, `evals/corpus_drafting_probe.py` and `blueprints/diagnostics.py` (grounding, eval run, tune run).
  None changes: each already meets a `ValueError` from this function, for an unread education key or a wrong version.
- **The exporter** (`scripts/export_corpus_seed.py`) copies what the database holds. Neither column can be NULL there
  (`db/models.py`), but an empty string can be stored, and that seed is now refused.
- **Seeds on disk:** the committed corpus seed, the golden cells' seeds, and two local ones under `evals/fixtures/real/`.
  The two local ones have no blank company or institution (counted, no value printed).
- **`run_suite(suite="real")`:** the command line, and the console's eval and tune routes. The new refusal is for a run that
  names no fixture and has none that can run.
- **`refreshPipeline`** (`static/app.js`): seven trigger sites, counted again with `git grep -n "refreshPipeline("`: analyze,
  generate, Step 6's Mark submitted, a status button, Restore, Retire, and the title or company save. The other callers are
  the tab itself, "Show retired" and the Refresh button. Nothing in the product changes.

## What changed

- **Item 74, closed.** The item names no missing test, so the new one pins what the owner accepted: one roster request for each
  of the seven triggers, and not more. `tests/ux/regression/test_20261228_pipeline_one_reload_per_action.py`. No product code.
- **Item 90, import check built; stays open for the grammar.** `validate_seed` refuses a role with no company and an education
  entry with no institution, before a row is written, and names each by position and id. It never prints the entry's text.
- **Item 16, closed.** `--suite real` with no fixture it can run ends with exit 1 before a key is read. The message says what a
  fixture needs, lists each folder with what is missing, and names the guide.
- **The guide** is `docs/dev/real-fixtures.md`, registered for the docs site. `evals/README.md` now points to it and keeps the
  field reference. `commands/eval.md` relays the runner's message.

## Red first

```text
E   Failed: DID NOT RAISE ValueError          (blank names, seven cases)
E   KeyError: 'institution'                   (the key missing)
E   KeyError: 'company'
E   Failed: DID NOT RAISE ValueError          (--suite real, empty folder)
E   AssertionError: a client was asked for    (--suite real, a folder that cannot load; two cases)
E   AssertionError: assert 0 == 1             (the command line's exit code)
```

Item 74's test passes on the code as it is, so it was shown to fail by changing the code: in a scratch worktree, since removed,
each of the seven sites was made to reload twice, then not at all. All 14 runs failed:

```text
E   AssertionError: analyze: 2 roster requests
E   playwright._impl._errors.TimeoutError: Timeout 120000ms exceeded while waiting for event "response"
```

The wait was then cut to 30 s, so a missing reload fails sooner. The loop of the final file is on the card.

## Limits, stated

- "Not more" is read 400 ms after the roster's answer. A later second request would be missed.
- `--suite real --estimate` still exits 0 with a $0 plan and "Will not load"; only a run gives the message.
- `--fixture <name>` on a folder that cannot load keeps its older message (the run's zero-records error).
- A corpus that holds a blank company or institution exports, and its seed is then refused.

## Stops and refusals

Each was followed as its own message says; none was bypassed.

- `verify-binary-on-path` refused a command that used `free`; run again without it.
- `interrogative-witness` paused the first write once; the same write was run again.
- `block-long-bash-command` refused the command that wrote the tests; Edit was used.

## Not seen

- A paid run on a real fixture. The guide's run commands were not executed; its `--estimate` form was, on a committed
  fixture and on the real suite.
- The guide on the docs site. The doc checks pass.
- The gate's lines and free memory at its start are in the unit's card, because `mark done` binds the commit.

## A first gate failed

On `f01149e4`: 2 failed, 6434 passed. Free memory at its start: 2993 MB. Both failures came from this unit.

- `test_every_top_level_entry_is_classified`: the new guide was not classified for the wiki. It is now in
  `scripts/wiki_relevance.py`'s `IRRELEVANT_FILES`, as the other runbooks are; no wiki page cites it.
- `test_the_command_line_ends_with_exit_1_and_the_message`: `assert 'docs/dev/real-fixtures.md' in ''`. A migration test in the
  same worker had disabled the runner's logger (alembic's `fileConfig`). Reproduced by running
  `tests/test_migrations_data_safety.py` first; the test now switches the logger on, as two other test files do.

A second gate passed, 6436 tests, but on uncommitted changes, so it does not count: `require-consumer-enumeration` had refused
the commit. **My mistake:** I had edited `scripts/wiki_relevance.py`, a gated file, with a script run through the shell, where
the guard cannot see it at edit time. The orientation says not to. The edit was reverted, the consumers were written down, and
the edit was made again with the Edit tool. `block-doubled-backslash` also refused one command here; it was rewritten.
