# Run a3-commit-gate, unit closeout: the run record

Branch `chore/run-a3-commit-gate`, cut from `main` `e91b85ad`. The run's brief is
`docs/dev/diagnosis/run-a3-commit-gate.md`; the approved plan governs on conflict. An unattended loop, one headless
session a unit, on 2026-12-23 (local date).

## Units

| # | Unit | Subject | Outcome | Commit |
|---|---|---|---|---|
| 1 | cites178 | Item 178 | Done, closed. A bare line cite in the wiki is an error; 21 converted. | `64d538d1` |
| 2 | stamp44 | Handoff line 44 | Done. `--event generated` checks the stamp's commit. | `17680311` |
| 3 | govtext | A2 handoff lines 4 and 5 | Done. | `03861a73` |
| 4 | gate52 | Item 52's narrow fix | **Parked at its measurement.** Nothing built. | `348b2eab` |
| 5 | commit58 | Item 58 | Done, closed. | `8fbe958b` |
| 6 | commit50 | Item 50 and line 45, local half | Done. Item 50 stays `deferred` on the other half. | `864fae45` |
| 7 | pr50 | Item 50, pull-request half | **Parked on a hook refusal.** Written, not gated, not on this branch. | `ae1dc230` (docs only) |
| 8 | items6 | A2 handoff line 6 | Done. | `34093bd0` |
| 9 | closeout | | This entry. | |

One entry per unit is beside this file. No check this run added was reverted.

## What this unit did

- **CHANGELOG:** one entry for the run.
- **Wiki, scoped pass:** seven wiki-relevant paths. `consistency-tracks-enforcement.md` and `governance-extraction.md`
  no longer say the two item 50 guards are Claude Code only. The auditor's one UNSUPPORTED finding was an older sentence
  that another section of the same source supports; it was left, and the reason is in `docs/wiki/log.md`. The cite check
  passed. The checkpoint is not advanced.
- **Items:** 250 filed (the CI secrets scan passes when its file listing fails; read, not seen). Notes added to 247 (a
  stop on a refusal whose way round is documented but not in the message) and 248 (a second instance).
- **Handoff:** `docs/dev/handoffs/run-a3-commit-gate.md`.

## Gates

- **First full gate, at `8fe48dcd`: FAILED** in the non-browser tests, `1 failed, 5694 passed, 12 skipped, 1 xfailed`;
  free memory at its start 1.94 GB. The failure was this unit's own: a wiki page now cites
  `scripts/enforcement/path_rules.py`, so `test_relevant_overrides_equal_wiki_cited_mixed_files` demanded that file in
  `scripts/wiki_relevance.py`'s `RELEVANT_OVERRIDES`. It is a gated surface: its consumers were listed in the branch's
  dossier (rows 35 to 38) before the edit. The plan did not name the file; the change is that one entry.
- The second gate runs after this commit and the handoff's.

## Refusals

- `block-long-bash-command`, on a heredoc'd script. Its message names the way: the script was written with the Write tool.
- The interrogative witness's one pause. The identical call was re-run.

## Limits, and what was not seen

- This run's pull request is not a live run of the pull-request check: that check is not on the branch.
- Linux had not run any of this branch before the pull request, except the `mypy --platform linux` pass at `03861a73`
  (`gate52.md`) and the one below.
- The full gate and `ci_wait` run after this entry and the handoff are committed. Their results are in the unit's card and
  the session's last message.
