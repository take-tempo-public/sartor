# Run b-evalprep, unit flags

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The work: step 4's run-size
flags, `--eval`, `--group`, `--affected-by` and `--full` (`a1-52`: "Yes, code first, paid runs after the freeze"). Code,
tests and docs only: no paid call, no prompt, cell, facts or builder change, so no cell went stale here.

## What was done

- **`evals/eval_catalog.py:select`** names the entries of one flag. A name that matches nothing raises. `--eval` parses
  one file; the other three parse all 24, because membership lives inside the files.
- **`evals/runner.py:resolve_selection`** finds the cases and rubrics that evaluate those kinds, and lists the kinds it
  cannot evaluate with the reason. An unknown case, a case that will not load, an unknown rubric, or cases from two
  suites is an error.
- **`run_suite`** takes optional `cases` and `rubrics`. Without a flag, `main` passes the arguments it always did.
- `--estimate`, `--max-spend`, `--mode`, `--seed` and the override flags work with a selection. `--list` narrows to it.

Seen from the real command line, all free: `--full --estimate` plans 35 calls at a $0.5260 floor and names 20 kinds not
evaluated; `--affected-by SYSTEM_PROMPT --list` prints three kinds; `--eval recommend` is refused with exit 1.

## Choices the owner may want to change

1. **Exit 5.** The catalog has 4 covered kinds of 24, and one mode calls at most 3 of them. A `--full` run that passes
   its gradings would have exited 0 having evaluated 3 kinds. It now exits 5 and names the rest. `--full` therefore
   cannot exit 0 until steps 4 to 6 and 9 are built and the two modes are settled.
2. **`--full` runs one mode.** The design doc says "plus the end-to-end flows". The assemble flow needs a seed the
   synthetic cases do not have, so both flows take two runs.
3. **The flags work now, before the call evals.** A covered kind is scored through the finished document, so
   `--eval clarify` still pays for `analyze` and `generate`. The output and the README say so.

## Red first

`49 failed, 6 passed` in `tests/test_eval_selection.py` before the code. Failure lines:

```
error: unrecognized arguments: --affected-by SYSTEM_PROMPT
TypeError: run_suite() got an unexpected keyword argument 'cases'
```

One of the six is the control (no flag, historical arguments). The other five, the flag-conflict tests, passed for the
wrong reason: an unknown flag also exits 2. They now assert the message too; that half was not seen red. After: 55 passed, and 371
passed across the eight test files that touch the runner, its catalog and the console routes.

## Consumers (C-10)

Neither file is on the gated-surface list (`scripts/enforcement/blast_radius.py`). Searched `run_suite(`,
`_select_fixtures`, `_select_rubrics` and `eval_catalog` in `blueprints`, `scripts`, `evals` and `tests`.

| Site | Decision |
|---|---|
| `blueprints/diagnostics.py` (two `run_suite` calls) | unchanged: keyword arguments, the new ones default to `None` |
| `format_catalog_list` callers | unchanged: no argument still lists everything |
| CI `eval-smoke` and `/sartor:eval` | flags unchanged; the command's text gained the new ones and the "Not evaluated" step |
| `evals/README.md`, design doc 5.2, item 184 | changed |
| `docs/wiki/pages/eval-harness.md` | **deferred to `closeout`'s wiki pass** |

The README's count of catalog entries (23, none exempt) was stale and is corrected to 24, one exempt.

## Not seen

- No real run through a flag: the runs in the tests are stubbed. The first paid one is after the freeze.
- `--affected-by` knows the system prompt a call sends, not constants used inside a user prompt.

## Stops and refusals

- `block-doubled-backslash` and `block-long-bash-command` refused one long heredoc; the Write tool was used, as their
  messages say. The item-87 witness paused the first Write; re-run unchanged, it went through.
- **One pytest run hung.** `pytest tests/test_eval_selection.py -n 4` used about 4 cores for over 2 minutes with none
  of its four workers alive, free memory at 1.57 GB. The unit stopped that process, its own. The same file then passed
  without xdist in 5 seconds, and had passed under `-n 4` minutes before. Why the workers were gone was not seen. If a
  gate's pytest step sits silent with no worker processes, this is what to check for.
- Free memory at the fast gate's start and the gate's result are in the unit's card (the gate runs after this commit).
