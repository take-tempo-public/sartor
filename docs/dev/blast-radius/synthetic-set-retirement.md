# Blast radius — synthetic-set-retirement

> **Branch:** written on `chore/run-b-evalprep` (run `b-evalprep`, unit `consumers`) for the branch that retires the set
> (item 194 scope 5, run C). That branch needs its own dossier under its own slug; it can cite this one.
> **Status:** enumeration complete at `cd58377c`. **No consumer was changed.** The Decision column is a proposal for the
> retiring branch, not an approved plan. Line numbers move: re-run the commands before the first edit.

It replaces the list in [`eval-dataset-v1.md`](eval-dataset-v1.md) (Deferred), which a subagent derived at `77decd4` and
nobody had re-derived.

---

## Surface

`evals/fixtures/synthetic/`, 12 tracked files, which are two different things:

- **Three personas** (`data-scientist-junior`, `pm-senior`, `sre-mid-level`; `resume.md`, `jd.txt`, `expected.json` each).
  All nine files are byte-identical to `evals/anchors/anchor-v1/fixtures/` (`cmp`), so the text survives a deletion.
- **`corpus/role-summary-drafting/`** (`seed.json`, `jd.txt`, `analysis.json`). **There is no other copy.** It must move,
  not go.

And the suite name `synthetic`: the default of the runner and of two console routes, and half of a `case_id`.

---

## Enumeration

Run at `cd58377c`, whole tree. "Live" leaves out `docs/dev/{handoffs,diagnosis,reviews,archive,perf,work,ledger}`,
`docs/dev/blast-radius`, `CHANGELOG*`, `evals/TUNING_LOG.md`, `evals/golden/` and `evals/results/`: records, not consumers.

```
git grep -n -i 'synthetic' (live)                                        -> 417 lines, each read; most use the ordinary word
git grep -n -i -E 'data-scientist-junior|sre-mid-level|sre-mid|pm-senior|role-summary-drafting' (live)
git grep -n -i -E 'Priya Mehta|Jordan Park|Alex Chen|Borealis|Atrium|Lattice Cloud' (live)
git grep -n -E 'profile_from_persona|PERSONAS|SYNTHETIC_DIR|_select_fixtures|_load_fixture\(|_loadable|corpus_drafting_probe|smoke_phase_b1'
git grep -n -E 'run_suite\(' -- '*.py'                                   -> outside tests: runner.py, diagnostics.py x2
git grep -n -E "suite *[:=]|fixtures/" -- '*.js' '*.html'
git grep -n -E 'SARTOR_EVAL_COST|3 fixtures|three fixtures|3 committed|three personas|3-fixture|eval-smoke'
git grep -n -i -E 'evals|fixtures' -- pyproject.toml Dockerfile .dockerignore .github .githooks scripts/wiki_relevance.py scripts/gate.py
```

**The removal run.** A search finds only the names searched for, so the directory was also removed (`git rm -r`) in a
throwaway worktree at `cd58377c` and the whole non-UX suite run there:

```
105 failed, 6121 passed, 17 skipped, 1 xfailed in 1306.86s (0:21:46)
```

The gate on the same commit with the directory in place had 6226 passed, and 6121 + 105 = 6226. So the 105 are the
tests that need the directory. They are in ten files, every one of which the searches had also found.

---

## What the old list had wrong

- **Missed:** `tests/test_dashboard_cost_copy.py` and the price table it guards, `tests/test_education_import_trace.py`,
  `tests/test_seed_import.py`, `tests/test_annotation_routes.py`, and all the docs, agent and command files (consumers 24
  to 28).
- **Not consumers:** `promptfooconfig.yaml` and `evals/anchors/anchor-v1/manifest.json` use the same fixture names but
  read only the anchor directory.
- **Moved:** the hash-locked prompt line is `analyzer.py:1629`, not `:1319`; the route allowlists are
  `blueprints/diagnostics.py:1064` and `:1234`.
- **Listed as reading it, but still passing without it:** `test_eval_golden_runner.py`, `test_zero_pii_clone.py`,
  `test_data_root.py`. The first passes for the wrong reason (consumer 21).

## Traps, found by running it

1. **A missing directory is a green run.** With it removed, `run_suite(suite="synthetic", subset="smoke")` logs "No
   fixtures matched the selection" and returns `exit_code=0`, `n_pass=0`; `--estimate` prints $0.0000 and exits 0. So a
   forgotten `--suite synthetic` in `ci.yml` would turn the `eval-smoke` job green with nothing graded. **Proposal: make
   an empty selection an error first, in its own commit, before anything is deleted.**
