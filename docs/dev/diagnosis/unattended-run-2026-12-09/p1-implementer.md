# P1 implementer report — `fix/judge-source-field-issuer` (item 196)

Branch cut from `a517975`. Nothing pushed, merged or opened as a PR. No paid model call; `.api_key`
not used. No hook blocked any step. No hard stop hit.

## Commits

| Commit | What |
|---|---|
| `c875a49` | Diagnosis (`## Observed`, direct call on two golden seeds) and blast-radius dossier, before any production edit |
| `62e84e4` | Red test `TestStudyFieldAndIssuerRendered` (1 failed, 1 passed) |
| `51464e5` | The fix in `db/build_context.py`; existing synthesis test updated for the new argument shape |
| `3702053` | CHANGELOG, TUNING_LOG, item 196 update (left open), red/green recorded in the diagnosis |
| (this file) | This report |

## The change

- Education: `- <degree> <field>, <institution> (<start> — <end>)`, parts only when present.
  Example: `- B.S. Computer Science, Lakeshore University (2013)` (was `- B.S., Lakeshore University (2013)`).
- Certification: `- <name> — <issuer>, <issued>`, parts only when present; a bare name stays `- <name>`.
  Example: `- Phlebotomy Certificate — Clinical Skills Council, 2013` (was `- Phlebotomy Certificate`).
- `_synthesize_resume_markdown(certifications=...)` changed shape: `list[str]` → `list[Certification]`.
  The only non-test caller is `db/build_context.py:125`; it keeps the query's rows and derives the name
  list from them (still one query). `context_set["candidate"]["certifications"]` stays `list[str]`.
  The only other caller affected: `tests/test_build_context_db.py::TestSynthesizeResumeMarkdown::test_sections_emitted_when_present`
  (passed name strings and a duck-typed education without `field`), updated.
- `Certification.expires` is not rendered (deferred, reason in the blast-radius dossier).
- No DB schema change (`Education.field`, `Certification.issuer/issued` already exist, `db/models.py:623,641-642`).

## Consumer table, summary

Full table: `docs/dev/blast-radius/judge-source-field-issuer.md` (22 rows). Note: `db/build_context.py`
is in `ACKNOWLEDGED_NOT_GATED` (`scripts/enforcement/blast_radius.py:223`), so the hook did not require
the dossier; it was written first anyway, per the brief.

- Update: the renderer, the cert query/call site, one existing test; two tests added.
- No change, input changes: product prompts (`analyzer.py:1417,1425,1782`), judge payloads
  (`evals/runner.py:1261,2332`), metrics sources (`evals/runner.py:2045,2052,2110`),
  `assemble_source_union` (widens), `resume_keywords`/`keyword_overlap` (`db/build_context.py:134-139`).
- No change, proven: `hardening._CORPUS_ROLE_RE` is `^###`-anchored; new test shows the claims report
  still finds exactly the role headers with education and dated certification lines present.
  `_YEARS_CLAIM_RE` scans generated text only (`hardening.py:1775-1776`).
- Negative greps: 0 committed files under `evals/golden`, `evals/fixtures`, `evals/anchors` in this
  rendering's education format; golden `resume.md` files come from `evals/golden_set.py`'s own renderer.
  No golden cell, facts file or manifest hash changed (none touched; `git status` clean after the e2e run).

## Red and green

Red on `62e84e4`:

```text
E   AssertionError: assert '- B.S. Computer Science, Lakeshore University (2013)' in '# Riley Field\n\n## Experience\n\n### Northwind, Backend Engineer 2015-03 — Present\n- Ran the billing service.\n\n## Education\n- B.S., Lakeshore University (2013)\n\n## Certifications\n- Phlebotomy Certificate\n- Bare Credential'
FAILED tests/test_build_context_db.py::TestStudyFieldAndIssuerRendered::test_field_and_issuer_reach_the_resume_text
================= 1 failed, 1 passed, 59 deselected in 28.64s =================
```

Green on `51464e5` (`-k "TestStudyFieldAndIssuerRendered or TestSynthesizeResumeMarkdown"`):
`7 passed, 54 deselected in 3.54s`, exit 0.

## Checks (each by its own exit code, no pipe)

