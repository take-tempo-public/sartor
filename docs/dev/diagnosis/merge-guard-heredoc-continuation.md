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

Result, 2026-12-11, on commit `1507b7dc` (tests and dossier, guard unchanged):
`python -m pytest tests/test_enforcement_core.py -n 0 -k heredoc_continuation` gave
`4 failed, 3 passed`. The four failures are the four "must block" cases (rows 2, 7, 8 and row 2
with a CRLF line end). The hypothesis is confirmed for these forms.

---

## The fix

`_Verdict.raw` joins continued lines in a heredoc body before anything else reads it:
`_CONTINUATION_RE` removes an unescaped backslash at the end of a line together with the line end
(`\n` or `\r\n`); an even run of backslashes before it is literal and is kept. Only heredoc bodies
are joined. Text outside a heredoc is judged as one piece already, which is why row 6 blocked
before.

After the change, same probe, verbatim:

```
BLOCK  1 one line
BLOCK  2 continued, expansion first
BLOCK  3 continued, -C $DIR first
BLOCK  4 continued, branch expanded
allow  5 plain merge
BLOCK  6 no heredoc
BLOCK  7 two continuations
BLOCK  8 quoted delimiter
allow  9 prose with $ on another line
BLOCK  10 prose line ending in backslash
allow  11 continued, no expansion
allow  12 commit message heredoc
```

`python -m pytest tests/test_enforcement_core.py -n 0`: `269 passed, 2 skipped`, no rerun line.

**Verdicts that changed, and whether each is wanted**

| Row | Before | After | Wanted? |
|---|---|---|---|
| 2, 7, 8 | allow | BLOCK | Yes. This is the defect. |
| 4 (`git merge \` then `$BRANCH`) | allow | BLOCK | A new block of a merge that lands on the feature branch. Its one-line form, `git merge $BRANCH` in the same heredoc, was already blocked before this change (second probe, `probe211b.py`: `before BLOCK  after BLOCK  4 one line`), so the two spellings now agree. Item 211 called the old allow correct; that reading is no longer what the guard does. |
| 10 (prose `It costs $5 \` then `and then: git merge x`) | allow | BLOCK | A new block of prose. Its one-line form was already blocked (`before BLOCK  after BLOCK  10 one line`). |

Rows 4 and 10 are over-blocks of the same kind the guard already had for the one-line spelling
(a merge beside any expansion in unparsed text). They were not narrowed here: the owner's standing
answer on the older over-blocks is "Discuss when back".

**Not probed:** a `$(` opened on one line and closed on another, a newline inside quotes, a
continuation inside a `<<-` body with leading tabs on the next line, and a heredoc the guard does
not recognise as one.

---

## Acceptance bar

The new tests fail before the change and pass after, with no retry. The probe's rows 2, 7 and 8
read BLOCK. Every other test in `tests/test_enforcement_core.py` still passes. Each probe row whose
verdict changes is listed here with whether the new verdict is wanted.
