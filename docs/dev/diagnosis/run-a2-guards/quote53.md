# Run a2-guards, unit quote53

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md` (unit 3); its approved plan
(session `8ac950d2`) governs: reproduce first at the branch head; close only with the passing probe and the stopping
commit, or fix red-first. Item 53: `verify-binary-on-path` false-blocks a `git commit -m "$(cat <<'EOF' ... EOF)"`
whose body holds prose quotes.

## Facts observed (written as found, at `c042136a`)

### The guard and its splitter have not changed since `541e06b1`

`git log` on `scripts/enforcement/guards/verify_binary_on_path.py` and `scripts/enforcement/shell_split.py`: only
`ee2ee0f5` (2026-08-05, the guard's creation) and `541e06b1` (2026-10-05). Nothing between the brief's `5a94ce36` and
the branch head, so one probe answers both.

### A first probe, built from the item's fragments, did not reproduce

Scratch `probe53.py`, `decide(command)` on five commit-heredoc shapes (the item's `holds "HEAD is a genuine` and
`persona's`, mid-line, and variants) and a missing-binary control: at HEAD, at `541e06b1^`, at `541e06b1` and at
`ee2ee0f5`, every shape `allow`, the control `BLOCK`. Through the live hook path (scratch `e2e53.py`: the payload into
`hook.py bash-dispatcher`, a throwaway repository as cwd) at HEAD: the three shapes `exit=0`, the control `exit=2`,
the throwaway's `git status --porcelain` clean. `ee2ee0f5`'s `hooks/bash-dispatcher.sh` only `exec`s the Python
dispatcher with stdin, so the path then was the same.

### The original commands are gone; the messages are not

The item's two observations are 2026-08-06 and 2026-10-22. The oldest transcript on this machine
(`~/.claude/projects/*/*.jsonl`, 76 files) is from 2026-12-09, so neither blocked command survives. A scan of every
transcript for a real block (`BLOCKED (verify-binary-on-path):` in a hook-error result, scratch `find53.py`) found
blocks on `ruff`, `wmic` and `free`, and two false blocks of another shape (below), but **no commit heredoc since
2026-12-09.**

Both commits were later made with `git commit -F`, so their messages are in history:
`git log --all -S'HEAD is a genuine'` names `b8ab857a` (2026-08-06), whose message reads `holds HEAD is a` /
`genuine 2+-parent merge commit`, quotes removed, **`genuine` at the start of a line**; `git log --grep="persona's
own"` names `6e177c5b` (2026-10-22, item 183), whose message holds `"senior data` / `scientist"`.

### Reproduced at HEAD and at `ee2ee0f5`, from those messages (scratch `probe53b.py`)

```
== HEAD
allow b8ab857a message as published [-m $(cat <<'EOF')]
BLOCK with the quotes put back [-m $(cat <<'EOF')]  BLOCKED (verify-binary-on-path): 'genuine' not found on PATH.
allow with the quotes put back [-F file (control)]
BLOCK only the quoted lines [-m $(cat <<'EOF')]  BLOCKED (verify-binary-on-path): 'genuine' not found on PATH.
allow one unbalanced quote, next line starts genuine [-m $(cat <<'EOF')]
BLOCK 6e177c5b message as committed (-F) [-m $(cat <<'EOF')]  BLOCKED (verify-binary-on-path): 'scientist colleague while its forbidden_inventions trap
allow 6e177c5b, apostrophe line only [-m $(cat <<'EOF')]
== ee2ee0f5
(the same verdicts)
```

The first block is the item's message word for word. "With the quotes put back" is a reconstruction of the
2026-08-06 command (the published text with `"` around `HEAD is a` / `genuine ... commit`), not the recorded command.
The second (`6e177c5b`) is the message exactly as committed.

