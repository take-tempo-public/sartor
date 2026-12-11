# Blast radius — handoff-template-at-own-commit

> **Branch:** `feat/handoff-template-at-own-commit`
> **Status:** enumeration complete, written before the first edit to either surface (2026-12-11).

---

## Surface

- `scripts/verify_doc_template.py`: `main()`, the `--event consumed` path only. Today it
  validates the doc against the template file in the working tree. After this branch it
  validates against the template as it was at the commit named in the doc's provenance stamp
  (`commit=`). New helpers are added; `validate`, `fingerprint`, `read_ledger`,
  `latest_generated_fingerprint` and `append_ledger_event` keep their signatures and behaviour.
  The no-event mode and `--event generated` are not changed.
- `docs/dev/prov/SPEC.md`: section 4 (which template text the checks read) and section 5
  step 2 (consumption). The stamp vocabulary (section 1) and the ledger schema (section 3) are
  not changed: no field is added, removed or renamed, and `schema=1` stays.
- `docs/dev/maintainer-lane.md`, "Starting a session from a handoff" step 2: the template
  argument becomes the full path. Not a gated surface; listed because it quotes the command.

Not touched: `docs/dev/AGENT_HANDOFF_TEMPLATE.md` (a gated surface; items 135 and 177 point 11
stay open for its text).

---

## Enumeration

Run from the repo root on `main` at `9c0e011c`, 2026-12-11. `git grep` searches every tracked
file.

1. Code that names the script:
   `git grep -n "verify_doc_template" -- '*.py' '*.mjs' '*.yml' '*.yaml' '*.json' '*.toml' '*.sh' '.githooks'`
   gave 17 lines outside the script itself, in 11 files. 0 hits in `*.yml`, `*.yaml`, `*.json`,
   `*.toml`, `*.sh` and `.githooks`: no workflow, hook wiring or config runs the script.
2. Code that imports the module or calls a symbol on it:
   `git grep -n -E "import verify_doc_template|from verify_doc_template|from scripts.verify_doc_template|from scripts import verify_doc_template|verify_doc_template\.(validate|fingerprint|main|read_ledger|append_ledger_event|parse_headings|latest_generated_fingerprint|_git)" -- '*.py'`
   gave 1 line: `tests/test_verify_doc_template.py:8`.
3. Code that names the consume event:
   `git grep -n -e "--event consumed" -e '"consumed"' -e "'consumed'" -- '*.py' '*.mjs' '*.yml'`
   gave 6 lines outside the test file: 5 in the script and `scripts/enforcement/blast_radius.py:121`
   (a rationale string). 0 in `*.mjs` and `*.yml`: the N=1 workflow runs `--event generated` only.
4. Another parser of the stamp:
   `git grep -n -i "provenance" -- 'scripts/*.py' 'scripts/**/*.py'` gave 15 lines outside the
   script, none of which reads the stamp line. No code parses `commit=` from a handoff today, so
   there is no existing helper to reuse and no second parser to keep in step.
5. Docs that name the script, outside `docs/dev/handoffs/`, `docs/dev/ledger/`, `docs-site/out/`
   and `CHANGELOG.md`: `git grep -c "verify_doc_template" -- '*.md' <those four excluded>` gave
   43 files.
6. Files that name the spec, same exclusions: `git grep -c -e "prov/SPEC" -e "SPEC.md"` gave 25
   files once the two other `SCHEMA.md` names were filtered out.
7. Every committed handoff's stamp, as data: of 195 files under `docs/dev/handoffs/`, 15 carry no
   `commit=` in their first three lines (sprint briefs, the brief template, the README and
   `scroll-flake-ci-data-rerun-policy.md`); the other 180 were fed as
   `<commit>:docs/dev/AGENT_HANDOFF_TEMPLATE.md` to `git cat-file --batch-check` and all 180
   resolved to a blob. So no stamped handoff in the repo would be blocked for an unresolvable
   commit or a missing template.

---

## Consumers