2. **`--fixture pm-senior` stops working.** `_select_fixtures` looks in `synthetic/`, `real/` and golden, never in the
   anchor. With the directory removed it raises `Fixture not found: pm-senior`, even with `--suite anchor`.
3. **The committed baseline covers no golden fixture.** `baseline_v1.json` is keyed by the three bare names. The anchor
   shares them, so it keeps its regression check. A golden fixture has no entry, so its regression check finds nothing on
   a fresh CI checkout until a new baseline is captured (paid).
4. **The console's prices depend on the set.** `window.SARTOR_EVAL_COST` is recomputed by a test from the synthetic
   suite and must also equal the anchor's cost. The table stays right if `anchor` becomes the only choice, and is wrong
   for a golden tier of 12 or more fixtures.

---

## Consumers

**Code and configuration**

| # | Site | Proposed decision | Rationale |
|---|---|---|---|
| 1 | `evals/runner.py:932` `_select_fixtures`, name lookup | update | Drop `synthetic`; add the anchor or accept that the names stop resolving (trap 2). |
| 2 | `evals/runner.py:942-945` `_select_fixtures`, `synthetic` and `all` | update | Remove the branch. `all` then means `real` only: rename it, or say so. |
| 3 | `evals/runner.py:1779` `run_suite` default; `:2875-2876` `--suite` choices and default | update | A new default has to be chosen. |
| 4 | `evals/runner.py:3,8-15,965-970,1106` docstrings | update | They use it as the example. |
| 5 | `evals/corpus_drafting_probe.py:79` `FIXTURES_DIR`, docstring `:3-36` | update | The only non-test reader of `corpus/`; moves with it. |
| 6 | `evals/golden_set.py:1610` `profile_from_persona` | decide | It converts a persona to a cell. Only tests call it. Delete it with its tests, or point the tests at the anchor. |
| 7 | `scripts/smoke_phase_b1.py:34` `DEFAULT_JD`, docstring `:11` | update | The anchor's `pm-senior/jd.txt` is the same bytes. |
| 8 | `blueprints/diagnostics.py:1063-1064,1233-1234` | update | Default and allowlist of `/api/eval/run` and `/api/tune/run`. Neither admits `golden-v1` today. |
| 9 | `dashboard/templates/dashboard.html:424-425,611-612` selects; `:824,1336,1407-1410` copy | update | The console offers `synthetic` and `anchor` only. |
| 10 | `dashboard/templates/dashboard.html:1020-1025` price table; `blueprints/diagnostics.py:1053` docstring band | update with 9 | Trap 4. |
| 11 | `.github/workflows/ci.yml:229,242,245` `eval-smoke` | update | Trap 1. Paid and label-gated, so no required check would show a mistake here. |
| 12 | `evals/catalog/{clarify,generate,generate_cover_letter,iterate_clarify}.toml` `cases` | update | `anchor-v1/<name>` resolves in the gate today; the iterating case must have a scenario. |
| 13 | `evals/results/baseline_v1.json` | decide | Trap 3. Keep it for the anchor; its `notes` text is a record. |
| 14 | `analyzer.py:1629`, in `AVATAR_SYSTEM_PROMPT` | update | A "NOT-OK" example quotes `--suite synthetic`. Editing it needs a `PROMPT_VERSION` bump and the prompt lock. |
| 15 | `demo_fixtures.py:16,62,69,136,212` | update | Comments only: the text was copied in, nothing is read. |

**Tests that fail without the directory (105 cases, ten files)**

| # | File | Cases | Proposed decision |
|---|---|---|---|
| 16 | `tests/test_eval_runner.py` | 41 | update: `suite="synthetic"`, literal paths, and counts of three fixtures. The anchor has the same three. |
| 17 | `tests/test_eval_spend.py` | 18 | update: `_synthetic()`; `:95` also expects `corpus` to be the one skipped fixture, which the anchor lacks. |
| 18 | `tests/test_golden_set.py:26` `PERSONAS` | 16 | follows 6 (`TestConverter`, `TestParser`, `TestWaivers`). |
| 19 | `tests/test_dashboard_cost_copy.py` | 10 | follows 9 and 10. |
| 20 | `tests/test_eval_run_identity.py` (8), `tests/test_hardening.py:147,300` (6), `tests/test_education_import_trace.py:27-34` (3), `tests/test_annotation_routes.py:1201` (1), `tests/test_eval_catalog.py:65` (1), `tests/test_seed_import.py:515-522` (1, reads `corpus/`) | 20 | update. The case-id test compares two suites that share fixture names, and `synthetic` and the anchor are the pair it uses. |

