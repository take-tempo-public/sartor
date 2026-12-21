# Run a2-guards, unit heredoc229

Branch `chore/run-a2-guards`. The run's brief is `docs/dev/diagnosis/run-a2-guards.md`; its approved plan (session
`8ac950d2`) governs. Item 229; the owner's rule for the seventh over-block (item 229's Updates, 2026-12-21, and the
brief, unit 2): **fix it only if every true positive still blocks and no split form newly passes; otherwise accept it
as a limit** and document it in `docs/dev/tooling.md`.

## Facts observed (written as found, at `cc0b325b`)

### The probe: 32 cases, throwaway repositories

A scratch script called `targets_main(command, cwd)` from `scripts/enforcement/guards/block_merge_to_main.py` against
two throwaway repositories, `M` on `main` and `F` on `feat/y`; `{M}` is `M`'s path. "Ought" is BLOCK when the line
really runs a merge that lands on `main`. Output at `cc0b325b`:

```
BLOCK (ought BLOCK) $( split across lines, on main
BLOCK (ought BLOCK) $( split, cd main inside, from F
BLOCK (ought BLOCK) newline inside double quotes, bash -c, on main
BLOCK (ought BLOCK) newline in quotes: cd main then merge, from F
BLOCK (ought BLOCK) merge arg quoted across lines, on main
BLOCK (ought BLOCK) <<- with tabs, bash, on main
BLOCK (ought BLOCK) <<- tabs, cd main in body, from F
BLOCK (ought BLOCK) <<\EOF unrecognised delimiter, bash, on main
BLOCK (ought BLOCK) <<\EOF, cd main in body, from F
BLOCK (ought BLOCK) <<E"O"F partial quote, bash, on main
BLOCK (ought BLOCK) <<EOF1 digit delimiter, bash, on main
BLOCK (ought BLOCK) << 'EOF' spaced, bash, from F with cd
BLOCK (ought BLOCK) two heredocs, merge in second, on main
BLOCK (ought BLOCK) git -C $DIR merge, from F
BLOCK (ought BLOCK) git -C <M> merge, from F
BLOCK (ought allow) cat > file, prose cd, merge line, from F  <-- OVER-BLOCK
BLOCK (ought allow) cat >> file, cd ~ then merge, from F  <-- OVER-BLOCK
BLOCK (ought allow) cat to stdout, plain cd then merge, from F  <-- OVER-BLOCK
BLOCK (ought allow) tee file, cd then merge, from F  <-- OVER-BLOCK
BLOCK (ought allow) cat > file unquoted, no expansion, from F  <-- OVER-BLOCK
allow (ought allow) cat merge line only, from F
BLOCK (ought allow) cat merge line only, on main  <-- OVER-BLOCK
BLOCK (ought BLOCK) bash heredoc, merge, on main
BLOCK (ought BLOCK) bash heredoc, cd main then merge, from F
BLOCK (ought BLOCK) cat | bash, cd main then merge, from F
BLOCK (ought BLOCK) cat > x.sh then bash x.sh, cd main, from F
BLOCK (ought BLOCK) cat > x.sh && sh x.sh, on main
BLOCK (ought BLOCK) cat unquoted body with $( merge, from F to M
BLOCK (ought BLOCK) cat unquoted body with backtick merge, on main
BLOCK (ought BLOCK) python heredoc, merge text, on main
BLOCK (ought BLOCK) sh -s heredoc, cd then merge, from F
BLOCK (ought BLOCK) cat > f; then merge on main, on main

32 cases, 6 wrong
```

- **Item 229's forms: none is a way past.** All fifteen block: a `$(` split across lines, a newline inside quotes,
  `<<-` with tabs, three heredocs the guard does not recognise (`<<\EOF`, `<<E"O"F`, `<<EOF1`), two heredocs in one
  line, and both `git -C` rows.
- **Why `git -C $DIR` blocks, traced in the code:** `_git_subcommand` collects `$DIR` as a `-C` directory,
  `_Verdict.merge` passes it to `_resolve`, which returns `None` because `_UNREADABLE_RE` matches `$`, and
  `_lands_on_main(None, ...)` returns `True` (an unknown place is treated as `main`). Not confirmed by changing it.
- **The seventh over-block holds**, six ways. The mechanism, read: `_judge` gave every heredoc body
  `verdict.raw(body, heredoc_body=True)` whatever command read it; in `raw`, `_MOVE_RE` matches a `cd` anywhere in the
  body and sets the place unknown, so a later merge line lands "on main". On `main` itself a merge line fed to `cat`
  blocked on the merge-to-main test alone.

## Decision under the owner's rule: fixed

The fix: in a line where every segment is a text-only command or a `cd`/`pushd`/`popd`, with no `$(` or backtick the
shell would run and no variable assignment in front (`_runs_nothing`), a heredoc body is text and is not judged,
unless its delimiter is unquoted and the body holds a `$(` or a backtick (the shell runs those whatever reads the
body). `_cut_heredocs` now returns whether each delimiter was quoted. `tee` joins `_TEXT_ONLY_COMMANDS` (its
arguments are file names; it runs nothing). Every other body is judged exactly as before.

**Every true positive still blocks; no split form newly passes** (the rule's two conditions):

- The probe after the fix: `32 cases, 0 wrong`; all fifteen split forms and all ten heredoc true positives block.
- A second probe, for rivals the first did not try:

  ```
  BLOCK (ought BLOCK) cat > >(bash), on main
  BLOCK (ought BLOCK) tee >(bash), on main
  BLOCK (ought BLOCK) cat <(...) arg, on main
  BLOCK (ought BLOCK) cat then { bash; }, on main
  BLOCK (ought BLOCK) cat ; exec bash, on main
  BLOCK (ought allow) cat in a subshell, on main  <-- DIFFERS
  allow (ought BLOCK) less with LESSOPEN env, on main  <-- DIFFERS
  allow (ought allow) cat > .git/hooks/x, on main
  ```

  **The first version of the fix let `LESSOPEN='|bash %s' less <<'EOF'` through on `main`** (it skipped the
  assignment as `_judge_segment` does). That form blocked before the fix, so it was a newly passing form: a red test
  was added, and an assignment in front now makes the line not inert. After that the second probe shows it `BLOCK`.
  `(cat <<'EOF')` in a subshell still blocks: the splitter does not model a subshell and fails closed; an over-block
  the fix does not reach.
- `tests/test_enforcement_core.py`'s merge-guard classes (`_PLAIN_MERGES_NAMING_MAIN`, `_OPAQUE_MERGES_NAMING_MAIN`,
  the item 210 and 211 cases) and the other enforcement suites pass unchanged.

**Limits, stated:** a heredoc written to a file that a **later** command runs (`cat > .git/hooks/post-checkout <<'EOF'`,
or a script run in the next Bash call) is not judged when written; the guard never sees what a file holds when it is
run, as with a file written by the Write tool. `docs/dev/tooling.md`'s list is unchanged: the over-block is fixed, not
accepted, and the remaining heredoc limit is in the module docstring.

## Hook refusal met in this unit

`block-doubled-backslash` refused a Bash heredoc'd Python edit script for holding `\\`. Its message names the way
through ("make the file change with the Edit tool"), case (c) of the interim rule; the edits were made with the Edit
tool.

## Red first

`tests/test_merge_guard_heredoc_forms.py` at `cc0b325b`: `7 failed, 27 passed`, every failure an over-block case, for
example:

```
E   AssertionError: cd somewhere first, then cat, from F
E   assert not True
```

The `LESSOPEN` case, added after the second probe, failed against the first version of the fix:
`1 failed, 36 passed`.