| # | Site (`path:line`) | Decision | Rationale |
|---|---|---|---|
| 1 | `scripts/verify_doc_template.py` (`main`, consume path) | update | The surface itself. |
| 2 | `docs/dev/prov/SPEC.md` sections 4 and 5 | update | Says which template version each event compares, and the fail-closed cases. |
| 3 | `tests/test_verify_doc_template.py:8` | update | The only importer. New tests are added; the existing imports keep working because no existing signature changes. |
| 4 | `docs/dev/maintainer-lane.md` (session start, step 2) | update | The bare template name fails with exit 2 today; becomes the full path. Its close-out step 2 already gives the full path. |
| 5 | `.claude/workflows/n1-baseline.mjs:144,558,565` | no change | Runs `--event generated` only, which is unchanged. |
| 6 | `scripts/enforcement/blast_radius.py:102,120` | no change | Rationale strings. `:120` says an edit to a verbatim section "can block a handoff already in flight"; after this branch that holds only for a handoff whose stamp commit already carries the edit. The registry entry stays: the template is still a contract, and `generated` still reads the working tree. The wording is `blast_radius.py`'s own gated surface and is left; see Deferred. |
| 7 | `scripts/enforcement/ledger_spool.py:25`, `plan_gate.py:279`, `adapters/claude_context_hook.py:228`, `scripts/work_items.py:28`, `evals/annotation.py:450` | no change | Comments about the ledger reader, the LF rule and the `fingerprint` convention. None of those behaviours changes. |
| 8 | `scripts/wiki_relevance.py:152` | no change | Lists the script as wiki-relevant; that makes the close-out wiki check apply to this branch. |
| 9 | `tests/test_c12_disclosure_gate.py:209`, `tests/test_handoff_pointer.py:130`, `tests/test_tree_walk_gate.py:47` | no change | Comments on the session env fallback and the `commit` field, and the tree-walk registry row for the test file. If a new test walks a directory tree, the row's count at `:47` is updated in the same commit. |
| 10 | `docs/dev/AGENT_HANDOFF_TEMPLATE.md` (4 mentions) | no change | Its verbatim text names `--event consumed` with no arguments and gives the full template path for `generated`. Nothing in it becomes false. Gated; not edited. |
| 11 | `AGENTS.md`, `docs/governance/charter.md`, `docs/dev/handoff-integrity-design.md`, `docs/dev/architecture.md`, `docs/dev/decisions.md`, `docs/dev/n1-baseline-pipeline.md`, `docs/dev/work/SCHEMA.md`, `docs/dev/RELEASE_CHECKLIST.md` | no change, each read at the lines that name the script before the first edit | They describe what the check is for (corrupted input blocks) or quote the `generated` command. Any sentence found to say that consume reads the working-tree template is updated in the same commit as the code and added to this row. |
| 12 | `docs/wiki/pages/consistency-tracks-enforcement.md`, `docs/wiki/pages/eval-harness.md` | decided at close-out | Wiki pages are edited through the scoped wiki pass, not by hand here. |
| 13 | Dossiers, diagnoses, reviews, work items and the archive (the rest of the 43 files in count 5) | no change | Dated records of earlier branches. |
| 14 | `docs/dev/work/items/0135-*.md`, item 177 | update | A dated update each: this branch makes a template edit safe; the edit itself stays open. |
| 15 | The 180 stamped handoffs (count 7) | no change | All resolve. The newest (`merge-guard-direction.md`, `commit=4be56357`) is re-checked after the change as the live case. |

---

## Deferred

- **`scripts/enforcement/blast_radius.py:120`'s rationale wording.** Still true in the narrower
  sense given in row 6. Rewording it means editing the registry, a gated surface with its own
  consumers, for a comment. Left; named in the handoff.
- **`--event generated` against the stamp's commit.** A branch that edits the template and
  stamps its handoff before committing that edit passes `generated` and would block on
  `consumed`. Out of this branch's scope by the plan ("`--event generated` is unchanged");
  stated in the spec and carried to the owner as a question.

---

## Verification

- The importer set is one file, so a signature drift fails `tests/test_verify_doc_template.py`
  and `mypy .` (the script is under strict typing).
- New tests run the consume path end to end against a throwaway git repo, so a caller-visible
  change in exit code or ledger event is pinned.
- After the change, the consume check is re-run without `--event` semantics changing on
  `docs/dev/handoffs/merge-guard-direction.md`, the live case.
