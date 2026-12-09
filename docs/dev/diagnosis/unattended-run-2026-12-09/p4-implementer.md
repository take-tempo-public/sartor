# P4 implementer report: `feat/eval-keep-generated-text` (item 194 preparation)

> **Role:** implementer (Opus), unattended run 2026-12-09, package P4. Brief: the plan's "P4
> `feat/eval-keep-generated-text`". The extraction-retry look in that brief is not part of this
> report (another agent does it).

## Commits (on `feat/eval-keep-generated-text`, cut from `70cc903`)

| Commit | What |
|---|---|
| `8fc4a4c` | `docs/dev/blast-radius/eval-keep-generated-text.md`: consumer enumeration, before any production edit |
| `c5745e9` | Red tests: `tests/test_eval_runner.py::TestGeneratedTextSidecars` (8 cases), `tests/test_dashboard_routes.py::TestGeneratedTextSidecarsAreInvisible` (1) |
| `93834d7` | The change in `evals/runner.py` (and one unused `type: ignore` removed from the new test) |
| `1881d88` | `CHANGELOG.md` Unreleased entry, `evals/README.md`, dated note on item 194 |
| (this file) | Report |

## What was built

**Layout.** Beside `<out_dir>/<timestamp>.jsonl`, a per-run directory
`<out_dir>/<timestamp>.texts/<trace_id>/` holding per fixture:

- `<stem>.resume.md`, `<stem>.cover_letter.md`: the exact generated text, written once, UTF-8,
  `newline=""` (no CR LF translation; a test feeds a CR LF and reads it back byte-equal),
  exclusive create (`"x"`), so a clash is a recorded error, never an overwrite.
- Only on a judge parse failure: `<stem>.judge.<rubric>.txt` (rubric judges, including
  `iteration_quality`) or `<stem>.distinctiveness-judge.txt`.

`<stem>`: fixture name with every run of characters outside `[A-Za-z0-9._-]` replaced by `_`,
leading/trailing `.`/`_` stripped, capped at 80, `fixture` if empty, `-2`, `-3`… on a
case-insensitive clash within the run.

**Why two files, not one with separators:** each file then equals the generated text exactly
(a test asserts equality), and no separator can be confused with content.

**Why `<timestamp>.texts/<trace_id>/`:** two runs in the same second append to one JSONL (memory
note), so the timestamp alone would collide; the trace id is unique per `run_suite` call and is
already on every record, so a reader can tell which run wrote what. The directory sits next to its
JSONL and never matches a `*.jsonl` glob.

**New record keys (additive; `SCHEMA_VERSION` stays 3):**

- `generated_resume_path`, `generated_cover_letter_path`, `sidecar_errors` on every record written
  after generation succeeded: per-rubric records, the clarify-skip `pipeline_error` record, the
  iteration record (including `scenario_misaligned` and its `pipeline_error`), and the
  `eval_composite` record. Paths are relative to `out_dir`, POSIX separators.
- `judge_raw_reply_path` only on a record whose judge reply failed to parse.
- `distinctiveness_raw_reply_path` on the fixture's records only when the distinctiveness reply
  failed to parse.
- The generate-failure `pipeline_error` record gets no new key: there is no text.

**On a write failure:** the path is `null`, `sidecar_errors[<name>]` holds
`"<ExcType>: <message>"` (at most 200 characters; names `resume`, `cover_letter`, `judge_raw`,
`distinctiveness_raw`), a warning is logged, and the fixture, its scores and its record proceed.
`OSError` and `ValueError` (a lone surrogate) are caught.

**Raw replies for successful parses: not kept.** Not free: about 900 extra files on a full golden
run for text the record already holds parsed; `judge_request_id` joins to the call-log row. The
raw reply kept is the one `_grade` already returned: after `.strip()` and the removal of a
surrounding Markdown fence, not the byte-exact API text.

**Code:** new `_RunSidecars` (in `evals/runner.py`, after `_iteration_payload`); `run_suite`
creates one per run after the trace id, writes the two texts right after the pipeline succeeds
(before any later cancel point), pops `raw` from the distinctiveness result before `det_metrics`
is embedded, and merges the keys into the four record literals. `_run_iteration_phase` gains
optional `sidecars` / `sidecar_stem` (default `None`: unchanged record). `_score_distinctiveness`
adds `raw` to its failure dict only when a reply arrived. `_grade` unchanged. `--out-dir` gained
a help string; `run_suite`'s docstring names the directory and keys.

