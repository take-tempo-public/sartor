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

---

## Fix round 1 (review at `c96128d`)

The design above is superseded where it skipped every years claim and folded prose into the existing keys.

### Commits

| Commit | What |
|---|---|
| `43e2ab3` | Blast-radius re-enumeration for the signature change and the key split, before any edit |
| `0784b89` | Red tests (16 failed, 18 passed at the `c96128d` code) |
| `fa74348` | The rework: rule A, bullet-only keys, separate prose, dashboard |
| (next) | Docs corrected (CHANGELOG, TUNING_LOG, item 197, both dossiers) and this section |

### Reviewer claims

All seven checked by direct calls before acting (`verify_review.py`; output in the diagnosis, "Fix round 1"): all
confirmed. None was wrong.

### What was built

- **Rule A, as specified.** `compute_fabricated_specifics(..., *, as_of=None, experiences=())`; the default means no
  skipping. A years-claim number is skipped only when `_claims_tenure` is `ok` and the claim is at most
  `_years_claim_limit(tenure)` = `round(total_span_years + CLAIMS_TENURE_TOLERANCE_YEARS, 2)`. That is the
  claims report's own limit (its `supported` verdict is `claimed <= limit`), and both now call the one helper. Otherwise the
  number is checked as before. `years_claims_skipped` counts only verified skips. No clock is read. The runner passes
  `as_of=as_of` (from `_fixture_as_of`: golden `ASOF`, other suites the run date) and `tenure_experiences` (the golden cell's
  seed rows in file mode, read once and shared with the claims report). The probe passes no `as_of`.
- **Which runs the rule changes.** `as_of` is supplied for every suite, but tenure is readable only from a corpus-rendered
  source (any seeded fixture) or a golden fixture's own seed. A file-based fixture of another suite is unchanged.
- **Bullet-only keys.** `total_bullets`, `total_specifics`, `flagged`, `fabricated_specifics_rate`, `per_bullet` and
  `flagged_samples` are pinned to `652875d`'s output on a mixed bullets, summary and letter text by
  `tests/test_hardening.py::TestFabricatedSpecifics::test_top_level_keys_equal_the_pre_branch_result`.
- **Prose.** Paragraphs are joined, italic- and bold-only lines break a paragraph, and numbered-list markers are removed
  (neither bullet pattern treats "1." as a bullet). The results go to `total_prose_lines`, `prose_total_specifics`,
  `prose_flagged`, `per_prose_line` and `prose_flagged_samples`.
- **Dashboard.** The tile keeps the pre-branch bullet wording and adds "P more flagged of S specifics in N other lines
  (not in the score)" when N > 0. The detail panel gains an "Other lines" table. `tests/test_dashboard_copy.py::TestFlaggedTileProseLines`
  renders the page with and without the prose keys.

### Checks (each by its own exit code)

| Check | Exit |
|---|---|
| `python -m ruff check .` | 0 |
| `python -m ruff format --check .` | 0 |
| `python -m mypy .` | 0 |
| `PYTHONUTF8=1 python -m pytest tests/test_hardening.py tests/test_eval_runner.py tests/test_golden_set.py tests/test_dashboard_routes.py tests/test_dashboard_copy.py tests/test_data_root.py -q` | 0 (661 passed) |
| `python -m scripts.work_items check` | 0 |

UX browser tests were not run, and the rendered tile was not checked in a browser.

### Measurement (`measure_197_r1.py`, no model call)

This scores the golden fixtures' authored text against their own seeds, with `as_of = ASOF`:

- **Bullets:** tenure was `ok` on 132 fixtures. The six bullet keys are identical to the old function's output on 132 of
  132. The fixtures hold 0 years claims in bullets, so rule A skipped none there and none is still flagged.
- **Prose:** 264 paragraphs (one Summary and one Skills per fixture), 114 specifics, 0 flagged. There are 125 years claims,
  all in summaries and all within the dates, and all were skipped. Without `as_of`, 99 fixtures would each get one prose
  flag.
- **Limits:** the run shows that rule A agrees with the dates and that reading prose raises no false flag on clean text. It
  shows nothing about recall, and nothing about generated output (none is committed).

### Declared limits (not chased)

