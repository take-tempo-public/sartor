# Blast radius — handoff-template-drift

> **Branch:** `chore/handoff-template-drift`
> **Status:** enumeration complete. **Outcome: STOP. The template was NOT edited.** The probe
> below shows the wanted edit would make every handoff written from the current template fail
> `--event consumed`. Per the plan's S4 stop rule, the owner decides (see `## Deferred`).

---

## Surface

`docs/dev/AGENT_HANDOFF_TEMPLATE.md`, a gated contract (`scripts/enforcement/blast_radius.py`,
entry "contract"). Two sites were wanted, both inside `<!-- verbatim -->` sections:

| Site | Section it sits in | Text today (line) | Wanted |
|---|---|---|---|
| (a) item 135 | `## Branch close-out checklist (...)`, close-out step 1 | `1. Quality gate green: \`ruff check .\` + \`mypy .\` + \`pytest\`` (`:320`) | `1. Quality gate green: \`python -m scripts.gate\`` (the canonical text, `docs/dev/maintainer-lane.md` §"Branch close-out checklist" step 1) |
| (b) item 177 point 11 | `## Binding rules — no discretion (...)`, rule 3 | `**3. Hooks are not obstacles (see \`feedback_hook_discipline\`).**` (`:228`) | repoint at a file in the repo; the candidate tried in the probe was `(see \`AGENTS.md\` §"Branch before code changes")`, which holds the "escape hatches belong to the user" paragraph |

Item 177 point 11 names two pointers (this one, and `CLAUDE.local.md:30`). Only the template one
is in scope for this package; `CLAUDE.local.md` is gitignored and was not touched.

Both sites were read before any other step. Neither was edited.