**Efficiency:** each text written once per fixture; no results-file re-read; no extra model call;
the record carries paths, not text; the only per-record cost is a small dict. `mkdir(exist_ok)`
runs once per file write (a syscall, accepted for simplicity).

## Consumer table (summary; full table in the dossier)

18 rows. Updated: the runner's record literals, `_run_iteration_phase`, `_score_distinctiveness`,
`--out-dir` help, `evals/README.md`, CHANGELOG, item 194. No change (with reason): `_grade`,
`_load_baseline_scores`, `hardening.is_candidate_record`, the dashboard readers and template,
`evals/tune.py:load_scores`, `blueprints/diagnostics.py` console runs, `scripts/vector_before_after_eval.py`,
`tests/conftest.py` redirect and session check, the six `run_suite`-driving test files,
`dashboard/README.md`. Negative greps: 0 hits for the new key names before the change; 0 exact
key-set assertions on a record in the eval/dashboard tests.

**Globs checked:** `evals/runner.py:742` and `dashboard/routes.py:119`, both
`glob("*.jsonl")`, non-recursive: match neither the `.texts` directory nor its files. No change
needed. `tests/conftest.py:87` lists top-level names of the real `evals/results/`: a stray
`.texts` directory from a test would now fail the session (the item 179 backstop covers sidecars
unchanged). `evals/golden_set.py:827` `rglob` is over the golden tree, not `out_dir`.

**Gitignore:** `git check-ignore -v evals/results/x/y.md` gives `.gitignore:62:evals/results/*`;
the only tracked files there are `.gitkeep` and `baseline_v1.json`. Sidecars cannot land in a
tracked path at the default location. (A caller passing `--out-dir` into a tracked directory
could; that was true of the JSONL already.)

## Red and green

Red (`c5745e9`, before the change), command
`PYTHONUTF8=1 python -m pytest tests/test_eval_runner.py::TestGeneratedTextSidecars tests/test_dashboard_routes.py::TestGeneratedTextSidecarsAreInvisible -q -p no:randomly`:
`7 failed, 2 passed`. Failures: `KeyError: 'sidecar_errors'`, `KeyError: 'judge_raw_reply_path'`,
`KeyError: 'generated_resume_path'` (×4), `ImportError: cannot import name '_RunSidecars'`. The
2 passing are the no-change consumer tests (baseline loader, dashboard), green before and after
by design.

Green (after `93834d7`), same command: `9 passed`, exit 0.

## Checks (each by its own exit code, no pipe)

| Check | Exit |
|---|---|
| `python -m ruff check .` | 0 |
| `python -m ruff format --check .` | 0 (first run 1: one line in `evals/runner.py`, fixed by Edit) |
| `python -m mypy .` | 0, "no issues found in 472 source files" (first run 1: an unused `type: ignore` in the new test, removed) |
| `PYTHONUTF8=1 python -m pytest tests/test_eval_runner.py tests/test_dashboard_routes.py tests/test_eval_golden_runner.py tests/test_eval_run_identity.py tests/test_eval_spend.py tests/test_golden_reachability.py tests/test_annotation_routes.py tests/test_candidate_records.py tests/test_judge_call_provenance.py tests/test_model_overrides.py tests/test_tune.py tests/test_dashboard_copy.py -q -p no:randomly` | 0, 442 passed |
| `python -m scripts.work_items check` | 0 |

The full gate was not run (brief).

## Deferred

- `docs/wiki/pages/eval-harness.md` describes record fields. `scripts/wiki_relevance.is_wiki_relevant`
  returns True for `evals/runner.py` and `evals/README.md`, so the scoped wiki pass (plan roles
  table) is due for this branch. Not done by the implementer.
- No dashboard or console view of the sidecars (out of scope: hand-read from disk).
- Raw replies for successful parses (reason above).

## Surprises

- `_grade` already returned the raw reply on a parse failure; only the record builder dropped it.
- The distinctiveness judge also swallowed its unparseable reply; it is now kept too (the brief's
  "the judge's raw reply" read as covering every judge).
- A golden fixture name contains no character outside the safe set as far as the tests reach, but
  `case_id` is `<suite>/<name>`, so the sanitiser is not idle in principle. Not measured over the
  132 golden names.

## Stops

None. No hook blocked a production edit. One Bash call was blocked before it ran
(`block-doubled-backslash` and `block-long-bash-command`: a heredoc append of the test class);
the tests were written with Edit instead. No paid call, no `.api_key`, no prompt, pin or golden
file touched. **Not verified:** a real run against the API.
