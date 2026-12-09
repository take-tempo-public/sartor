# P3 implementer report — `fix/specifics-check-nonbullet-lines` (item 197)

Branch cut before this session at `652875d`. Nothing pushed, merged or opened as a PR. No model call, no `.api_key`.

## Commits

| Commit | What |
|---|---|
| `8f9c99b` | Diagnosis dossier (`## Observed` with the reproduction output) and blast-radius dossier, before any production edit |
| `2ff8211` | Red tests (`tests/test_hardening.py`, `tests/test_dashboard_routes.py`) |
| `3e61777` | The fix (`hardening.py`), dashboard pass-through and tile copy, probe comment; one red test's number corrected (below) |
| `f8816da` | Item 197 update (status left `watching`), `CHANGELOG.md`, `evals/TUNING_LOG.md`, fix record in the diagnosis |
| (this file) | Report |

## The change

- **Prose lines.** `_prose_lines` (new, `hardening.py`): a line not inside a `BULLET_LINE_RE` match, not starting with
  `#`, ending in `.`, `!` or `?` (after closing `*`, `_`, `)` or quotes), with at least four words. Leaves out headings
  (so `###` role headers and their dates), italic date lines, name/title/contact lines, education lines, a letter's date,
  addressee, salutation and sign-off. **Not reused from `compute_claims_report`:** it has no line classification (it runs
  `_YEARS_CLAIM_RE` over the whole text), so there was nothing to reuse. One linear walk over lines and sorted bullet spans.
- **Years claims.** A numeric specific overlapping the `num` group of a `_YEARS_CLAIM_RE` match (the claims report's own
  pattern, reused) is skipped: not counted, not flagged, tallied in `years_claims_skipped`. Any other number is checked as
  before.
- **Keys.** All six existing keys keep their meanings; `total_bullets` and `per_bullet` still count bullets only (the probe
  reads `total_bullets` as "units scored" and the dashboard prints "in N bullets"). Additive: `total_prose_lines`,
  `per_prose_line` (entries keyed `line`), `years_claims_skipped`. The only rate is specifics-weighted
  (`flagged_weight / total_weight`); no consumer divides by `total_bullets`.

## Consumers (summary; full table in `docs/dev/blast-radius/specifics-check-nonbullet-lines.md`)

Callers: `evals/runner.py:419` (résumé + cover letter combined; no change) and `evals/corpus_drafting_probe.py:215` (keeps
its `- ` adapter; comment corrected). Key readers: `evals/runner.py:361-378` composite (no change),
`dashboard/routes.py` trend and detail (detail now passes `total_prose_lines`), `dashboard/templates/dashboard.html:569`
tile (now "in M bullets and P other lines" when P > 0), judge payload `post_generation` (data only, no rubric text
change), eval records (additive). `_load_baseline_scores` does not read the metric. **No product caller exists** (0 hits in
`analyzer.py`, `app.py`, `blueprints/`, `web_infra/`, `db/`, `static/`, `templates/`, `scripts/`): item 197's statement that
the check feeds a product warning surface was wrong, corrected in the item.

## Red and green

- Red at `2ff8211`: `10 failed, 12 passed` (exit 1). The two observations failed on their assertions
  (`assert '75%' in []`; `AssertionError: ['13']`); the cover-letter case on `assert [] == ['12']`; guards and the
  dashboard case on `KeyError` for the new keys only.
- First green run: 1 failure, the cover-letter test, `assert [] == ['12']`. Cause seen in the data: the test source's
  `2015-12` yields a numeric 12, which grounds a generated 12. The test's number became 25 (still red on the old code,
  which did not read the letter). Recorded in `3e61777`'s message and the diagnosis.
- Green: `PYTHONUTF8=1 python -m pytest tests/test_hardening.py tests/test_eval_runner.py tests/test_golden_set.py tests/test_dashboard_routes.py tests/test_dashboard_copy.py -q`
  → `629 passed`, exit 0. `tests/test_data_root.py` (the only test file naming the probe) → `23 passed`, exit 0.

## Checks (each by its own exit code)

| Check | Exit |
|---|---|
| `python -m ruff check .` | 0 |
| `python -m ruff format --check .` | 0 (456 files already formatted) |
| `python -m mypy .` | 0 (no issues in 472 source files) |
| targeted pytest (above) | 0 |
| `python -m scripts.work_items check` | 0 (202 files) |

Not run: the full gate (per brief), the UX browser tier (`tests/ux/flows/test_dashboard_console.py`,
`tests/ux/regression/test_20260925_dashboard_copy_discovery.py`), which render the edited tile; their records lack
`total_prose_lines`, so the template takes the unchanged branch. **Not verified** in a browser.

## Measurement (no model call)

Scratch scripts (outside the repo): `measure_197.py`, `measure_197_detail.py`, `repro_197.py` in the session scratchpad.
Pairing reused from the runner's assemble mode: generated = each golden fixture's `resume.md` joined to an empty letter as
`_post_generation_metrics` joins them; source = `assemble_source_union` of `runner._build_context_from_seed(seed.json)`.
Old = `hardening.py` at `652875d`.

- 132 fixtures; **0 change** flags or rate (0 flagged before, 0 after; mean rate 0.0 both).
- `total_specifics` 905 → 1019; `total_bullets` 1398 → 1398.
- 264 prose lines read: exactly one Summary and one Skills line per fixture; 85 hold a specific, all grounded.
- 125 years claims skipped, all in Summary lines; 0 digit years claims in bullets, so none was newly unflagged.
- No newly flagged or newly unflagged lines exist, so there are no five examples to give. The golden text is authored to be
  grounded: this shows no new false flag on 264 clean prose lines, not recall. Generate-mode pairing (source = `resume.md`
  itself) would compare a text with itself and was not run. No generated cover letter is committed: the letter's effect is
  **not measured**.
- Item inputs (`repro_197.py`, before → after): summary `75%` not flagged → flagged; bullet true `13 years` flagged → not;
  bullet `75` flagged → flagged; bullet `16 years` flagged → not (the stated trade).

## Deferred (reasons in the dossier)

- `per_prose_line` not shown on the dashboard (flagged surfaces already appear in the samples table).
- `docs/wiki/pages/generation-and-grounding.md:120` says "per-bullet it extracts typed specifics": for the orchestrator's
  scoped wiki pass, not edited here.
- `tests/test_hardening.py:722-724` comment, `dashboard/README.md:87`, `CHANGELOG.md:9009`: still true, left.
- **For the owner:** an inflated years claim is no longer flagged by this check. The claims report catches it, but the
  runner attaches it to `golden-v1` fixtures only, so on `--suite synthetic` an inflated claim now goes unflagged (before,
  it was flagged by the same rule that also flagged true claims).

## Surprises

- `compute_claims_report` has no line classification to reuse.
- The runner feeds the cover letter into this check, so the letter's paragraphs are now read; a letter's remarks about the
  employer (JD content, not in the source union) can flag. Stated in TUNING_LOG and CHANGELOG.
- Commit attribution: the brief asked for `Claude Fable 5.2`; the session's attribution instruction names
  `Claude Opus 5.5`, the model that did this work, and the commits use that.

## Stops

None. No hook blocked (one `ruff-changed` refusal at the first red-test commit, RUF012 on a mutable class attribute, was
fixed and re-committed; that is the hook working, not a bypass). No golden cell, facts file, manifest hash or prompt
template changed (`git diff --stat 652875d..HEAD` lists 11 files, none under `evals/golden/`, none a prompt).
