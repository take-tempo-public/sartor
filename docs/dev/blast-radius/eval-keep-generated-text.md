# Blast radius — eval-keep-generated-text

> **Branch:** `feat/eval-keep-generated-text` (item 194 preparation, unattended run 2026-12-09, package P4)
> **Status:** enumeration complete, written before the first production edit. Anything found later is added as a new row or under `## Deferred`, not handled silently.

---

## Surface

`evals/runner.py` is not on the C-10 gated list (`scripts/enforcement/blast_radius.py`: it appears in no bucket), so no hook forces this dossier. It is written because the eval result record and the contents of `out_dir` (default `evals/results/`) are shared contracts with several readers (charter C-10).

What changes, all in `evals/runner.py`:

- **New files under `out_dir`:** a per-run directory `<timestamp>.texts/<trace_id>/` (beside the run's `<timestamp>.jsonl`), holding per fixture `<stem>.resume.md` and `<stem>.cover_letter.md` (the exact generated text; no file for an empty or missing text), and, only when a judge reply arrived and yielded no usable grade, `<stem>.judge.<rubric>.txt` (rubric name capped at 40 characters) or `<stem>.distinctiveness-judge.txt` (the reply as received). `<stem>` is the fixture name when it is only `[A-Za-z0-9._-]` and at most 60 characters; otherwise up to 40 sanitised characters, `-`, and 8 hex characters of the name's SHA-256; `-2`, `-3`… on a case-insensitive clash within the run.
- **New, additive record keys:** `generated_resume_path`, `generated_cover_letter_path` (relative to `out_dir`, POSIX separators, `null` when the text was empty or missing or the write failed) and `sidecar_errors` (`{}`, or `{name: "<ExcType>: <reason> (<path>)"}` for a failed write, or the fixed note `"UnicodeEncodeError: characters UTF-8 cannot encode were escaped (backslashreplace)"` when a file was written with escapes) on every record written after generation succeeded; `judge_raw_reply_path` only on a rubric record whose judge reply yielded no usable grade; `distinctiveness_raw_reply_path` only when the distinctiveness reply yielded none. Nothing renamed or removed; `SCHEMA_VERSION` stays 3.
- **Symbols:** `run_suite` (writes the sidecars, merges the keys), `_run_iteration_phase` (new optional keyword `sidecars`, default `None`: unchanged behaviour), `_score_distinctiveness` (on a parse failure after a reply arrived, the returned dict carries `raw`, which `run_suite` pops before `det_metrics` is embedded in any record), new private helper class `_RunSidecars`.
- `_grade` (fix round 1): its JSON-decode failure also returns `raw_reply` (the reply as received); any other failure after a reply arrived (a bare fence: `IndexError`; a JSON list: `AttributeError`) is re-raised as `_UnusableJudgeReply` with the same message and the reply attached. New helper `_judge_error_grade` builds the callers' `judge_error` grade exactly as before plus `raw_reply`.

**Fix round 1 (review of `1881d88`):** an empty or missing text writes no file (path `null`, no error); a text UTF-8 cannot encode is written with `backslashreplace` and noted; a failed write removes the partial file it created; errors read `<ExcType>: <reason> (<path shortened from the left>)`; stems of non-ordinary ids carry 8 hex of a SHA-256 of the id; a run whose JSONL is deleted (no record) removes its text directory. The reviewer's item 2 (clarify-skip record lacking the keys) did not reproduce: the record at `evals/runner.py` (clarify-skip literal) spreads `text_fields`, and `test_clarify_skip_record_carries_the_text_keys` passed before any round-1 change.

---

## Enumeration

Run in Git Bash at the repo root, `git grep -l -E '<pattern>' -- '*.py' '*.js' '*.html'` unless stated.

| Pattern | Files |
|---|---|
| `RESULTS_DIR\|EVAL_RESULTS_DIR\|evals/results` | `dashboard/__init__.py` (docstring), `dashboard/routes.py`, `dashboard/templates/dashboard.html` (copy only), `evals/runner.py`, `hardening.py` (docstring at :637), `scripts/vector_before_after_eval.py` (its own writer), `tests/conftest.py`, 13 test files (`test_annotation_routes`, `test_dashboard_copy`, `test_dashboard_routes`, `test_eval_run_identity`, `test_eval_runner`, `test_eval_spend`, `test_hardening`, 6 under `tests/ux/`) |
| `is_candidate_record\|_load_baseline_scores` | `analyzer.py` (comments), `dashboard/routes.py`, `evals/runner.py`, `hardening.py`, `tests/test_candidate_records.py`, `tests/test_eval_runner.py` |
| `load_scores\|_read_eval_results\|_normalize_eval_record` | `blueprints/diagnostics.py`, `dashboard/routes.py`, `evals/tune.py`, `tests/test_annotation_routes.py`, `tests/test_eval_runner.py`, `tests/test_tune.py` |
| `run_suite\(` | `blueprints/diagnostics.py` (:1118, :1306), `evals/annotation.py` (docstring), `evals/runner.py` (:2850 `main`), 6 test files |
| `eval_composite\|"rubric"\]\|get\("rubric"\)\|judge_request_id\|fixture_hash` | `dashboard/routes.py`, `dashboard/templates/dashboard.html`, `evals/runner.py`, 5 test files |
| `\.glob\(\|rglob\|iterdir\|listdir\|os\.walk\|scandir` over `*.py`, then read for any that list `out_dir` / the results tree | 55 files hit; only these list the results tree: `evals/runner.py:742` `RESULTS_DIR.glob("*.jsonl")`, `dashboard/routes.py:119` `EVAL_RESULTS_DIR.glob("*.jsonl")`, `tests/conftest.py:87` `_REAL_EVAL_RESULTS.iterdir()` (names only) |
| `generated_resume_path\|generated_cover_letter_path\|judge_raw_reply_path\|distinctiveness_raw_reply_path\|sidecar_errors\|\.texts` | **0** — negative result: no collision with an existing name |
| Exact key-set assertions on a record (`set(rec.keys()) ==`, `.keys() ==`, `sorted(record)`) in the 7 eval/dashboard test files | **0** on a record (the one hit, `tests/test_judge_call_provenance.py:111`, is on `request_settings`) — a new key breaks no test by shape |
| `git check-ignore -v evals/results/x/y.md` | `.gitignore:62:evals/results/*` — the default `out_dir` tree is ignored, including any new subdirectory; tracked files there are only `.gitkeep` and `baseline_v1.json` (`git ls-files evals/results`) |

**Globs, what each matches (a new directory or file must not be taken for a result file):**

- `evals/runner.py:742` `RESULTS_DIR.glob("*.jsonl")` — non-recursive, suffix `.jsonl`. Matches neither the `<timestamp>.texts` directory nor anything inside it (`.md`, `.txt`, one level down).
- `dashboard/routes.py:119` `EVAL_RESULTS_DIR.glob("*.jsonl")` — same pattern, same answer.
- `tests/conftest.py:87` `iterdir()` names of the real `evals/results/` — a new top-level `<timestamp>.texts` directory IS a new name there, so a test that writes sidecars into the real results tree fails the session (the item 179 backstop extends to sidecars with no change). Desired.
- `evals/golden_set.py:827` `rglob("*")` — over the golden fixture tree, not `out_dir`. Not affected.
- `scripts/vector_before_after_eval.py` writes `*.jsonl` into the same directory; it lists nothing. Not affected.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `evals/runner.py` `run_suite` record literals (:1992 generate-failure `pipeline_error`, :2226 clarify-skip `pipeline_error`, :2318 iteration, :2389 rubric, :2496 `eval_composite`) | update | Add the generated-text keys to every record written after generation succeeded (:2226, :2318, :2389, :2496). The :1992 record is written when generation itself failed: there is no text, so it gets no new key. |
| 2 | `evals/runner.py` `_run_iteration_phase` | update | It calls `_grade`; an unusable reply reached it either as a returned `judge_error` grade carrying the reply (not JSON) or as a raised error (a bare fence, a JSON list), and both lost the reply. Its `except` now uses `_judge_error_grade` (the same `judge_error` grade, plus `raw_reply`). New optional keywords `sidecars` / `sidecar_stem` (default `None`, so direct callers are unchanged) write the reply as received and add `judge_raw_reply_path`. The generated-text keys are merged by `run_suite` where it updates the iteration record. Pinned by `test_iteration_judge_unusable_reply_is_kept`. |
| 3 | `evals/runner.py:551` `_score_distinctiveness` | update | On a failure after a reply arrived, the returned dict also carries `raw`. `run_suite` pops it before `det_metrics` is embedded, so `deterministic_metrics.distinctiveness` keeps its shape. Callers asserting on it: `tests/test_judge_call_provenance.py:159,183`, `tests/test_model_overrides.py:257` assert on `score`/`summary`/`judge_request_id` only; still hold. |
| 4 | `evals/runner.py:828` `_grade` | update (fix round 1) | Returned `raw` (post-strip) on a JSON-decode failure only; a bare fence or a non-object JSON raised with the reply lost. Now `raw_reply` (as received) on the decode path, and `_UnusableJudgeReply` (same message) on the others. Callers: the two `except` sites in `run_suite` and `_run_iteration_phase` record the same `judge_error` (score `None`, `reasons [str(exc)]`); `scripts/vector_before_after_eval.py:108` calls `_grade` with no `except`, so an unusable reply still propagates, now as `_UnusableJudgeReply` instead of `IndexError`/`AttributeError` with the same message, and on the decode path it reads only `score`/`reasons` (the extra `raw_reply` key is ignored). `tests/test_judge_call_provenance.py:140,170` raise before the reply is read; unaffected. |
| 5 | `evals/runner.py:704` `_load_baseline_scores` | no change | Reads `fixture`, `rubric`, `score`, `timestamp`, `prompt_version` and `is_candidate_record`; glob `*.jsonl` non-recursive (above). A test asserts it reads a record with the new keys, and a directory holding sidecars, unchanged. |
| 6 | `hardening.py:2215` `is_candidate_record` | no change | Reads `prompt_version` and `model_overrides` only; no new key has either name. Candidate runs write sidecars like any other run (the writer does not branch on overrides); a test asserts that. |
| 7 | `dashboard/routes.py:114` `_read_eval_results`, `:86` `_normalize_eval_record`, and every aggregation reading records (`.get` on named keys: pass rate, score trend, heatmap, failure modes, Pareto, groundedness, baseline health, recent-eval table) | no change | None enumerates a record's keys; the normalizer copies the dict and sets defaults. A test asserts the dashboard index renders identically with and without the new keys and a sidecar directory present. |
| 8 | `dashboard/templates/dashboard.html` | no change | Does not embed whole eval records (`tojson` at :1916-1920 is on aggregates; `CALLS` at :2031 is call-log rows). Copy mentions `evals/results/` only. |
| 9 | `evals/tune.py:58` `load_scores` | no change | Reads `status`, `score`, `fixture`, `rubric` of the one file it is given. |
| 10 | `blueprints/diagnostics.py:1118`, `:1306` (console runs), `:1177-1184`, `:1377-1398` (`out_path.name`, `load_scores`) | no change | Default `out_dir` = `RESULTS_DIR` (gitignored); they read `EvalRunResult.out_path`, which is unchanged. Sidecars from console runs land in the same ignored tree. |
| 11 | `evals/runner.py:2850` `main`, `--out-dir` (:2659) | update (help text only) | `--out-dir` has no help string; add one naming the sidecar directory. Behaviour unchanged. |
| 12 | `scripts/vector_before_after_eval.py` | no change | Separate writer into the same directory; reads no eval record. |
| 13 | `tests/conftest.py:72-80` (redirects `RESULTS_DIR`), `:85-122` (session check) | no change | Redirect covers sidecars (they live under `out_dir`). Session check sees a new top-level directory name (above). |
| 14 | Tests driving `run_suite` with a stub: `tests/test_eval_runner.py`, `test_eval_golden_runner.py`, `test_eval_run_identity.py`, `test_eval_spend.py`, `test_golden_reachability.py`, `test_annotation_routes.py` | no change expected; run them | Each passes its own `out_dir` (tmp) or relies on the conftest redirect. Sidecars will now appear under those tmp dirs; no test lists `out_dir` (grep above: 0 `iterdir`/`glob("*")` on it). Stubs of `_score_distinctiveness` return dicts without `raw`; `pop("raw", None)` handles that. |
| 15 | `evals/README.md` "Interpreting results" (:993-1064) and the flags table (:214) | update | Document the directory and the new keys. |
| 16 | `dashboard/README.md:41` schema table | no change | Lists schema versions, not keys; `SCHEMA_VERSION` is unchanged. |
| 17 | `docs/wiki/pages/eval-harness.md` | deferred (see below) | Wiki pages are changed by the run's scoped wiki pass, not by the implementer (plan, roles table). |
| 18 | `CHANGELOG.md`, `docs/dev/work/items/0194-*.md` | update | Unreleased entry; dated note on item 194. |

---

## Deferred

- **`docs/wiki/pages/eval-harness.md`** (it describes record fields): the plan assigns wiki edits to the `sartor:wiki-scribe` / `sartor:wiki-grounding-auditor` pass at package close, after `scripts/wiki_relevance.py` decides relevance. Not edited here.
- **Raw judge replies for successful parses are not kept.** Not free: one extra file per fixture × rubric (7 rubrics × 132 fixtures in a full golden run, about 900 files) for text the record already carries in parsed form (`score`, `reasons`, `failed_rules`). The call log keeps the judge's `api_request_id` (`judge_request_id` on the record) for anyone who needs the provider-side record.
- **A `pipeline_error` record whose generation failed** (:1992) gets no new keys: there is no text to keep.
- **No reader displays the sidecars** (dashboard, console). Out of scope: the goal is a hand-read from disk.
- **Declared limits (fix round 1), also in `evals/README.md`:** a relative path is at most 167 characters (148 with today's rubrics); on Windows without long paths an output directory longer than about 90 characters can make writes fail (recorded, not raised; no long-path prefix is used). A run cancelled after a fixture's text was written and before that fixture's first record keeps the text with no record pointing at it (only a run with no record at all is cleaned up).

---

## Verification

- Red tests in `tests/test_eval_runner.py` (`TestGeneratedTextSidecars`), written and committed before the change: each fails on the old runner.
- A missed reader would show as a changed dashboard render or baseline map: two tests compare outputs with and without the new keys / the sidecar directory.
- `python -m pytest` over every test file in row 14, plus `tests/test_dashboard_routes.py`, `tests/test_candidate_records.py`, `tests/test_judge_call_provenance.py`, `tests/test_model_overrides.py`, `tests/test_tune.py`.
- Known limit (C-0): the grep for directory listings is over first-party Python only; a reader outside the repo (an owner's notebook or shell glob such as `evals/results/*`) would now also see the `.texts` directories.
