# Blast radius — wheel-install

> **Branch:** `fix/wheel-install`
> **Status:** enumeration complete for the three surfaces below, written before the first production edit.

---

## Surface

1. `db/session.py`, `init_db`: how the Alembic config is built (the `alembic.ini` path and
   `script_location`).
2. `pyproject.toml`: `[tool.setuptools.packages.find] include`, `[tool.setuptools.package-data]`, and
   the `eval-grounding` extra (the `minicheck @ git+https` line leaves it).
3. `app.py`, `_run_setup`: the vector-index step when the install is not a source checkout.
4. `.github/workflows/ci.yml` and `release.yml`: a wheel build-and-install smoke.

Not touched: `sartor_home.py` (gated), anything under `db/migrations/` (gated prefix), `config.py`'s
`cover_letter_shell` logic and `generator.py:363` (the file is shipped where they already look).

---

## Enumeration

Run on `main` at `14b3352`, whole tree:

- `alembic.ini` / `alembic_cfg` / alembic `Config(`: production reader `db/session.py:142,158` only.
  Tests: `tests/test_migrations_data_safety.py:25,61` (`_REPO_ROOT / "alembic.ini"`);
  `tests/test_experience_summary_item_routes.py:206,212`, `tests/test_proposal_review_bridge.py:310,312`,
  `tests/test_skill_corpus_item_routes.py:317,323` (`Path.cwd() / "alembic.ini"`). Name only:
  `scripts/wiki_relevance.py:200`. Comments: `sartor_home.py:16`, `db/migrations/env.py:29`.
- `db/migrations/env.py:20-21` calls `fileConfig` only `if config.config_file_name is not None`.
- `cover_letter.html`: `config.py:178-194` (property `cover_letter_shell`, exposed as
  `COVER_LETTER_SHELL` at `:227`, read by `blueprints/templates.py:1167`); `generator.py:362-363`.
  Tests that copy it: `tests/test_live_preview_route.py:74`, `tests/test_frozen_composition_staleness.py:124`,
  `tests/test_pdf_render.py:291`, `tests/test_data_root.py:426-446`, `tests/test_zero_pii_clone.py:113`.
  Ignore files: `.gitignore:33,39`, `.dockerignore:43-44`.
- `eval-grounding` and `minicheck`: `pyproject.toml:119-136`; `CONTRIBUTING.md:171-174,187-193`;
  `blueprints/diagnostics.py:540,574,661,808,823,936,969`; `evals/runner.py:2134,2647`;
  `evals/bootstrap.py:277,561`; `evals/README.md:938`; `docs/user/install.md:392`;
  `docs/dev/architecture.md:353`; `docs/dev/diagnostics.md:207`; import at
  `evals/grounding_signals.py:144` (docstring `:136`); `tests/test_annotation_routes.py:899` asserts
  `"[eval-grounding]" in body`. No workflow installs the extra. History-only mentions
  (`evals/TUNING_LOG.md`, `RELEASE_CHECKLIST.md`, `RELEASE_ARC.md`, changelogs) are not edited.
- `build_vector_index` callers: `app.py:278-333` (`_run_setup`, step 2), `Dockerfile:56-57`
  (best-effort), two probe scripts and `tests/test_build_vector_index.py`.
- pyproject readers in tests: `tests/test_packaging.py::TestPyModulesRosterMatchesRepo` reads
  `py-modules` only. No test reads `package-data` or `packages.find`.
- Tests that read workflow files: none (`grep` for `.github/workflows` and `safe_load` under `tests/`).

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `db/session.py:158` | update | Use the ini when it exists, else an empty config; always set `script_location` to the absolute `db/migrations` beside the module. |
| 2 | `db/migrations/env.py:20-21` | no change | Already tolerates a config with no file. Gated prefix, not edited. |
| 3 | four test files reading `alembic.ini` | no change | They pass their own config in a checkout, where the ini still exists. |
| 4 | `pyproject.toml` `include` + `package-data` | update | Add `personas` (exact name, one glob `cover_letter.html`) and `db` data `migrations/script.py.mako`. A test asserts nothing else under `personas/` ships. |
| 5 | `config.py:178-194`, `generator.py:362-363` | no change to logic | The file lands at `<code root>/personas/cover_letter.html`, where both already look. Docstring at `config.py:189-190` updated. |
| 6 | `.dockerignore:43-44`, `.gitignore:33,39` | no change | The file does not move. |
| 7 | `pyproject.toml:119-136` `eval-grounding` | update | Remove the URL line; the pin moves to `evals/requirements-minicheck.txt`. Extra name unchanged. |
| 8 | `CONTRIBUTING.md:171-193` | update | Two-command install. |
| 9 | `blueprints/diagnostics.py` (7 sites) | update where the text is an install remedy | Add the second command; keep `[eval-grounding]` in the text (`tests/test_annotation_routes.py:899`). |
| 10 | `evals/runner.py:2134,2647`, `evals/bootstrap.py:277,561`, `evals/README.md:938`, `evals/grounding_signals.py:136` | update where they give the install command | Same. |
| 11 | `docs/user/install.md:392`, `docs/dev/architecture.md:353`, `docs/dev/diagnostics.md:207` | update where they give the install command | Same. |
| 12 | `app.py:_run_setup` | update | Outside a source checkout, skip the index step with a plain message instead of a failure. |
| 13 | `Dockerfile:56-57` | no change | The image installs editable from source; its own index gap is item 145's H2. |
| 14 | `.github/workflows/ci.yml` | update | New job: build, install into a fresh environment, run the smoke. Not a required check until the owner adds it. |
| 15 | `.github/workflows/release.yml:58-62` | update | Run the same smoke after the install. |
| 16 | `tests/test_data_root.py:_CODE_ANCHORS` | no change expected | `db/session.py` still anchors on its own file. |

---

## Deferred

- `blueprints/assistant.py:60` git-grep tier and `preflight.py:375-400` index lookup under the code
  root: both are checkout-only behaviours in a wheel. Recorded in the diagnosis dossier as inferred;
  not changed here (item 145 branch 2 owns the wheel's runtime shape).
- `dashboard/README.md`, `recall/README.md`: tracked, not shipped, not read by code.

---

## Verification

`tests/test_wheel_install.py` builds the wheel and fails if the database cannot be set up from it, if
the cover-letter shell is absent, if anything else under `personas/` ships, or if any `Requires-Dist`
has a URL. A missed install-text consumer surfaces through a final `grep` for `eval-grounding` whose
hits are each checked against the table above.
