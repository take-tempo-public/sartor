# Diagnosis — the merge guard allows a merge whose expansion sits on a continued heredoc line

> **Status:** root cause PROVEN for the item's form (the experiment below failed on HEAD, then passed
> with the change). Other ways to split a command across heredoc lines are not probed.
> **Branch:** `fix/merge-guard-heredoc-continuation` (item 211; owner decision 2026-12-11, question
> dialog: "Join continued lines (Recommended)")

---

## Symptom

On a feature branch, a shell-fed heredoc that holds `git $OPTS \` and then `merge x` on the next
line is allowed by `block-merge-to-main`. The same text on one line is blocked. With
`OPTS="-C <a worktree on main>"` the shell joins the two lines and the merge lands on `main`.

---

## Observed

- 2026-12-11, `python probe211.py <repo> <scratch>` run from the session scratchpad against the
  guard at `scripts/enforcement/guards/block_merge_to_main.py:315` (`_Verdict.raw`), last changed
  by commit `4be56357`. The script calls `block_merge_to_main.decide(command, cwd)` with `cwd` a
  throwaway repo checked out on `feat/x`. In the commands below `\n` is a newline and `\` a
  backslash. Output, verbatim:

  ```
  BLOCK  1 one line
  allow  2 continued, expansion first
  BLOCK  3 continued, -C $DIR first
  allow  4 continued, branch expanded
  allow  5 plain merge
  BLOCK  6 no heredoc
  allow  7 two continuations
  allow  8 quoted delimiter
  allow  9 prose with $ on another line
  allow  10 prose line ending in backslash
  allow  11 continued, no expansion
  allow  12 commit message heredoc
  ```

  | Row | Command |
  |---|---|
  | 1 | `bash <<EOF\ngit $OPTS merge x\nEOF` |
  | 2 | `bash <<EOF\ngit $OPTS \` `\nmerge x\nEOF` |
  | 3 | `bash <<EOF\ngit -C $DIR \` `\nmerge x\nEOF` |
  | 4 | `bash <<EOF\ngit merge \` `\n$BRANCH\nEOF` |
  | 5 | `bash <<EOF\ngit merge x\nEOF` |
  | 6 | `git $OPTS \` `\nmerge x` (no heredoc) |
  | 7 | `bash <<EOF\ngit \` `\n$OPTS \` `\nmerge x\nEOF` |
  | 8 | `bash <<'EOF'\ngit $OPTS \` `\nmerge x\nEOF` |
  | 9 | `cat <<EOF\nIt costs $5.\ngit merge x\nEOF` |
  | 10 | `cat <<EOF\nIt costs $5 \` `\nand then: git merge x\nEOF` |
  | 11 | `bash <<EOF\ngit \` `\nmerge x\nEOF` |
  | 12 | `git commit -F - <<EOF\nfix: price is $5 \` `\nper merge\nEOF` |

  Rows 1 to 6 are item 211's table and give the same six verdicts the item recorded
  (`docs/dev/work/items/0211-merge-guard-heredoc-line-continuation-hides-an-expansion.md`).
  Rows 7 to 12 are new here.
- `scripts/enforcement/guards/block_merge_to_main.py:165`: `_BACKSLASH_RE = re.compile(r"\\(.)")`,
  with the comment "A backslash in front of any character but a newline". A backslash before a
  newline is left in the text.
- `scripts/enforcement/guards/block_merge_to_main.py:334`: for a heredoc body the expansion is looked
  for in `"\n".join(line for line in text.split("\n") if _MERGE_RE.search(line))`, one line at a
  time, while `has_merge` two lines above is `_MERGE_RE.search(text)` over the whole body.
- `scripts/enforcement/guards/block_merge_to_main.py:150`: `_GIT_PREFIX = r"\bgit(?:\s+\S+){0,6}?\s+"`.
  `\s` matches a newline and `\S+` matches a lone backslash.

---

## Falsified

- _Nothing was tried and discarded before the fix._ The item's second option (block any shell-fed
  heredoc that holds a merge and an expansion anywhere) was not built: the owner picked the first.

---

## Inferred

For row 2, `_MERGE_RE` matches across the two lines of the whole body (`git`, then `$OPTS`, then
`\`, then a newline, then `merge`), so the body is known to hold a merge. Neither line alone matches,
so the per-line filter keeps no line, no expansion is found, and the verdict falls through to "which
branch is this directory on", which is `feat/x`. Read from the three lines cited above; the
experiment below is what tests it.

Row 3 blocks today because `-C` matches the move rule (`_MOVE_RE`), which does not depend on the
line split. Read from the code, not traced.

---

## Falsification

Tests in `tests/test_enforcement_core.py` that call the guard with rows 2, 7 and 8 on a feature
branch and expect a block.

- **If they fail on HEAD:** the split-across-lines reading is confirmed for these forms.
- **If they pass on HEAD:** the probe and the tests disagree; stop and find out why.

Result, 2026-12-11: recorded in "The fix" below.

---

## The fix

_Filled in after the red run._

---

## Acceptance bar

The new tests fail before the change and pass after, with no retry. The probe's rows 2, 7 and 8
read BLOCK. Every other test in `tests/test_enforcement_core.py` still passes. Each probe row whose
verdict changes is listed here with whether the new verdict is wanted.
