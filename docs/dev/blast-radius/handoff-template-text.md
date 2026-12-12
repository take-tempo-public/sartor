# Blast radius — handoff-template-text

> **Branch:** `docs/handoff-template-text` (items 135 and 177 point 11)
> **Status:** enumeration complete, written before the first edit to the template.
> **Decision:** owner, 2026-12-11, question dialog: "Fix all three plus charter". The charter
> sentence is on its own branch (`docs/charter-c9-step-cite`), not here.

---

## Surface

`docs/dev/AGENT_HANDOFF_TEMPLATE.md`, three lines, all inside `<!-- verbatim -->` sections:

| Line | Section | Now | After |
|---|---|---|---|
| `:228` | Binding rules, rule 3 | ``**3. Hooks are not obstacles (see `feedback_hook_discipline`).**`` | ``**3. Hooks are not obstacles (see `AGENTS.md`, "Branch before code changes").**`` |
| `:273` | Hard constraints | ``- Quality gate before every commit: `ruff check .` + `mypy .` + `pytest` `` | ``- Quality gate before every commit: `python -m scripts.gate` `` |
| `:320` | Branch close-out checklist, step 1 | ``1. Quality gate green: `ruff check .` + `mypy .` + `pytest` `` | ``1. Quality gate green: `python -m scripts.gate` `` |