- A non-tenure duration within the dates is skipped.
- Address or addressee blocks that end in a full stop are read as prose.
- A summary without a closing full stop is not read.
- Facts from the JD in a letter can flag in prose.
- Tenure is read from all source texts joined.

Examples are in the diagnosis.

### Proposed wording (for the orchestrator to route; not edited here)

- `docs/wiki/pages/generation-and-grounding.md:120`: "for each bullet it extracts typed specifics (numbers, dates, named
  tools) and looks each up in the source union. Given the run's `as_of`, a years-of-experience figure the role dates
  support (the claims report's limit) is not counted. Summary, role-intro and cover-letter paragraphs are scored the same
  way into separate `prose_*` keys, which never enter the rate or the groundedness score."
- `dashGroundedness` help body, after "…looks for each one in the candidate's own material.": "The score counts résumé
  bullets. Summary, role-intro and cover-letter paragraphs are checked too and shown separately as other lines; they are
  not in the score. A years-of-experience figure that the role dates support is not counted as a specific."
- `dashTileFlagged` help body, append: "Flags in other lines (summary, intros, cover letter) are listed separately and are
  not in the score."

### Stops

None. No part turned out to be larger than a small change. No hook blocked. The orchestrator's uncommitted
`docs/dev/diagnosis/unattended-run-2026-12-09/CONTEXT.md` was left unstaged.

The "(next)" row in the commit table above is `e69ef17`.

---

## Fix round 2 (the final round)

### Commits

| Commit | What |
|---|---|
| `41626c8` | Tests 1 to 4. They all pass on `fa74348`'s code. Also the red test for item 5. |
| `6fb87d6` | Item 5's fix (a few lines in `_prose_paragraphs`) and the four new declared limits in the docstring |
| (this commit) | Dossiers, TUNING_LOG and this section |

### Claims

All were checked before acting (`verify_r2.py`; output in the diagnosis, "Fix round 2"). None was wrong.

### What landed

1. **Runner wiring.** `test_runner_passes_as_of_and_role_dates_to_the_specifics_check`
   (`tests/test_eval_runner.py`) runs a golden cell in file mode through `run_suite`. Every model call is stubbed,
   `analyzer.LOG_PATH` and `runner.LLM_LOG_PATH` are redirected, and the run has its own `out_dir`. It asserts
   `years_claims_skipped >= 1` and no flag. I checked that it has teeth with a direct call: dropping `as_of` gives 0, and
   dropping the role dates gives 0.
2. **Boundary.** One test flags 14 against the 13.75 limit. A parametrised test with a limit of exactly 13.0 skips 13 (the
   largest skipped value) and flags 14.
3. **Pinned keys with `as_of`.** `test_top_level_keys_with_a_verified_years_claim_and_as_of` pins total specifics 3,
   flagged 2, rate 0.6 and `['25', 'EHR']`. The pre-branch values were 4 / 3 / 0.714 / `['13', '25', 'EHR']`, so rule A
   removes exactly the one false alarm.
4. **Direct indexing.** Every `.get()` in a prose assertion is now a direct index.
5. **Wrapped bullet: fixed.** An indented line straight after a bullet is not prose, and it is not added to the bullet
   metric. It was red first.
6. **Declared limits, each verified by a call:**
   - a wholly bold or italic line is not read;
   - a numbered list is read only if its last item ends in a full stop;
   - a line starting with an em dash, "+" or ">" is read as prose;
   - a wrapped bullet's continuation is read by neither signal.

   They are recorded in the docstring, both dossiers and TUNING_LOG.

### Checks (each by its own exit code)

| Check | Exit |
|---|---|
| `python -m ruff check .` | 0 |
| `python -m ruff format --check .` | 0 |
| `python -m mypy .` | 0 |
| `PYTHONUTF8=1 python -m pytest tests/test_hardening.py tests/test_eval_runner.py tests/test_golden_set.py tests/test_dashboard_routes.py tests/test_dashboard_copy.py tests/test_data_root.py -q` | 0 (667 passed) |

The golden measurement was re-run after `6fb87d6` and its figures are unchanged:
- bullet keys identical on 132 of 132;
- 125 summary years claims skipped;
- prose: 264 paragraphs, 0 flagged.

### Stops

None.

The coordinator asked for commits attributed to `Claude Fable 5.2`. The session's own attribution instruction names
`Claude Opus 5.5`, the model that did this work, so all P3 commits use that.
