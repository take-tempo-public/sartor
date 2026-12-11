```toml
schema = 1
id = 211
kind = "item"
title = "Merge guard: a line continuation in a shell-fed heredoc hides an expansion from its merge"
status = "open"
decision_owner = "user"
branches = ["feat/handoff-template-at-own-commit"]
refs = [
  "scripts/enforcement/guards/block_merge_to_main.py:_Verdict.raw",
  "docs/dev/diagnosis/merge-guard-direction.md",
  "docs/dev/handoffs/merge-guard-direction.md",
]
summary = "On a feature branch, `git $OPTS \\` then `merge x` on the next heredoc line is allowed; one line is blocked. Not fixed."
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
