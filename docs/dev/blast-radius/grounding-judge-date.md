# Blast radius — grounding-judge-date

> **Branch:** `fix/grounding-judge-date`
> **Status:** enumeration complete for the scope below. Re-derived by me on the tree at `6ba98df` (greps below); the earlier subagent report is not relied on.

---

## Surface

What changes, and the exact symbol or section:

- `evals/runner.py`:
  - a new module seam `_clock_today: Callable[[], date] = date.today`, read once per `run_suite` call;
  - a new helper `_fixture_as_of(fdir, today)`: the golden set's `ASOF` for a fixture whose `_suite_of(fdir)` is `golden-v1`, otherwise `today.isoformat()`; it imports `evals.golden_set` lazily and only for a golden fixture;
  - the main grading payload (`payload = {...}`, the per-rubric loop, around `:2276`) gains `"as_of"`, placed right after `"fixture"`;
  - the main grading record (`record = {...}`, around `:2317`) gains `"as_of"`.
- `evals/rubrics/grounding.md` and `evals/rubrics/keyword_coverage.md`: an `as_of` bullet in `## Inputs`, and one sentence on the `expected.forbidden_inventions` bullet saying each pattern is matched literally (so `10\+ years` means the characters "10+ years", not any number of years). The existing phrase "MUST NOT appear in the generated output" in `grounding.md` stays byte-for-byte, because `evals/golden_set.py:469` quotes it in a comment.
- `tests/test_eval_runner.py`: new tests, and the `TestJdLabelOnRecords` docstring (it states the rule "judge-input payloads must never change silently").

Not changed: `_grade`'s signature, `_iteration_payload`, `_score_distinctiveness`, the other four rubrics, any golden cell, `evals/golden_set.py` (read, not edited).

---

## Enumeration

Commands run on the tree at `6ba98df` (Grep tool, whole repo unless a glob is stated):