**Not in scope, noted so it is not lost:** `:273` in the `## Hard constraints` verbatim section
carries the same stale gate text ("Quality gate before every commit: `ruff check .` + `mypy .` +
`pytest`"). Item 135 names only `:320`. Fixing `:320` alone would leave the template saying two
different things about the gate; whoever does the re-stamp should decide `:273` in the same pass.

---

## Enumeration

### What `--event consumed` compares (read from `scripts/verify_doc_template.py`)

`main()` (`:267`) calls `validate(doc_content, template_content)` (`:302`) and, for `consumed`,
also compares fingerprints (`:325-337`). Two independent checks, both run:

1. **Structure and verbatim, against the template file PASSED ON THE COMMAND LINE.**
   `check_verbatim` (`:171`) compares each `<!-- verbatim -->` section of the doc, trailing
   whitespace ignored, with the same section of the template path given (`:188`). The template is
   whatever file sits at that path now: `docs/dev/maintainer-lane.md:31-32` has the next session
   pass `AGENT_HANDOFF_TEMPLATE.md`, the working tree's copy. No template version is recorded
   anywhere.
2. **Fingerprint, doc against its own history.** `latest_generated_fingerprint` (`:233`) finds the
   latest `generated` ledger record for that doc path; `fingerprint(doc_path)` (`:203`) hashes the
   doc only. The template is not hashed and is not in the ledger record (`:345-355`). So an
   unchanged handoff still passes this check after a template edit.

Check 1 is the one a template edit breaks. A `blocked` result is C-9's "first output, then STOP"
(`docs/governance/charter.md:226-244`, `docs/dev/prov/SPEC.md` §5 step 2).

Does running it write inside the repo? Yes: `append_ledger_event` (`:242`) appends to
`docs/dev/ledger/<session>.jsonl` on every `--event` run. The script has `--ledger-dir`
(`:281`), and the doc must be inside the repo root (`:293`) but is only read. So the probe used
`--ledger-dir` pointing at a scratch copy of the ledger (the `consumed` path needs the prior
`generated` records, so the copy holds all 157 shards). Nothing was written under
`docs/dev/ledger/`; `git status` was empty before and after.

### The probe (decisive question)

Scratch copies (outside the repo): `template-old.md` is a byte copy of the current template;
`template-new.md` is the same with the two wanted edits applied, with edit (b) as in the table
above. Command, per handoff and template:

```
python scripts/verify_doc_template.py docs/dev/handoffs/<h>.md <scratch template> \
  --event consumed --agent s4-probe --session s4-probe --ledger-dir <scratch ledger copy>
```

| Handoff | vs current template (control) | vs edited template |
|---|---|---|
| `board-closes.md` | consumed, exit 0 | **BLOCKED, exit 1** |
| `judge-source-field-issuer.md` | consumed, exit 0 | **BLOCKED, exit 1** |
| `seed-import-unknown-keys.md` | consumed, exit 0 | **BLOCKED, exit 1** |
| `repo-defects-sweep.md` (the handoff this run consumed) | consumed, exit 0 | **BLOCKED, exit 1** |

Every BLOCKED run printed the same two errors, one per edited section:

```
verbatim section does not match template: ## Binding rules ... (template sha256=533d25937ff1, doc sha256=7451375e31ed)
verbatim section does not match template: ## Branch close-out checklist ... (template sha256=fe26d4ee9779, doc sha256=1cb7bb84887f)
```

The control column shows the probe itself works and that the block is caused by the edit alone.
The two sections block independently, so either edit alone would block. That last point follows
from the code (each verbatim section is compared on its own) and from one error per section; it
was not probed one edit at a time.

**Answer to the decisive question:** a handoff written from the old template, checked after the
edit against the new template, is `blocked` on two verbatim sections. Its fingerprint check still
passes; the failure is wholly the verbatim comparison.

### Every other consumer (grep-complete)

Searched the whole tree for `AGENT_HANDOFF_TEMPLATE` and `verify_doc_template` (80 files; 168
handoffs also match, as they cite the template and are listed once below). Also searched
`feedback_hook_discipline` (8 files outside the handoffs, plus 168 handoffs that copy rule 3
verbatim). Negative result: no test, hook, gate step or lint validates the handoffs in bulk
against the template, so no test goes red from an edit. `tests/test_verify_doc_template.py`
walks only the ledger (`:283`, `:318`).

| # | Site | Reads or quotes the template how | Decision |
|---|---|---|---|
| 1 | `scripts/verify_doc_template.py:171-196,325-337` | the comparison above | no change; the behaviour is the finding |
| 2 | `docs/dev/handoffs/*.md` (182 files; 168 carry the old rule-3 text) | each copy of both verbatim sections is the old text | deferred, see Deferred 1 |
| 3 | `docs/dev/handoffs/` of this run's earlier branches (`board-closes`, `judge-source-field-issuer`, `seed-import-unknown-keys` exist now; those for specifics-check, keep-generated-text, S1 to S3 are not yet written) | will be written from the old template on their own branches | deferred, see Deferred 2 |
| 4 | `tests/test_verify_doc_template.py:414-463` (`TestRealTemplate`) | asserts the four verbatim section titles and the C-11 heading; none of the line text | would pass either way; no change |
| 5 | `scripts/doc_lints.py:256-269` | reviewed exceptions for `:273` ("No LLM calls in") and the gate line, reason text: "item 135: the template's verbatim gate line is the owner's decision; every in-flight handoff is validated against it byte-for-byte" | would still match on "Quality gate"; the reason string should be revisited when the owner decides |
| 6 | `scripts/enforcement/blast_radius.py:116-123` | registers the template as a gated contract and states this very risk | no change |
| 7 | `scripts/enforcement/guards/require_consumer_enumeration.py:23` | comment about the guard on the template | no change |
| 8 | `scripts/wiki_relevance.py:229` | lists the template as wiki-relevant | a template edit would trigger the wiki-relevance close-out check; none made here |
| 9 | `docs/dev/maintainer-lane.md:31-32` and §"Branch close-out checklist" step 1 | the canonical text (read-only for this package); fixes WHICH template the consumer passes (the working tree's) | no change; this is the lever for Option C below |
| 10 | `docs/dev/prov/SPEC.md:131-149,151-179` | defines verbatim sections, the `consumed` step | no change |
| 11 | `docs/governance/charter.md:239-241` (C-9; item 135's second line, cited there as `:206`) | C-9 mechanism text; the step-number cite is owed to the owner | not edited, per the plan |
| 12 | `AGENTS.md:162-163`; `docs/dev/handoffs/README.md`; `docs/dev/README.md:75`; `docs/dev/ledger/README.md` | pointers only | no change |
| 13 | `.claude/workflows/n1-baseline.mjs:324,556-566`; `tests/test_n1_pipeline.py:692-706` | the N=1 pipeline tells its sprint agent to read the template and run `--event generated` against it | no change; a handoff it writes after an edit would be from the new text |
| 14 | `docs/wiki/pages/consistency-tracks-enforcement.md:111-118` | cites the template and verifier | no change |
| 15 | `docs/dev/work/items/0135-*.md`, `0177-*.md` | the two items | updated with this finding |
| 16 | `docs/dev/RELEASE_CHECKLIST.md`, `docs/dev/diagnosis/*`, `docs/dev/blast-radius/*`, `docs/dev/handoff-integrity-design.md`, `docs/dev/epic-a-chain-design-corrections.md` and the other prose mentions in the 80-file list | history and design prose | no change |
| 17 | `docs/dev/work/items/0007-*.md`, `RELEASE_CHECKLIST.md`, `docs/dev/reviews/2026-06-product-excellence/*` | name `feedback_hook_discipline` as a memory file | no change; they describe the memory file, not the template site |

---

## Consumers

The surface is `docs/dev/AGENT_HANDOFF_TEMPLATE.md`. Its consumers are, in order of consequence:

1. **`scripts/verify_doc_template.py --event consumed` on every handoff.** Compares the doc's
   verbatim sections to the template passed in, which is the live working-tree copy. Probed above:
   the wanted edit blocks all four handoffs tried. Decision: the template is **not edited** on
   this branch.
2. **The handoffs to be consumed after this stack merges.** The final handoff of the run is
   written from whatever template is live when it is written, so it would pass. Handoffs written
   earlier, from the current template, would be `blocked` if anyone consumes them against an
   edited one. Decision: deferred to the owner (Deferred 1 and 2).
3. **`scripts/doc_lints.py` reviewed exceptions**, **`tests/test_verify_doc_template.py::TestRealTemplate`**,
   **`scripts/wiki_relevance.py`**, **`scripts/enforcement/blast_radius.py`**: all read the
   template by path or by section title and do not depend on the two lines. No change.
4. **Prose citing the template** (AGENTS.md, the lane, SPEC, charter C-9, wiki, N=1 pipeline):
   no change.

---

## Deferred

1. **Whether and how to edit the two lines.** Not decided here; the owner's options:
   - **A. Edit now, re-stamp each affected handoff.** Rewrite the two verbatim sections in every
     handoff that will still be consumed, re-run `--event generated` for each, commit. Needs the
     owner's say-so because handoffs are frozen artifacts (`docs/dev/AGENT_HANDOFF_TEMPLATE.md`
     purpose note), and each re-stamp writes a new `generated` ledger line.
   - **B. Edit last.** Merge the stack in order, consume every pointer that is still wanted, then
     land the template edit on a branch of its own, with the final handoff written from the new
     text. The edit then cannot block a handoff nobody will consume again. The cost is an
     inconsistent template (and the 168 old copies) until then.
   - **C. Check each handoff against the template at its own commit.** Change
     `docs/dev/maintainer-lane.md` step 2 so the consumer extracts
     `git show <handoff commit>:docs/dev/AGENT_HANDOFF_TEMPLATE.md` to a scratch path and passes
     that. Template edits then never block an older handoff. This touches the lane and, because C-9
     names the check, possibly the charter ceremony. It is the only option that ends the class.
   - **D. Leave the template alone** and accept the stale gate line as a known gap, with item 135's
     candidate test (template verbatim step against the lane) not built, since it would be red.
   Which of A to D, and whether `:273` goes with `:320`, is the owner's call. Not verified: how many
   of the 182 handoffs will ever be consumed again (the lane consumes the newest pointer only).
2. **This run's five earlier handoffs.** Written on their own branches from the current template.
   Under A they need the re-stamp; under B, C and D they are untouched.
3. **`docs/governance/charter.md:206` (item 135's second line).** Left to the owner by the plan.
   Note for whoever picks it up: the line number in item 135 is stale. The same sentence is at
   `docs/governance/charter.md:239-241` today ("`AGENTS.md`'s close-out step 4 instruct every
   consuming session to run ... `--event consumed`"), seen in this session; the consumed-event
   rule it cites is now `docs/dev/maintainer-lane.md` close-out step 5.
4. **`CLAUDE.local.md:30`** (point 11's other pointer). Gitignored, outside the repo's tracking;
   untouched.

---

## Verification

- A missed consumer would show as a `blocked` line when its handoff is consumed against the
  edited template. The probe ran that exact path on four real handoffs against both templates
  (control and edited), exit codes above, and read the script rather than inferring from it.
- Repo state after the probe: `git status --short` empty; no `s4-probe` ledger line under
  `docs/dev/ledger/` (checked with `ls docs/dev/ledger | grep -c s4-probe`, result 0).
- Not verified: behaviour of the one-edit-at-a-time cases (reasoned from the code, not run);
  the handoffs of the three branches not yet written.
