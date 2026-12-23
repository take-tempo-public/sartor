# Run a3-commit-gate, unit cites178

Branch `chore/run-a3-commit-gate`. The run's brief is `docs/dev/diagnosis/run-a3-commit-gate.md`.

Item 178, closed. Owner's answer 6: "Convert all 17 to symbol cites (Recommended)".

## What was done

- **The count.** `ALLOWED_LINE_CITES` summed to 15, and the check's own output listed 15. The item's 17 was out of date.
- **Six more, unseen by the check**, on two of the same pages: `(lines` wrapped onto `674–698)`, `(line 929)`,
  `lines 457–458`, `:245-247`, `diagnosis lines 355–360` (all `education-degree-field-rendering`), and the link label
  `_experience_summary_dict:58` (`route-surface`). Emptying the list while these forms stayed invisible would have left
  a way to add new ones, so the check now reads them.
- **All 21 were read against their source.** None had drifted off its claim; nothing goes to the owner. Each is now a
  symbol cite, or a heading for a document.
- **The check** (`scripts/wiki_cites.py`): `ALLOWED_LINE_CITES`, `ratchet` and the `--summary` flag are gone. Each bare
  line cite is an E1 error at its own line, on any page.
- **The rule's wording**: `docs/wiki/SCHEMA.md` (gated, dossier first), `commands/wiki-self-update.md`,
  `commands/wiki-ingest.md`, `agents/wiki-scribe.md`.
- **Three wrong sentences found on the way, corrected.** `diagnostics-console`: the run-lock banner was described as
  under the sticky tabs; the CSS puts the tabs under the banner (found by this session). The same page said five bento
  grids; there are four (found by the auditor). `governance-extraction`: contributors stop at `CONTRIBUTING.md` and the
  code rules in `AGENTS.md`, not at `AGENTS.md` alone (found by the auditor).

## Red first

Against the committed check, as written, 32 of 40 tests failed, most only because `check_page` returned a different
shape. That proves nothing, so the tests were run again through a scratch adapter that converted the old return shape.
On behaviour, seven tests stayed red at first. Five were the unseen forms, each `AssertionError: assert 0 == 1`. The
other two were errors in the adapter; with it fixed, `test_no_page_has_an_allowance` was red for the right reason
(`AssertionError: assert [] == ['E1', 'E1']`) and the shipped-wiki test passed. With the new check and the pages not yet
converted, `test_the_shipped_wiki_has_no_cite_violations` failed on all 21. After the conversion, 40 passed.

## Audits

Fresh `wiki-grounding-auditor` per page, on the changed passages, told to refute:

| Page | Supported | Drifted | Unsupported |
|---|---|---|---|
| `diagnostics-console` | 3 | 0 | 1 (the count of grids; corrected) |
| `document-rendering` | 8 | 0 | 0 |
| `education-degree-field-rendering` | 15 | 0 | 0 |
| `governance-extraction` | 5 | 0 | 1 (where contributors stop; corrected) |
| `route-surface` | 4 | 0 | 0 |
| The two corrections, by another fresh auditor | 2 | 0 | 0 |

Cite check, `wiki_cites --base HEAD --strict-removed`: OK, 0 violations, 0 removed cites. The wiki checkpoint is not
advanced, and `docs/wiki/log.md` and the coverage ledger have no entry yet: that is `closeout`'s scoped pass.

## Refusals

- `block-doubled-backslash`, twice, and `block-long-bash-command`, once, on heredoc'd scripts. Way through, as each
  message names it: the Write tool.
- The interrogative witness's one pause. The identical call was re-run.
- `verify-binary-on-path`, on `free`. The command was run without it.
- `require-consumer-enumeration`, on `docs/wiki/SCHEMA.md`. The plan and the brief name the dossier
  `chore-run-a3-commit-gate.md`, but the guard drops the branch type and reads `run-a3-commit-gate.md`. The dossier was
  moved to the path the message names; the enumeration had been written and committed before the edit.

## Limits, and what was not seen

- A `lines N-M` reference in a paragraph that names no code path is still not seen, nor is "Line 4" with a capital.
- A port written as `:5000` in backticks, in a paragraph that names a code path, would be reported as a line cite. No
  page has one today.
- The auditors read the changed passages (on the education page, two whole sections), not whole pages.
- The gate's result and free memory at its start are in the unit's card: nothing may be committed after a fast gate.
