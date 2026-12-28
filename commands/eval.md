---
description: Run the sartor. eval harness against synthetic or real fixtures.
argument-hint: [--suite synthetic|real|all] [--subset smoke|full] [--fixture NAME] | --eval KIND | --group NAME | --affected-by PROMPT_CONST | --full
allowed-tools:
  - Bash
---

Run `python evals/runner.py $ARGUMENTS` (defaulting to `--suite synthetic --subset smoke` if no arguments are given) and surface the results.

After the run completes:

1. Read the JSONL result file the runner printed at the end of stdout.
2. Report a one-line-per-rubric summary: `fixture × rubric → score (pass/fail)` plus the total elapsed time.
3. If any rubric scored below 4, list its `reasons` so the regression is visible. Quote the specific phrases the rubric flagged.
4. If the runner printed "Not evaluated" (it then exits 5 when every grading passed), list those kinds: the run says nothing about them.
5. Do NOT make code changes based on the eval results. Surface the data and let the human (or `prompt-archaeologist` subagent) decide what to fix.

If `--suite real` stops because it has no fixture it can run, report its message, which names what is missing and the guide, and exit — there's nothing to grade.
