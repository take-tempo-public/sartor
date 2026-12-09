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
