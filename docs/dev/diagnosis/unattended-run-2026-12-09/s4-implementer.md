# S4 implementer report: `chore/handoff-template-drift` (items 135, 177 point 11)

Branch `chore/handoff-template-drift`. Role: Sonnet implementer. **Stop rule fired: the template was NOT edited.** No hook blocked an edit. No model call.

## Outcome

The plan's S4 stop rule says to make no template edit if the change would make an earlier handoff fail a `consumed` check. It would, on all four handoffs probed. So this package committed docs only: a blast-radius dossier, dated updates on items 135 and 177, and this report. A complete and acceptable outcome per the brief.

## Which lines (quoted before and after; the "after" was applied to a scratch copy only)

| Site | Before (repo, unchanged) | After (scratch copy, probed) |
|---|---|---|
| (a) `docs/dev/AGENT_HANDOFF_TEMPLATE.md:320`, item 135 | `1. Quality gate green: \`ruff check .\` + \`mypy .\` + \`pytest\`` | `1. Quality gate green: \`python -m scripts.gate\`` |
| (b) `:228`, item 177 point 11 | `**3. Hooks are not obstacles (see \`feedback_hook_discipline\`).**` | `**3. Hooks are not obstacles (see \`AGENTS.md\` §"Branch before code changes").**` |

Item 177 does not say what to repoint (b) at; the AGENTS.md section was my candidate, holding the "escape hatches belong to the user" paragraph. Not verified as the owner's preference. The same stale gate text also sits at `:273` (Hard constraints block); item 135 names only `:320`, so it is flagged in the dossier, not touched.

## What `consumed` compares (from `scripts/verify_doc_template.py`)

1. The doc's `<!-- verbatim -->` sections against the same sections of the template file passed on the command line (`:171-196`); the lane passes the live working-tree copy. No template version is recorded.
2. The doc's own fingerprint against the latest `generated` ledger record for that doc path (`:325-337`). The template is not hashed. This check is unaffected by a template edit.

Both lines sit in verbatim sections (rule 3 in `## Binding rules`, step 1 in `## Branch close-out checklist`), so each edit alone changes a section every existing handoff reproduces byte for byte.

## The probe

The script appends a ledger line to `docs/dev/ledger/<session>.jsonl` on every `--event` run, so the probe used its `--ledger-dir` option on a scratch copy of the ledger (the `consumed` path needs the prior `generated` records). Command per run: `python scripts/verify_doc_template.py docs/dev/handoffs/<h>.md <scratch template> --event consumed --agent s4-probe --session s4-probe --ledger-dir <scratch ledger>`.

| Handoff | unedited template (control) | edited scratch template |
|---|---|---|
| `board-closes.md` | consumed, exit 0 | BLOCKED, exit 1 |
| `judge-source-field-issuer.md` | consumed, exit 0 | BLOCKED, exit 1 |
| `seed-import-unknown-keys.md` | consumed, exit 0 | BLOCKED, exit 1 |
| `repo-defects-sweep.md` | consumed, exit 0 | BLOCKED, exit 1 |

Each BLOCKED run reported two verbatim mismatches (Binding rules, Close-out checklist). After the probe `git status --short` was empty and `ls docs/dev/ledger | grep -c s4-probe` gave 0: nothing leaked into the repo. Scratch files: `C:\Users\<acct>\AppData\Local\Temp\claude\s\836646682840\scratchpad\probe\`.

Not verified: each edit blocking on its own (follows from the code and the one-error-per-section output, not run singly); the handoffs of the five branches not yet written.

## What a handoff written from the old template will do after the template changes

Be `blocked` on `--event consumed` (exit 1), which C-9 and the lane make the consuming session's first output and a STOP. The fingerprint check still passes. This applies to every earlier-branch handoff of this run if it is consumed against an edited template; the final handoff of the run, written after the edit, would pass. The lane consumes the newest pointer only, so how many old handoffs will ever be consumed again is not verified.

## Consumers

Enumerated grep-complete in `docs/dev/blast-radius/handoff-template-drift.md` (17 rows). No test, hook, gate step or lint checks the handoffs in bulk against the template, so no test goes red from an edit; the break is only at consume time. `scripts/doc_lints.py:256-269` carries reviewed exceptions whose reason text already says item 135's line is the owner's call.

## Owed to the owner (recorded on items 135 and 177)

- Choose among: (A) edit and re-stamp the handoffs still to be consumed; (B) edit last, after the stack's pointers are consumed; (C) make the lane's consume step check each handoff against the template at its own commit (`git show <commit>:...`), which ends the class but touches the lane and possibly the charter ceremony; (D) leave it. Also whether `:273` goes with `:320`.
- `docs/governance/charter.md:206` was not edited (its own ceremony). The sentence is at `charter.md:239-241` now.
- `CLAUDE.local.md:30` pointer (gitignored) untouched.

## Checks (each by its own exit code, no pipes)

| Check | Exit |
|---|---|
| `python -m scripts.work_items check` | 0 (203 files) |
| `python -m pytest tests/test_doc_lints.py tests/test_verify_doc_template.py` | 0 (60 passed) |
| `python -m ruff check .` | 0 |
| `python -m ruff format --check .` | 0 |
| `python -m mypy .` | 0 (475 source files) |

The gate was not run (not asked). No `CHANGELOG.md` line: no contract changed. Wiki-relevance check: `scripts.wiki_relevance.is_wiki_relevant` returned False for all four changed paths, so no wiki edit is owed.

## Files

- `C:\Dev\sartor\docs\dev\blast-radius\handoff-template-drift.md`
- `C:\Dev\sartor\docs\dev\work\items\0135-close-out-protocol-copies-drift.md` (dated update)
- `C:\Dev\sartor\docs\dev\work\items\0177-repo-defects-found-by-the-memory-sweep.md` (dated update)
- this report
