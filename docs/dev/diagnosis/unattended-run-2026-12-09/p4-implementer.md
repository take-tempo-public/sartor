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

## Fix round 1

Reviewer's nine items, each claim checked first by a direct call (scratch probe
`p4_probe.py` against the runner at `b53a4ff`, no model call). Output at HEAD before the fix:

```
claim1 '```' raised IndexError list index out of range
claim1 '[1,2]' raised AttributeError 'list' object has no attribute 'get'
claim3 None UnicodeEncodeError: 'utf-8' codec can't encode character '\ud800' ... exists True size 0
claim4 t.texts/abc/empty.resume.md None
claim5 None FileNotFoundError: [WinError 206] The filename or extension is too long: 'C:\\Users\\...ddd   (reason present, then cut inside the path at 200)
claim6 ['fixture', '2', 'fixture-2']
```

Claims 1, 3, 4, 5, 6 confirmed. **Claim 2 did not reproduce:** the clarify-skip record already
spreads `text_fields` and `sidecar_errors`; the new
`test_clarify_skip_record_carries_the_text_keys` passed before any round-1 code change (red run:
9 failed, 9 passed, it among the passing). The README and dossier sentences were accurate; they
now also name that record explicitly.

| Commit | What |
|---|---|
| `e6db832` | Red tests (items 1, 3 to 8): 9 failed, 9 passed |
| `09f2b63` | The fix in `evals/runner.py` |
| (this commit) | README, CHANGELOG, item 194 note, dossier, this section |

**What landed, per item:**

1. `_grade`: everything after the reply arrives is inside one `try`; the JSON-decode path also
   returns `raw_reply` (as received); any other exception is re-raised as `_UnusableJudgeReply`
   whose `str()` is the original message and which carries the reply. Callers use
   `_judge_error_grade(exc)`: the same `{"score": None, "reasons": [str(exc)], "status":
   "judge_error"}` as before, plus `raw_reply`. `judge_raw` prefers `raw_reply`. The
   distinctiveness judge keeps the reply as received too. **Outcome unchanged**, pinned by
   `test_every_unusable_reply_is_kept_as_received` (bare fence and JSON list: score `None` and the
   same reason; fenced non-JSON: score 0, "judge response was not valid JSON"). Saved text is the
   reply as received, before stripping.
2. No code change (above).
3. Text is encoded before the file is created; on `UnicodeEncodeError` it is re-encoded with
   `backslashreplace` and `sidecar_errors[<name>]` says characters were escaped (the path is
   non-null). Files are opened `"xb"`; an `OSError` after creation unlinks the partial file.
4. Empty or `None` text: no file, path `null`, no `sidecar_errors` entry (also an empty judge
   reply). README says so.
5. `_sidecar_error`: `<ExcType>: <strerror or message>` first, then ` (<path>)` shortened from the
   left to fit 200. Stem capped at 60 (ordinary) / 49 (hashed), rubric label at 40. Remaining limit
   in README and dossier: relative path at most 167 characters (148 with today's rubrics); on
   Windows without long paths an output directory longer than about 90 characters can fail; no
   long-path prefix.
6. Ordinary ids (safe characters only, at most 60) unchanged; others become up to 40 sanitised
   characters + `-` + 8 hex of SHA-256 of the id. Probe after: `['fixture-77710aed',
   '2-cf1c61f6', 'fixture-72726d88']`.
7. Where the RH-2 block deletes a zero-record JSONL, the run's `<trace_id>` directory is removed
   and the `<timestamp>.texts` parent too if empty. A cancel mid-fixture after its text was written
   (with earlier records in the run) leaves that text unreferenced: declared in the README.
8. Tests: one per item 1 (3 shapes), 2, 3, 4 (None and empty), 5 (formatter), 6, 7; the helper
   now reads bytes in binary and compares to the encoded text. Each uses its own tmp `out_dir` and
   redirects `LLM_LOG_PATH` (via `_stub`).
9. Docs corrected to the final behaviour.

**Behaviour change visible outside the sidecars:** `_grade` now raises `_UnusableJudgeReply`
(same message) where it raised `IndexError`/`AttributeError`. The only other direct caller,
`scripts/vector_before_after_eval.py:108`, has no `except`, so it propagates either way (dossier
row 4). No existing record outcome changed.

**Checks (each its own exit code):** red 9 failed / 9 passed; green 19 passed.
`python -m ruff check .` 0; `python -m ruff format --check .` 0; `python -m mypy .` 0 (472
files); the 12-file targeted pytest (same command as above) 0, 452 passed;
`python -m scripts.work_items check` 0.

## Fix round 2

No production change. Tests and docs only.

| Commit | What |
|---|---|
| `8f5a615` | Four new tests (one parametrised over 2 shapes); the no-record test made independent of the poll count |
| (this commit) | Dossier, README, CHANGELOG title, this section |

**Tests, each run against a temporary Edit mutation of `evals/runner.py` and then reverted
(`git diff evals/runner.py` empty afterwards):**

| # | Test | Mutation | Result under mutation |
|---|---|---|---|
| 1 | `test_a_write_that_fails_midway_leaves_no_file` (`Path.open` patched so the `"xb"` handle's `write` raises `OSError(28)` after the file exists) | `path.unlink()` replaced by `pass` | 1 failed (file exists) |
| 2 | `test_rubric_label_and_stem_prefix_are_capped_at_40` | `[:_SIDECAR_LABEL_MAX]` removed | 1 failed (100-character label in the name) |
| 3 | `test_a_hashed_stem_is_pinned` (`日本語` → `fixture-77710aed`) | SHA-256 replaced by `hash() & 0xFFFFFFFF` | 1 failed (`fixture-2114941e`) |
| 4 | `test_iteration_judge_unusable_reply_is_kept` (bare fence, JSON list; `_run_iteration_phase` does call `_grade`) | iteration `except` back to the plain `judge_error` dict | 2 failed (`KeyError: 'judge_raw_reply_path'`) |
| 5 | `test_a_run_that_wrote_no_record_leaves_no_texts`: now cancels at the first poll after the stubbed `generate` ran (a flag), not at poll 4 | `shutil.rmtree(...)` replaced by `pass` | 1 failed |

On the unmutated runner: 23 passed in the class. Unit tests 1 to 3 call `_RunSidecars` directly
and write nothing to the call log; the conftest autouse redirect covers `LLM_LOG_PATH` anyway.
Test 4 redirects it through `_stub`. Each uses its own tmp `out_dir`.

**Docs (items 6 to 8):** dossier Surface bullets (stem rule, empty text, `<reason> (<path>)`
form, the escape note, "yielded no usable grade") and row 2 (iteration phase) rewritten to the
code; README line 33 and the CHANGELOG title say "yielded no usable grade"; the README's
`sidecar_errors` row now states both forms (the error form, whose path is dropped if the reason
nearly fills 200 characters, and the fixed escape note ending `(backslashreplace)`).

**Left stale, by the brief (no production change):** two code comments in `evals/runner.py` still
say "failed to parse" (`run_suite` docstring, the distinctiveness `raw` comment). Wording only.

**Checks (each its own exit code, read from the command's own `PYTEST=` marker, not the
notification):** `ruff check` 0, `ruff format --check` 0, `mypy` 0 (472 files), the 12-file
targeted pytest 0 (457 passed), `python -m scripts.work_items check` 0.