| Command | Exit | Summary |
|---|---|---|
| `python -m ruff check .` | 0 | All checks passed |
| `python -m ruff format --check .` | 0 | 456 files already formatted |
| `python -m mypy .` | 0 | no issues found in 472 source files |
| `PYTHONUTF8=1 python -m pytest tests/test_build_context_db.py tests/test_hardening.py tests/test_eval_runner.py tests/test_golden_set.py tests/test_seed_import.py tests/test_bootstrap.py tests/test_experience_soft_retire.py tests/test_profile_edits_reach_context.py -q -p no:randomly` | 0 | 631 passed in 34.57s, no reruns reported |
| `python -m scripts.work_items check` | 0 | OK (201 files) |

Checks ran at the fix commit's tree (`51464e5`); the later commits are docs only. The full gate was
not run (the orchestrator runs it).

## End-to-end (stubbed client only)

Scratch script `e2e_p1.py` (session scratchpad, not in the repo): builds the corpus context for two golden
seeds, then runs `evals.runner.run_suite(suite="synthetic", subset="smoke", seed_data=<medical-assistant-lead seed>, client=MagicMock())`
with `analyze`/`clarify`/`generate`/`_grade`/`_score_distinctiveness` stubbed and `analyzer.LOG_PATH`,
`runner.LLM_LOG_PATH`, `RESULTS_DIR`, `BASELINE_JSON` redirected to a temp dir. Exit 0. Output (blank lines and log noise removed):

```text
=== evals/golden/golden-v1/fixtures/web-backend-lead--freight-startup/seed.json
## Education
- B.S. Computer Science, Lakeshore University (2013)
=== evals/golden/golden-v1/fixtures/medical-assistant-lead--medical-group/seed.json
## Education
- Certificate Medical Assisting, Lakeshore Career College (2013)
## Certifications
- Certified Medical Assistant Credential — Medical Assisting Certification Board, 2013
- Phlebotomy Certificate — Clinical Skills Council, 2013
judge payloads captured: 3
{"fixture": "data-scientist-junior", "original_resume_equals_built_text": true, "has_field": true, "has_issuer": true}
{"fixture": "pm-senior", "original_resume_equals_built_text": true, "has_field": true, "has_issuer": true}
{"fixture": "sre-mid-level", "original_resume_equals_built_text": true, "has_field": true, "has_issuer": true}
```

Log noise seen in that run, from the stubbed harness and not from this change: "Fixture load failed:
corpus — No such file … evals/fixtures/synthetic/corpus/jd.txt" (the synthetic suite directory has a
`corpus` subfolder the smoke selection tried as a fixture) and "eval cost rollup failed" (the redirected
telemetry file does not exist because nothing was logged). Not investigated further.

## PROMPT_VERSION

Not bumped. AGENTS.md ("LLM prompts", line 228): bump "when any prompt changes (or any per-call prompt
template)". No template, system prompt or builder changed; only the input data. The charter has no
`PROMPT_VERSION` text. Stated in `evals/TUNING_LOG.md` (2026-12-09 entry).

## Deferred / not verified

- `Certification.expires` not rendered; `is_active` on education/certification rows still not filtered in
  `build_context_set_from_db` (pre-existing, out of scope); `_summarize_educations` unchanged.
