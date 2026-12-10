# S1 implementer report: `fix/console-smoke-cost-copy` (item 134)

Branch `fix/console-smoke-cost-copy`. No model call, no `.api_key`, no push. Dossier:
`docs/dev/diagnosis/console-smoke-cost-copy.md` (read it for every citation).

## Commits

- `441afe3` dossier plus red test `tests/test_dashboard_cost_copy.py` (3 failed, 2 passed on HEAD, for the
  Tuning smoke `$0.20` and the Quality full `$0.30`).
- `053ee43` the copy fix (the test green).
- The docs commit carrying this report, item 134 update and `CHANGELOG.md` line (hash in the final message).

## How the right figure was established (no model call)

`--estimate` is free: `evals/runner.py:3049-3069` prices the plan with `estimate_spend` and `return 0` at
`:3069` before `run_suite` or any client is reached (read before running). Output (exit 0):

- smoke, synthetic: 18 planned calls, total $0.3431 (a floor: retries and cache misses excluded).
- full, synthetic: 35 planned calls, total $0.5406. Full is seven rubrics (`ls evals/rubrics`), not four.
- Tuning drives `run_suite` twice (`blueprints/diagnostics.py:1322-1327`), so floors are 2 x: $0.6862 smoke,
  $1.0812 full.
- A recorded smoke measurement exists (~$0.37, `evals/README.md:1164`, `CHANGELOG.md:5544`); I did not
  re-measure it.

## Sites, before and after

| Site | Before | After |
|---|---|---|
| `dashboard.html:1312-1313` `dashQuality` help body | smoke $0.35-0.40, full $0.30 | smoke unchanged, full $0.55 |
| `dashboard.html:2413-2414` Quality caption | smoke $0.35-0.40; full $0.30, "4 rubrics" | smoke unchanged; full $0.55, "every rubric" |
| `dashboard.html:2419` Quality confirm | ~$0.35-0.40 / ~$0.30 | ~$0.35-0.40 / ~$0.55 |
| `dashboard.html:2477-2478` Tuning caption | smoke $0.20; full $0.60, "4 rubrics" | smoke $0.70-0.80; full $1.10, "every rubric" |
| `dashboard.html:2501` Tuning confirm | ~$0.20 / ~$0.60 | ~$0.70-0.80 / ~$1.10 |
| `blueprints/diagnostics.py:1051` docstring | ~$0.35-0.40 smoke / ~$0.30 full | ~$0.35-0.40 smoke / ~$0.55 full |

Scope note: item 134 as filed was the smoke contradiction. I also corrected the full figures because they
come from the same estimate, sit on the same lines, and left the Quality copy saying full ($0.30) cost less
than smoke ($0.35-0.40), the other half of the contradiction the item itself noted. The full figures are
estimate floors, NOT a measured run (not verified). The owner can revert the full half and keep the smoke fix
if they prefer; the test's full-figure checks would then need loosening.

Derivation from the catalog was not done: the template is static HTML with no catalog loaded, so it would be
route plumbing, not a one-line change. The test derives the floors instead.

## Left alone

- `AGENTS.md:274` (`~$0.30-0.40, all 4 rubrics x 3 fixtures`), `AGENTS.md:273` is consistent. Not edited
  (instruction). Finding for the owner: the full figure and "4 rubrics" are stale there.
- `CLAUDE.md`: states no figure.
- `docs/dev/architecture.md:980` (`~$0.30-0.40 per full run`) and `evals/README.md:1160` (`~$0.30*`, 4
  rubrics, with its own "not re-measured" footnote) carry the same stale full figure. Outside the console
  copy; not edited. `evals/README.md:955-956` says `(≈$0.70-0.80 smoke / ≈$0.60 full)`: its smoke figure
  already matches the fix, its full figure `$0.60` is stale (should be about $1.10).
- `dashboard.html:2858` Annotate "Run this fixture" confirm `~$0.30` (one real fixture, full): the estimate
  for the synthetic fixture `pm-senior` at full is $0.1711, but a real fixture in seed mode is a different
  plan. Not verified, not edited.
- Wiki: no page in `docs/wiki/` states any of these figures (grep, no hit). Nothing in the wiki needs
  changing for this fix. `scripts/wiki_relevance.py` was not run.
- No blast-radius dossier: `dashboard/templates/dashboard.html` and `blueprints/diagnostics.py` are not in
  the gated registry (`scripts/enforcement/blast_radius.py`, only `blueprints/corpus/_bp.py` matches).

## Checks (each by its own exit code, output to files, no pipe)

- `python -m ruff check .` exit 0
- `python -m ruff format --check .` exit 0
- `python -m mypy .` exit 0 (`Success: no issues found in 473 source files`)
- `PYTHONUTF8=1 python -m pytest tests/test_dashboard_cost_copy.py tests/test_dashboard_copy.py
  tests/test_dashboard_routes.py -q` exit 0, 129 passed
- `python -m scripts.work_items check` exit 0 (`work_items: OK (203 files)`)
- Red run before the fix: pytest exit 1, 3 failed, 2 passed (the three messages are in the log of the red
  commit's run; the Tuning smoke and Quality full floors).
- The full gate was not run (instruction). `tests/ux` was not run: no test pins these strings (grep of
  `tests/` for the old figures found nothing but the new test's own comments).

## Process notes

- Hooks: no block on an Edit or Write. The `block-doubled-backslash` guard blocked two of my Bash commands
  (a grep with escaped dollar signs written as `\\$`); I rewrote them with the Grep tool. No work-around.
- One slip: I tried to patch the dossier with a Python heredoc run from Bash; the auto-mode classifier
  denied it before it ran (nothing was written). I redid the edits with the Edit tool. No repo file was
  changed by a shell script.
- `ruff format` was used only with `--check` and `--diff`; the formatting change to the new test was applied
  with Edit.
- `docs/dev/ledger/*.jsonl` not touched.
