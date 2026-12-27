# Run b-evalprep, unit vocab41

Branch `chore/run-b-evalprep`. The run's brief is `docs/dev/diagnosis/run-b-evalprep.md`. The work: item 41
(`a4-41`: "(a) and (c) together"; the sitting: "Golden facts skills (Recommended)"). No paid call.

## What was done

- **The instruction.** One shared constant, `analyzer.py:_FIELD_VOCABULARY_RULE`, added to the prompts of
  `draft_positioning_summary`, `draft_gap_fill_bullets` and `suggest_skills`. It says: when the evidence already shows a
  kind of work, use the field's standard term for it; take the term from the field, not from the job description; add no
  claim. It has one OK / NOT OK pair. `PROMPT_VERSION` is `2026-12-27.1` and the prompt lock is rewritten.
- **The score.** `evals/field_vocabulary.py`, with a command: which of a profession's golden skill names appear in a
  text. It gates nothing, and a test checks that no product module imports it.
- Item 41 goes from `deferred` to `blocked` (a paid check needs spend approval); `evals/TUNING_LOG.md`, `evals/README.md`
  and the module map have their lines.

## The prompt change is not measured

No real call was made with the new text. What it does to drafts, and whether it raises invented claims, is unknown.

**Why this did not park.** The plan parks a prompt change that cannot be measured, and names the harm: "an unmeasured
prompt reaching calibration". That cannot happen here. `run_suite` never sends these three prompts
(`evals/golden_set.py:REACHABILITY` lists them as `static`), so neither calibration mode reaches them, and the brief
gives this unit the change with "No paid call". This is the unit's reading of the rule. **The owner should know the
text would ship to users unmeasured if the pull request merges and nothing else is done.**

## For the owner

1. **Approve a small paid before-and-after of the three calls (recommended, before the release).** Same inputs, old and
   new prompt, drafts read by hand, with this score beside the grounding checks. No amount is proposed: it depends on
   the cells and repeats chosen.
2. Read first: a job description whose words are not the field's. The summary prompt still asks for "the JD's primary
   domain language", and the new rule prefers the field's term. That tension is known and left in place, because
   removing the older line is a second change.
3. `suggest_skills_from_corpus` and `draft_experience_summaries` also draft text and did not get the rule: the pick's
   design names three prompts.

## The score, checked free

On the 96 committed cell résumés, every one scored highest on its own profession: mean 0.64, lowest 0.57. The
best-scoring other profession had mean 0.08, highest 0.29. Those résumés were written from the same lists, so this shows
the score tells fields apart, not that it measures a draft. Limits, also in the module: a draft that names a skill the
candidate never showed scores higher; "bent conduit" does not count as "Conduit bending".

## Red first

The three rule tests before the prompt edit: `3 failed, 40 passed`.

```
AttributeError: module 'analyzer' has no attribute '_FIELD_VOCABULARY_RULE'
```

The score's own tests were not seen red one by one: before the module existed the whole file failed to import
(`ImportError: cannot import name 'field_vocabulary' from 'evals'`).

## Consumers (C-10)

`analyzer.py` is not on the gated-surface list (`scripts/enforcement/blast_radius.py`). Searched for the three prompt
names and three function names before the edit: the callers in `blueprints/applications.py` pass no prompt text and need
no change; `tests/test_handle_prompts.py` needs the no-ids rule to stay last, and it does.

## Stops, refusals, stale cells

- `block-doubled-backslash` refused one heredoc; the Write tool was used, as its message says. The item-87 pause fired
  once.
- **The first fast gate failed** on `5b3b636e`: 1 failed, 6323 passed. The unit's own new test walked the packages with
  `rglob`, which `tests/test_tree_walk_gate.py` does not allow unlisted. The test now takes its files from
  `tests/_repo_files.py:repo_files`; the gate ran again on the next commit.
- No golden cell went stale here.
- Version `2026-12-26.1` is skipped on purpose: it labels edu105's trial calls and sits in its stash.
- Wiki pages are left for `closeout`'s pass.
- Free memory at the fast gate's start and the gate's result are in the unit's card.
