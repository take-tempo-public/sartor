```toml
schema = 1
id = 198
kind = "item"
title = "The built wheel cannot set up its database, lacks the cover-letter shell, and carries a URL requirement PyPI rejects"
status = "open"
decision_owner = "agent"
epic = 40
branches = ["fix/wheel-install"]
refs = [
  "docs/dev/diagnosis/wheel-install.md",
  "docs/dev/blast-radius/wheel-install.md",
  "db/session.py:158",
  "pyproject.toml:135",
  ".github/workflows/release.yml:58-62",
  "docs/dev/work/items/0099-*.md",
  "docs/dev/work/items/0145-*.md",
]
summary = "Wheel from main: init_db fails (no alembic config), cover_letter.html missing, minicheck URL dep blocks PyPI upload."
```

Found 2026-12-08 by building the wheel from `main` at `14b3352`. Evidence, with the commands and
their output, is in `docs/dev/diagnosis/wheel-install.md`.

- `db.session.init_db()` from the unpacked wheel fails with `No 'script_location' key found in
  configuration`: `alembic.ini` is not shipped, and its `script_location` is relative to the working
  directory in any case.
- `personas/cover_letter.html` is not shipped (already noted at `config.py:189-190`).
- The `eval-grounding` extra's `minicheck @ git+https` requirement is in the wheel's metadata, and
  PyPI's upload server rejects any requirement with a URL (read from its source, not from an upload).
- No CI job installs the wheel; `release.yml` only runs `sartor --help`.

**Done means:** a test that builds the wheel and sets up the database from it; a CI job that installs
the wheel into a fresh environment and runs the same smoke; no URL requirement in the metadata.

## Updates

### 2026-12-08 — filed during fix/wheel-install

### 2026-12-08 — fix built on fix/wheel-install; open until it lands and the CI job has run

`init_db` no longer needs `alembic.ini`; the cover-letter shell and the Alembic revision template
ship as package data; the MiniCheck pin moved to `evals/requirements-minicheck.txt`; `--setup` skips
the index step outside a checkout. `tests/test_wheel_install.py` failed before the fix on the two
observed errors and passes after it. A CI job installs the wheel into a fresh environment and runs
`scripts/wheel_smoke.py --installed`.

**Not verified:** an upload to PyPI or TestPyPI; the cover-letter preview and PDF from a wheel; the
assistant's git-grep tier from a wheel (does nothing there; unchanged). **Owner:** the new CI job is
not a required check until its name ("Wheel build + install smoke") is added to branch protection.