**The shape:** a balanced pair of `"` in the heredoc body that spans a line break, inside `-m "$(...)"`. **The item's
2026-10-22 entry blames the apostrophe; this observation contradicts it:** the apostrophe line alone is allowed, and
the `"senior data` / `scientist"` pair is what blocks.

**Mechanism, inferred and not traced:** the body's first `"` closes the outer `-m "`, so the `$(` and `<<` before it
read as quoted text and the "fail open on `<<` or `$(`" rule never fires; the line break after it is then unquoted,
splits a segment, and the next line's first word is checked as a binary.

## Red first

`tests/test_verify_binary_quote53.py`, on the exact observed body lines (`b8ab857a`'s with its quotes put back,
`6e177c5b`'s as committed) and the class (any `"` pair across a line inside a `"$(...)"` or backtick substitution),
plus four controls that must still block. Against `c042136a`: `5 failed, 5 passed`, for example
`FAILED ...test_quotes_inside_a_substitution_do_not_block[observed 2026-08-06, heredoc-...]`. The four controls passed.

## The fix: guard-local, the shared splitter untouched

`decide` allows the whole command when `$(` or a backtick appears anywhere in its text
(`_UNMODELED_ANYWHERE_RE`), before splitting. The splitter (`scripts/enforcement/shell_split.py`) is shared with
`block-merge-to-main` (`grep -rn "from scripts.enforcement.shell_split"`: `block_merge_to_main.py:144`,
`verify_binary_on_path.py:74,75`; neither is in `scripts/enforcement/blast_radius.py`), so it is not changed; the
merge guard's handling of these commands is unchanged. This guard's contract already says "when parsing is uncertain,
ALLOW", and it is fail-open by design.

- **Why not `<<` too** (the item's own candidate): scratch `probe53c.py` before the fix: `<<` in quotes with no
  substitution `allow` (both shapes); the backtick shapes `BLOCK` (`backtick, cat heredoc`, `backtick, echo with
  dquotes`). So the backtick is needed and `<<` is not: a heredoc outside quotes already stops the splitter.
- **Cost, stated:** a missing binary in a command that holds `$(` or a backtick anywhere, even quoted, is no longer
  caught (before, a quoted one was).

## Results

- The test file: `12 passed` (two backtick cases added after `probe53c.py`).
- `probe53b.py` at the fix: no `BLOCK` (both messages allowed in the `-m "$(cat <<'EOF' ...)"` form).
- End to end (`e2e53.py`, `hook.py bash-dispatcher`, throwaway repository): the item's shapes `exit=0`; the control
  `exit=2` `BLOCKED (verify-binary-on-path): 'definitely-not-a-binary-xyz' not found on PATH.`; throwaway clean.
- Mutation (scratch `mutate53.py`, a detached worktree): `no-check` KILLED (7 failed), `no-backtick` KILLED
  (2 failed), `no-dollar-paren` KILLED (5 failed), `allow-everything` KILLED (4 failed): four of four.
- Enforcement suites (`test_enforcement_core`, `test_enforcement_coverage`, the two new files, the dispatcher and
  hooks-gate tests): `403 passed, 2 skipped`. `ruff` and `mypy` clean.

**No fast gate:** free memory was `1.99` GB after the commit (`c729ad86`), below the two stops in unit 2. Asked, the
owner answered "1": **every unit's gate is the close-out's full gate**; until it passes, this unit is committed, not
`done`.

Item 53's Updates entry is written in this unit; its status call (close, with this test as `verified_by`) is the
close-out's, with the owner, as for items 227 and 229.

## Other false blocks seen in the scan (not this item's shape; for the close-out to file)

- `'^from' not found on PATH` on a `for ...; do grep -nE "argparse|sys.argv|de...` command (`c--Dev-sartor/1d903e43`).
- Two "binaries" taken from inside a quoted grep pattern for a local path, on a command ending
  `$S/red-one.log)` (`c--Dev-sartor/105db186`; the pattern names the local account, so it is not quoted here).