- Not verified: the effect on judge grounding scores and on generation quality (no model call allowed).
- Wiki relevance check not run (orchestrator's close-out step); `docs/wiki/` text about the synthesized
  résumé ("emits education and certifications") remains true.

## Surprising

- `db/build_context.py` is deliberately not gated by `require-consumer-enumeration`
  (`ACKNOWLEDGED_NOT_GATED`), though its rendered text is read by prompts, the judge and metrics. The
  gate covers the context_set SHAPE (schema), not text content. Worth the owner's eye if text-content
  changes should be gated.
- An existing test fed the renderer a duck-typed education object; any such fake must now carry `field`.

---

## Fix round 1 (reviewer's four findings)

Sections above are the first round's record; where they conflict with this section, this section
holds (in particular the education format and the "product prompts read the text" claim).

### Commits

| Commit | What |
|---|---|
| `0963b74` | Red tests for the edge cases (7 failed, 4 passed) |
| `e2ba44d` | Blast-radius dossier corrected and extended, before the fix |
| `e1b64c2` | Fix: product joiner, no doubled field, blank parts absent (17 passed) |
| (next) | CHANGELOG, TUNING_LOG, diagnosis, item 196 corrections, and this section |

### Finding 1: true

Verified by reading `analyzer.py:1468-1626` and by building the prefix with no model call
(`observe_r1.py`, session scratchpad): for the medical-assistant-lead seed the prefix has
`<career_corpus` and no `<resume `, does not contain `resume.text`, and contains neither issuer.
Real readers of `resume.text`: the judge (`evals/runner.py:1261,2332`); grounding/claims sources
(`evals/runner.py:2045,2052,2110`, `hardening.assemble_source_union`); keyword overlap
(`db/build_context.py:134-139`); product prompts only in fallbacks: empty-corpus legacy prefix
(`analyzer.py:1616-1626`, `:1782`), corpus refine with no draft (`analyzer.py:3311-3312`), cover
letter with no résumé (`blueprints/generation.py:1906-1912`); iterate-clarify signals with no draft
(`blueprints/analysis.py:763-766`). Corrected in CHANGELOG, TUNING_LOG, both dossiers, item 196.

**Observation for the owner:** `<career_corpus>` (`analyzer.py:1671-1727`) carries experiences,
titles and bullets only: no education, no certification, so no field and no issuer.
`<candidate_profile>` carries `Certifications:` names and `Education:` institution names only
(`analyzer.py:1637-1638`). The product's main corpus-mode prompts never see field or issuer,
before or after this branch. Nothing changed for this.

### Finding 2: mostly true, one part wrong

Both readers added to the dossier (rows 5b, 5c), row 10 corrected. `specificity_density` in the
iterate-clarify no-draft fallback moves 0.556 → 0.667 on the medical-assistant-lead seed (I did not
reproduce the reviewer's 0.5 → 0.833 sample; different input). **`quantification_rate` does not move
on that path:** `compute_iteration_signals` returns only `verb_diversity`, `specificity_density`,
`grounding_overlap`, `keyword_coverage` (`hardening.py:2593-2602`), and `compute_quantification_rate`
is called only at `evals/runner.py:427`, on the generated résumé. No call site changed; a possible
Experience-section-only filter is described under `## Deferred` for the owner.

### Finding 3

- (a) Doubled field: true; fixed. Whole-word, case-insensitive, whitespace-normalised match
  (so "CS" inside "Physics" is still shown; guard test added in the fix commit).
- (b) `EDUCATION_FIELD_SEPARATOR` exists (`json_resume.py:670`, `" — "`), used through
  `education_position_text` (`:673-692`) by the `.docx` writer, the markdown round-trip and mirrored
  by the persona templates. The line now calls that helper (degree as `area`, field as `studyType`,
  the mapping `corpus_to_json_resume._collect_education` uses). One stated divergence: when the
  field is dropped as already in the degree, the rendered résumé still shows `degree — field`.
- (c) Whitespace-only degree, field, issuer, issued now absent; fixed.
- (d) Issuer-only, issued-only, field-only tests added; they passed before the round-1 fix too
  (the first version already handled them), so they are pins, not red tests.

Final formats:
- Education: `- <degree> — <field>, <institution> (<start> — <end>)`, e.g.
  `- B.S. — Computer Science, Lakeshore University (2013)`.
- Certification: `- <name> — <issuer>, <issued>`, e.g.
  `- Phlebotomy Certificate — Clinical Skills Council, 2013`; bare `- <name>` when neither.

### Finding 4: checks (each by its own exit code)

| Command | Exit | Summary |
|---|---|---|
| `python -m ruff check .` | 0 | All checks passed |
| `python -m ruff format --check .` | 0 | 456 files already formatted |
| `python -m mypy .` | 0 | no issues found in 472 source files |
| `PYTHONUTF8=1 python -m pytest tests/test_build_context_db.py tests/test_hardening.py tests/test_eval_runner.py tests/test_golden_set.py tests/test_seed_import.py tests/test_bootstrap.py tests/test_experience_soft_retire.py tests/test_profile_edits_reach_context.py tests/test_app_iterate_clarify.py tests/test_regenerate_cover_letter.py tests/test_cover_letter_detached.py tests/test_corpus_mode_prompt.py tests/test_json_resume.py -q -p no:randomly` | 0 | 777 passed in 47.55s, no reruns |
| `python -m scripts.work_items check` | 0 | OK (201 files) |

Tenure: the new lines still start with `- `, and `_CORPUS_ROLE_RE` is anchored at `^###`, so 3a-3c
cannot affect it; the role-header test (`test_new_lines_are_not_read_as_role_headers`) still passes.

End to end re-run (stubbed client, same script with the new expected string), exit 0: the judge's
`original_resume` equals the built text in all 3 payloads and carries
`Certificate — Medical Assisting, Lakeshore Career College` and
`Phlebotomy Certificate — Clinical Skills Council, 2013`.

The first commit attempt for `0963b74` was refused by the `ruff-changed` hook ("staged Python files
are not ruff-formatted"); the line was reflowed with Edit as `ruff format --diff` showed, then
committed. No hook was bypassed. No hard stop hit.

---

## Fix round 2 (final)

This section holds over the earlier ones where they conflict (the round-1 dedupe is gone).

### Commits

| Commit | What |
|---|---|
| `a38fafd` | Red: dedupe tests replaced by `test_degree_and_field_text_equals_the_product_rendering` (3 rows); on the dedupe code `2 failed, 7 passed` (rows `B.S. in Computer Science`/`Computer Science` and `B.A.`/`A`) |
| `88cb5e8` | Fix: the education line calls `json_resume.education_position_text({"area": ed.degree, "studyType": ed.field})` directly; `_education_study_text` deleted; `education_position_text` and its other consumers unchanged |
| (next) | Doc corrections and this section |

### A. Dedupe removed

The corpus line now calls the shared function directly, with `_collect_education`'s mapping, so its
degree-and-field text equals the product rendering's for the same row (pinned against the real
`corpus_to_json_resume._collect_education` + `education_position_text` path on a DB row). Blank
handling is the shared function's own (it strips each part and drops a blank one), so no extra code.
Final lines:
- `B.S.` / `Computer Science` → `- B.S. — Computer Science, Lakeshore University (2013)`
- `B.S. in Computer Science` / `Computer Science` → `- B.S. in Computer Science — Computer Science, …`
  (same as the product; recorded under "Observations not acted on" in the diagnosis, with the
  `static/app.js:4849` placeholder `'e.g. B.S. Computer Science'`).

No golden seed was affected by the dedupe (reviewer: 0 fields dropped across 135 seeds), so no
figure measured in the dossiers moves; not re-measured.

### B. Corrections

- `docs/dev/diagnosis/judge-source-field-issuer.md:15`: now says the text is stored as
  `resume.text` and product prompts read it only in fallbacks.
- Item 196 line 20 (original filing): sentence kept, followed by a dated
  `[Correction, 2026-12-09: …]` pointing at the 2026-12-09 update. No item in the repo had a set
  convention for this (only item 137 uses a bold "Correction to item 173:").
- `docs/dev/blast-radius/judge-source-field-issuer.md:9`: product prompts only in the fallbacks of
  rows 5, 5b, 5c. Surface section and row 10a rewritten for the direct call; the "known
  divergence" note removed (no longer true).
- Helper docstring: the helper is deleted; `_synthesize_resume_markdown`'s docstring states the
  call and mapping. CHANGELOG, TUNING_LOG and item 196 now say "joined by the same function, with
  the same column mapping, as the preview, PDF, .docx and .md", not "every rendered résumé".

### Checks (each by its own exit code)

| Command | Exit | Summary |
|---|---|---|
| `python -m ruff check .` | 0 | All checks passed |
| `python -m ruff format --check .` | 0 | 456 files already formatted |
| `python -m mypy .` | 0 | no issues found in 472 source files |
| targeted pytest (same 13 files as round 1) | 0 | 776 passed in 43.47s (777 − 4 removed dedupe tests + 3 pin rows), no reruns |
| `python -m scripts.work_items check` | 0 | OK (201 files) |