1. `\b_grade\(` in `*.py`: 15 hits. Production: `evals/runner.py:818` (the definition), `:1410` (iteration phase, its own payload), `:2290` (the main payload being changed); `scripts/vector_before_after_eval.py:108` (its own payload and a tempfile rubric). Tests: `tests/test_eval_runner.py:121,136,151,164,183` and `tests/test_judge_call_provenance.py:88,107,120,130,141,151,171,198`, all calling the real `_grade` with dummy payloads (`{"fixture": "test"}`, `{}`, `{"x": ...}`).
2. `rubric_versions?\b` in `*.py,*.html,*.js,*.json,*.toml`: 5 hits, all in `evals/runner.py` (`:1730` computes the hash; `:1964`, `:2177`, `:2238`, `:2339` write it into records). **No reader anywhere.** Negative result: 0 hits in `dashboard/`, `static/`, `hardening.py`, `tests/`.
3. `"as_of"|\bas_of\b` outside `docs/`, `evals/results/`, `node_modules/`, `docs-site/`: **0 hits**. The name is free; nothing reads or writes it today.
4. `grounding\.md|keyword_coverage\.md|RUBRICS_DIR` in `*.py,*.toml,*.json,*.yml,*.yaml`: `evals/runner.py:123,939` (directory and glob), `evals/golden_set.py:469` (a comment quoting grounding.md), `evals/annotation.py:94,114` (comments; its `ALLOWED_FAILED_RULES` copy of the rubric slugs is untouched because no slug is added), `tests/test_eval_catalog.py:261` (asserts the file exists), `tests/test_avatar_streaming.py:86,398` (a different file, `generation-and-grounding.md`). **No test, lock or catalog entry pins the text or hash of either rubric.**
5. `_clock_today` in `evals/*.py`: 0 hits. The seam is new in `evals/`; `analyzer._clock_today` (`analyzer.py:3069`) is a separate seam for the letter date.
6. Docs that describe the payload: `agents/eval-judge.md:13` (generic: "a JSON payload containing the original resume, generated artifacts, expected qualities, and any per-fixture configuration"), `evals/README.md:116,975` (generic: "the materials to grade as a JSON payload"; "name the fields of the payload"), `docs/wiki/pages/eval-harness.md:121,135` (the rubric's role). None lists the payload's keys.

From the earlier read-only survey this session, re-checked above where marked: no eval record is schema-validated (`evals/schemas/` holds only `context_set.schema.json`; readers `dashboard/routes.py:86-121` and `evals/tune.py:59-84` ignore extra keys); `scripts/prompt_lock.py` covers analyzer prompts only; `scripts/enforcement/blast_radius.py` has no entry for `evals/runner.py` or `evals/rubrics/` (so the hook will not gate these edits, and this dossier is written because C-10 binds anyway). Those three I did not re-run here.

---

## Consumers

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `evals/runner.py:2276` main grading payload | update | Gains `as_of`. It is rebuilt inside the per-rubric loop, so `as_of` reaches **all six** non-iteration rubrics (ats_format, callback_likelihood, clarification_quality, grounding, keyword_coverage, tone). The four that do not mention it will see an extra field; the probe measured only `grounding`. |
| 2 | `evals/runner.py:2317` main grading record | update | Carries `as_of` so a stored score says which date it was graded against. Readers ignore extra keys. |
| 3 | `evals/runner.py:1210` `_iteration_payload` and `:1410` | no change | Its own payload, for `iteration_quality`, which does not count tenure. |
| 4 | `evals/runner.py:541` `_score_distinctiveness` | no change | Builds its own prompt; no rubric file; no year counting. |
| 5 | `scripts/vector_before_after_eval.py:104-108` | no change | Builds `{question, retrieved}` against a temporary relevance rubric. |
| 6 | `blueprints/diagnostics.py` (`/api/eval/run`, `/api/tune/run`) | no change | Reach the payload through `run_suite`; their callers inherit the field. |
| 7 | `tests/test_eval_runner.py:121-183`, `tests/test_judge_call_provenance.py` | no change | Call the real `_grade` with dummy payloads; `_grade`'s signature does not change. |
| 8 | Test stubs of `_grade` (`tests/test_eval_runner.py` at 429, 544, 608, 644, 701, 955, 1035, 1093, 1241, 1445, 1551; `tests/test_annotation_routes.py:1183`; `tests/test_eval_run_identity.py:50,71`; `tests/test_eval_spend.py:528,540`) | no change | Per the earlier survey they take `*a, **k` or `(client, rubric_path, payload, **k)`; the red-then-green run is the check. |
| 9 | `rubric_version` in records (`runner.py:1730` and four writers) | no change | The hash of each edited rubric changes on new records. Nothing reads it, so no comparison breaks. |
| 10 | `baseline_v1.json` and `_load_baseline_scores` | no change, recorded | A judge-input change makes earlier grounding and keyword_coverage scores not strictly comparable on years claims. `evals/TUNING_LOG.md` gets a dated entry; `baseline_v1.json` predates the change. |
| 11 | `evals/golden_set.py:60` `ASOF` | read only | `_fixture_as_of` reads it. Its other readers (`:1799`, `:1885`, `tests/test_golden_set.py:219,246,1170`) are untouched. |
| 12 | `evals/golden_set.py:469` comment quoting grounding.md | no change | The quoted phrase stays byte-for-byte. |
| 13 | `evals/rubrics/grounding.md`, `evals/rubrics/keyword_coverage.md` | update | The `as_of` bullet and the literal-match sentence. |
| 14 | The other four rubrics | no change (see Deferred) | `ats_format`, `callback_likelihood`, `clarification_quality`, `tone` get the field with no instruction. |
| 15 | `agents/eval-judge.md:13`, `evals/README.md:116,975` | no change | Generic wording; correct as it stands. |
| 16 | `docs/wiki/pages/eval-harness.md:121-138` | update if its text says otherwise | Checked in the docs step, with a scoped `/wiki-self-update`. |
| 17 | `evals/runner.py:2429-2460` the `eval_composite` record, one per fixture | no change | A weighted roll-up of the per-rubric scores, not a judge input; the records it is computed from carry `as_of`. Found by a test of mine that keyed records by fixture and picked this one up (a test bug, fixed; the code was right). |
| 18 | `evals/catalog/costs.json` (`judge_grade` input mean 8957) | no change, declared | The payload grows by about 15 tokens (about 0.2%). Not re-measured. |

---

## Deferred

- **`evals/runner.py:2057`, `run_date=date.today()` for the leak report.** It keeps its own clock. A golden cell's cover letter is dated by the real clock while the judge now uses `ASOF`, so the two can differ by months. The letter's date is not a grounding claim; I did not check whether any rubric reads it. Not touched because the leak report is a separate check.
- **The four rubrics left without the `as_of` instruction.** None of them counts tenure by its own rules, but `keyword_coverage` was seen doing it unprompted (the probe's source records), which is why it is edited and they are not.
- **The "equal to the JD's minimum" reading (`jd_pandering`) and the every-cell `10\+ years` trap.** Not fixed here. The probe showed they keep the score down after the date is fixed (7 and 6 of 12 calls). The owner and I agreed (2026-11-01) to change the dataset in a separate branch and plan: `GENERIC_TRAPS` (`evals/golden_set.py:171`) and the JD's "N or more years" ask (`:1961`) against the summary's years (`:1864`). That changes cells and has to land before the full calibration run.
- **The judge rounding pedantry** (12.8 years against a claimed 13, 2 of 12 calls). Not addressed; it may need a tolerance sentence, decided after the re-run.

---

## Verification

- **A missed consumer would surface as:** a failing existing test in `tests/test_eval_runner.py`, `tests/test_judge_call_provenance.py`, `tests/test_eval_spend.py` or `tests/test_golden_set.py` (all run before and after), or a failing new test. The new tests pin the exact value for a golden fixture (a sentinel `ASOF` proves it is read, not hard-coded) and for a non-golden one (the seam date), that the seam is read once per run, that `_iteration_payload` gains no `as_of`, and that both rubrics name `as_of` (so a renamed payload key cannot silently drop the instruction).
- **Run:** `PYTHONUTF8=1 python -m pytest tests/test_eval_runner.py tests/test_judge_call_provenance.py tests/test_eval_spend.py tests/test_golden_set.py -q`, red before the fix and green after, exit codes read directly. Then `python -m scripts.gate`.
- **Not covered by this enumeration:** whether the other four rubrics' scores shift once they see `as_of` (not measured; only `grounding` was probed).