Why these words: `feedback_hook_discipline` is a memory file outside the repo, so an agent that is
not this owner's Claude Code session cannot follow it; the rule it points at is stated in
`AGENTS.md` under "Branch before code changes" ("Escape hatches belong to the user, never to
you"). `scripts/gate.py` is the one definition of the gate and runs more than the three commands
the two lines name. No markdown link is used: links inside verbatim sections break when a handoff
is copied to another directory.

Also changed: `scripts/doc_lints.py`, the one reviewed-exception entry that excused the template's
old gate line (not a gated file; listed here because it exists only for this surface).

---

## Enumeration

Run on `docs/handoff-template-text` at `297676d3`, before any edit.

- `git grep -l "AGENT_HANDOFF_TEMPLATE" -- . ':!docs/dev/handoffs' ':!docs/dev/work/items' ':!docs/dev/ledger' ':!CHANGELOG.md'`:
  48 files. Read by kind below; the ones that read the template's text are rows 1 to 6.
- `git grep -n "feedback_hook_discipline" -- . ':!docs/dev/handoffs' ':!docs/dev/work/items'`:
  9 lines in 6 files. One is the template (`:228`). The rest are records (`RELEASE_CHECKLIST.md:2144`,
  two earlier dossiers, two review files) that name the memory as a memory.
- ``git grep -n "ruff check \.. + .mypy \.. + .pytest" -- . ':!docs/dev/handoffs' ':!docs/dev/work/items'``:
  4 lines. Two are the template (`:273`, `:320`); one is a review finding quoting `pyproject.toml`;
  one is `tests/test_doc_lints.py:152`, a synthetic sentence the lint test feeds itself.
- `grep -rn "AGENT_HANDOFF_TEMPLATE\|handoff template" docs/wiki/pages`: one line,
  `consistency-tracks-enforcement.md:111`, about the recurrence section.
- Earlier probe, not re-run: `docs/dev/blast-radius/handoff-template-drift.md` (2026-12-09) changed
  `:320` in a scratch copy and found every existing handoff blocked on `--event consumed`. That is
  what item 135's option C removed (`docs/dev/prov/SPEC.md` section 4): a handoff is now checked
  against the template at its own stamped commit.

---

## Consumers

| # | Site | Decision | Rationale |
|---|---|---|---|
| 1 | `docs/dev/AGENT_HANDOFF_TEMPLATE.md:228`, `:273`, `:320` | update | The surface. |
| 2 | `scripts/verify_doc_template.py` (`--event consumed`, `--event generated`) | no change | `consumed` reads the template at the handoff's stamped commit, so handoffs written before this edit still pass. `generated` reads the working-tree template, which is the edited one for any handoff written after. Verified after the edit by running `consumed` on an older handoff and `generated` on this branch's own. |
| 3 | Every handoff under `docs/dev/handoffs/` written before this branch | no change | Each is checked against its own commit's template (row 2). They keep the old three lines, which is the record of what they were written under. |
| 4 | This branch's own handoff | update, in order | It must be stamped at a commit that already holds the edited template, or it passes `generated` and is blocked on `consumed` (item 135, 2026-12-11 update). The template edit is committed first. |
| 5 | `scripts/doc_lints.py`, `_REVIEWED_ENUMERATIONS`, the `("docs/dev/AGENT_HANDOFF_TEMPLATE.md", "gate-steps", "Quality gate", ...)` entry | update: remove | It excused the template's partial list of gate steps. The new lines list no steps, so the rule cannot fire there and the entry would excuse nothing. The `deterministic-modules` entry for the same file stays: that line is not touched. |
| 6 | `tests/test_verify_doc_template.py::TestRealTemplate` (three tests that read the live template) | no change | They read headings and the verbatim section titles, not these three lines. Run after the edit. |
| 7 | `tests/test_doc_lints.py:152` | no change | A synthetic sentence for the lint's own test, not the template. |
| 8 | `.claude/workflows/n1-baseline.mjs`, `tests/test_n1_pipeline.py` | no change | They name the template's path and tell the agent to read it; they quote none of the three lines. |
| 9 | `docs/dev/maintainer-lane.md`, `AGENTS.md`, `docs/governance/charter.md`, `docs/dev/prov/SPEC.md` | no change | They cite the template by path. `maintainer-lane.md` step 1 already says `python -m scripts.gate`; this edit is the template catching up with it. |
| 10 | `scripts/enforcement/blast_radius.py`, `scripts/enforcement/guards/require_consumer_enumeration.py`, `scripts/wiki_relevance.py`, `scripts/print_handoff_pointer.py` | no change | Path references only (the registry entry, the guard, the relevance list, a docstring). |
| 11 | `docs/wiki/pages/consistency-tracks-enforcement.md:111` | no change | Describes the recurrence section, not these lines. |
| 12 | Records that quote the old lines: earlier blast-radius and diagnosis dossiers, reviews, `RELEASE_CHECKLIST.md`, work items, `CHANGELOG.md` | no change | Dated records of what the text was. |

### Added 2026-12-11, before a fourth edit: the exit-3 sentence

The owner, in chat on 2026-12-11, on `ci_wait` now exiting 3 for an unintended pre-drain stall
(item 30, `fix/keyboard-reorder-instrument`): "keep exit 3, document it accurately, continue".
The template's close-out step 4 (`:353` to `:356`, a verbatim section) says exit 0 means "no test
needed a retry" and "3 = green-after-retries". Both are now incomplete.

Enumeration, on this branch at `9be4ff44`, before the edit:
`git grep -n -i "green-after-retries\|GREEN WITH RERUNS\|exit 3\|\*\*3 = "` over `*.md`, `*.py`,
`*.mjs` and `*.yml`, leaving out handoffs, work items, dossiers, reviews, `CHANGELOG.md`,
`RELEASE_CHECKLIST.md` and the wiki log, then kept to lines about `ci_wait`, reruns or retries:
9 lines in 8 files.

| # | Site | Decision | Rationale |
|---|---|---|---|
| 13 | `docs/dev/AGENT_HANDOFF_TEMPLATE.md:353-356` | update | The surface. Exit 0 and exit 3 both gain the pre-drain stall. |
| 14 | `docs/dev/maintainer-lane.md:79` (close-out step 4) | update | The same sentence, and the canonical one. |
| 15 | `docs/dev/n1-baseline-pipeline.md:241` | update | "exit 3 = green-after-retries" in the pipeline's PR step. |
| 16 | `scripts/ci_wait.py` (docstring, exit table, label) | no change | Already says both, since `297676d3`. It is the source the three docs are corrected to. |
| 17 | `docs/wiki/pages/code-module-map.md:162` | no change | Corrected and audited on `fix/keyboard-reorder-instrument`. |
| 18 | `scripts/flake_rates.py:117` | no change | "Mirrors `ci_wait`'s 'green, but look' exit 3": names the exit, not its causes. |
| 19 | `tests/test_work_items_closure_bar.py:110` | no change | A fixture string for the closure bar, not a description. |
| 20 | Handoffs written before this edit | no change | Checked against their own commit's template (row 2). |

---

## Deferred

- `CLAUDE.local.md:30`, the other half of item 177 point 11 (a pointer at a memory file by path):
  it is the owner's private, uncommitted file. Not edited.
- `docs/governance/charter.md`, "`AGENTS.md`'s close-out step 4": on `docs/charter-c9-step-cite`,
  because it is a clause amendment that needs the owner's sign-off at merge.
- The mechanism item 135 proposed (a test that the template's close-out block matches
  `maintainer-lane.md`) is not built here.

---

## Verification

After the edit, 2026-12-11:

- `python -m pytest tests/test_doc_lints.py tests/test_verify_doc_template.py -n 0`: 84 passed.
  That includes the 11 `TestConsumeChecksTheTemplateAtTheHandoffsOwnCommit` cases (row 2).
- `python scripts/doc_lints.py`: `OK - 0 blocks, 22 warning(s)` with the reviewed-exception entry
  removed (row 5), so the template's new lines trip no rule.
- A plain compare of an older handoff (`handoff-template-at-own-commit.md`) against the
  working-tree template reports the Binding rules, Hard constraints and close-out sections as not
  matching. That is the expected difference and is why `consumed` reads the template at the
  handoff's own commit. `--event consumed` was **not** re-run on an older handoff here, because it
  writes a ledger event; row 2 rests on the tests above.
- This branch's own handoff is validated with `--event generated` after this commit (row 4).
