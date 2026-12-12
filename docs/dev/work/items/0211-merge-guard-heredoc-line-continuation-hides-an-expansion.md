```toml
schema = 1
id = 211
kind = "item"
title = "Merge guard: a line continuation in a shell-fed heredoc hides an expansion from its merge"
status = "closed"
resolution = "The guard joins continued lines in a heredoc body before placing a merge (PR #242, merged 2026-12-11). Closed at the owner's direction on 2026-12-11. Three other ways to split a command across heredoc lines were not probed and are not covered by this close."
verified_by = [
  "tests/test_enforcement_core.py::TestBlockMergeToMainUnit::test_heredoc_continuation_does_not_hide_an_expansion",
  "tests/test_enforcement_core.py::TestBlockMergeToMainUnit::test_heredoc_continuation_without_an_expansion_beside_the_merge_is_allowed",
]
decision_owner = "user"
branches = ["feat/handoff-template-at-own-commit", "fix/merge-guard-heredoc-continuation"]
refs = [
  "scripts/enforcement/guards/block_merge_to_main.py:_Verdict.raw",
  "docs/dev/diagnosis/merge-guard-direction.md",
  "docs/dev/handoffs/merge-guard-direction.md",
]
summary = "A merge split over two heredoc lines hid its expansion from the guard. Fixed by joining lines; owner to close."
```

Filed on 2026-12-11 at the owner's direction ("File the known bypass"), on
`feat/handoff-template-at-own-commit`. Reported by the third review of item 210's fix and carried,
unchecked, in `docs/dev/handoffs/merge-guard-direction.md`. Checked here before filing. **No fix
on this branch.**

**Observed** (2026-12-11, `block_merge_to_main.decide(command, cwd)` called from a scratch script,
with `cwd` a throwaway repo checked out on `feat/x`; the guard is the one on `main` at `9c0e011c`)

| Verdict | Command (`\n` is a newline, `\` a backslash) |
|---|---|
| BLOCK | `bash <<EOF\ngit $OPTS merge x\nEOF` |
| **allow** | `bash <<EOF\ngit $OPTS \` `\nmerge x\nEOF` |
| BLOCK | `bash <<EOF\ngit -C $DIR \` `\nmerge x\nEOF` |
| allow | `bash <<EOF\ngit merge \` `\n$BRANCH\nEOF` |
| allow | `bash <<EOF\ngit merge x\nEOF` |
| BLOCK | `git $OPTS \` `\nmerge x` (no heredoc) |

The second row is the finding. With `OPTS="-C <a worktree on main>"` the shell joins the two lines
and the merge lands on `main`; the guard allows it. The same text on one line (row 1) and outside a
heredoc (row 6) is blocked.

Rows 4 and 5 are allowed correctly: the expansion there is the branch being merged in, and the
merge lands on the feature branch the command runs on.

**Where** `_Verdict.raw` with `heredoc_body=True` looks for an expansion only on a line that holds
the merge, because prose in a heredoc is full of `$` signs
(`tests/test_enforcement_core.py`, `test_heredoc_prose_with_a_dollar_on_another_line_is_allowed`).
A backslash-newline puts the expansion on the line before. The mechanism is read from the code and
fits the table; it was not confirmed by changing the code.

**Options the review named** (neither built, neither measured for new over-blocks)

1. Join continued lines in a heredoc body before looking for the merge line.
2. Block any shell-fed heredoc that holds both a merge and an expansion anywhere.

**Not known**

- Whether row 3 blocks for the `-C` move rule or for another reason. Not traced.
- Other ways to split a command across heredoc lines (a `$(` opened on one line and closed on
  another, a quoted newline). Not probed.
- Whether anyone has ever written this form. It takes a variable holding `-C <path>` and a line
  continuation inside a heredoc fed to a shell; the previous session judged it not a form written
  plainly or by habit, and recorded that as its own call, not the owner's.

The probe script was in a session scratchpad and is not in the repo. The table above is enough to
rebuild it.

## Updates

### 2026-12-11 -- filed with the observation; the owner decides whether it is worth a fix

### 2026-12-11 -- fixed on `fix/merge-guard-heredoc-continuation` (owner's pick: "Join continued lines (Recommended)")

Dossier, with the probe output before and after: `docs/dev/diagnosis/merge-guard-heredoc-continuation.md`.

- The six rows above were re-run first and gave the same six verdicts. Four red tests (row 2, a double continuation, a quoted delimiter, a CRLF line end) failed on the guard as it was (`4 failed, 3 passed`, commit `1507b7dc`).
- The fix: `_Verdict.raw` joins continued lines in a heredoc body before reading it. The mechanism in "Where" above is now confirmed by the change, not only read.
- `tests/test_enforcement_core.py`: 269 passed, 2 skipped, no retry.
- **Two forms that were allowed are now blocked, and neither is the defect.** Row 4 above (`git merge \` then `$BRANCH`), which this item called correctly allowed, and a prose line that ends in a backslash, holds a `$`, and is followed by a line with `git merge`. In both, the same text on one line was already blocked before this change (checked against the old guard file). They are the existing "a merge beside any expansion in unparsed text" over-block reaching one more spelling; not narrowed, because the older over-blocks are the owner's to discuss.
- **Status left open:** the decision owner is the user. Proposed `verified_by` for the close: `tests/test_enforcement_core.py::TestBlockMergeToMainUnit::test_heredoc_continuation_does_not_hide_an_expansion`.
- From "Not known" above: row 3 was not traced further. Not probed: a `$(` split across lines, a newline inside quotes, `<<-` with tabs, a heredoc the guard does not recognise.

### 2026-12-11 -- closed at the owner's direction (`chore/session-wrap-2026-12-11`)

Owner, in chat, 2026-12-11: "close 211 if you are confident that it is closed". Basis: the mechanism was confirmed by changing it, four cases failed before the fix and pass after, and both test functions run in the gate and CI. PR #242 merged as `6f414379`.

**Not covered by this close:** a `$(` opened on one line and closed on another, a newline inside quotes, `<<-` with tabs, and a heredoc the guard does not recognise. None was probed. Each would be a separate way past the guard, to be filed if found. The two spellings the fix newly blocks are accepted by the owner and listed in `docs/dev/tooling.md`.