**Tests that name it and still pass without it**

| # | File | Proposed decision | Rationale |
|---|---|---|---|
| 21 | `tests/test_eval_golden_runner.py:79,105,178` | update | `:105` and `:178` check that a suite with no seeds is refused. With no directory the list is empty and is refused for that instead, so they pass and prove nothing. |
| 22 | `tests/test_zero_pii_clone.py:102` | update | Allows any path under `synthetic/`. Tighten it when the directory goes. **If `corpus/` moves elsewhere under `evals/fixtures/`, this test fails.** |
| 23 | `tests/test_annotation_routes.py` (its other uses), `tests/test_eval_catalog.py:393`, `tests/test_data_root.py:277`, `tests/ux/regression/test_20261003_run_lock_ownership.py:68` | update with 8 and 9 | They use the suite name with a stubbed run, or in a reason string. A route test that posts `synthetic` gets 400 once 8 drops it. |

**Docs, agents and commands**

| # | Site | Proposed decision |
|---|---|---|
| 24 | `AGENTS.md:273-274`, `CONTRIBUTING.md:95,211,214`, `SECURITY.md:190`, `evals/README.md` (about 30 lines, from `:28` to `:1173`) | update |
| 25 | `commands/eval.md:2-8`, `commands/prompt-tune.md:21,35`, `agents/headhunter.md:34` | update: agents run or read these. `commands/tune-from-annotations.md` runs the anchor and only calls the fixtures "synthetic". |
| 26 | `docs/dev/architecture.md:350,982`, `docs/dev/tooling.md:145`, `docs/governance/metrics.md:85`, `docs/governance/enforcement.md:74`, `docs/dev/eval-redesign-design.md:41-53,692,771,789,1019` | update. Whether the two governance files need the amendment ceremony was not checked. |
| 27 | `docs/wiki/pages/eval-harness.md:35,54-62,123,317-329`, `docs/wiki/pages/corpus-to-output-reach.md:107` | update in the wiki pass |
| 28 | `hardening.py:297,1067,2728,2873`, `tests/test_deterministic_generate.py:7`, `tests/test_hardening.py:962`, `tests/test_corpus_mode_prompt.py:314` | update or leave: comments and docstrings, most of them saying `--suite synthetic` stays byte-identical |

**Checked, not consumers**

- `promptfooconfig.yaml`, `evals/anchors/anchor-v1/`, `.github/PULL_REQUEST_TEMPLATE.md:38-56`: anchor only.
- The Docker image and the wheel: `.dockerignore:16` leaves `evals` out, and `pyproject.toml` names no path to the set.
- `scripts/capture_screenshots.py`, `docs/dev/screenshot-capture.md`, `docs/user/walkthrough-example.md`: their
  "synthetic" candidate is another person with another posting.
- `dashboard/routes.py`: groups by bare fixture name and never reads the suite. Old `synthetic` records stay on its
  charts, merged with the anchor's.
- Test lines using `pm-senior` as a made-up record's label (`test_tune.py`, the dashboard tests, `test_axe_smoke.py`): no
  file is read, and no non-UX one failed.
- `static/app.js`, `docs-site/`: no reference to the set.

---

## Deferred

Everything: this unit changes no consumer. Decisions the retiring branch needs, with a recommendation for each:

1. **What replaces `synthetic` as the default suite and in CI?** `anchor`. It is the same text, so tests, prices and the
   baseline carry over. A golden tier can become the default later, with its own baseline and prices.
2. **Where does `corpus/role-summary-drafting/` go?** Outside `evals/fixtures/`, for example `evals/corpus_fixtures/`, so
   no suite selector picks it up as a broken fixture and consumer 22 can be tightened.
3. **Keep the persona converter?** Delete it with its 16 test cases. No committed cell is a converted one (searched
   `golden-v1/cells` for `"kind": "converted"`: none).

---

## Verification

- The removal run above is repeatable and is the check for a missed test: on the retiring branch the suite must pass with
  the directory gone.
- It cannot see consumers no test covers: 7, 11, 14, 15 and all the docs. Those rest on the searches alone.
- The UX tier was **not** run with the directory removed. Its one use of the suite name (consumer 23) was found by search.
- After the retirement, `git grep -n 'suite synthetic\|fixtures/synthetic'` should return only records.
