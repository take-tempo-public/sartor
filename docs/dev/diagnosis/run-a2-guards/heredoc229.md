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

### The committed fix `aa6c6a2f` opened seven ways past; found by the automated review, not by my probes

After `aa6c6a2f` was committed, the harness's automated security review flagged `_cut_heredocs` as quote-unaware
now that a body can be skipped. A third probe (scratch, same method) confirmed it against `aa6c6a2f` and against
`cc0b325b`:

```
== at HEAD aa6c6a2f (the fix) + the dead-check removal
allow (ought BLOCK) <<EOF inside double quotes, on main  <-- WAY PAST
allow (ought BLOCK) <<EOF inside single quotes, on main  <-- WAY PAST
allow (ought BLOCK) <<EOF in a comment, on main  <-- WAY PAST
allow (ought BLOCK) escaped <<EOF, on main  <-- WAY PAST
allow (ought BLOCK) $'<<EOF', on main  <-- WAY PAST
allow (ought BLOCK) quote opened on an earlier line, on main  <-- WAY PAST
allow (ought BLOCK) quoted <<EOF, cd main then merge, from F  <-- WAY PAST
== before the fix, cc0b325b
BLOCK (ought BLOCK) <<EOF inside double quotes, on main
(... all seven BLOCK)
```

A `<<WORD` the shell does not read as a heredoc made the guard cut the real merge line as a "body" and then skip it.
**The live merge guard in this tree had these seven ways past** from the fix's first edit (before `aa6c6a2f` was
committed at 15:33:19 -0800) until the `_NOT_PLAIN_RE` edit (in the tree before 15:57 -0800; the exact time was not
recorded). Nothing used them: this session ran no merge. Fixed red-first: `_cut_heredocs` returns `operators_plain`, true only when no text before any
`<<` (its line, or an earlier kept line) holds `'`, `"`, a backtick, `#` or a backslash (`_NOT_PLAIN_RE`); otherwise
no body is skipped. A quoted file name before the `<<` costs the skip, not the block. Red: `7 failed, 37 passed`.

### A recurrence, and the mechanism authored for it (charter C-11)

`docs/dev/tooling.md` already says "narrowing the guard is how items 210 and 211 opened". This is the third time a
narrowing of this guard opened a way past, so it is a recurrence of a known class: **the guard's reading of a line
differs from the shell's.** The mechanism, in `tests/test_merge_guard_heredoc_forms.py`:
`test_the_shell_runs_no_merge_the_guard_allows`. Every corpus case the guard **allows**, plus six variants of each
that wrap its `<<` in a quote, a comment, an escape, `$'` or an earlier open quote, is run under real bash (Git Bash on
Windows, never WSL's `System32\bash.exe`) in a throwaway directory with a fake `git` first on `PATH` that only logs. A
logged `merge` fails the test. It fails closed in CI (Linux runners have bash); it skips only where no bash exists.

- **Its first version passed blind** against `aa6c6a2f`. The cause is inferred, not checked: a `C:/...` `PATH`
  entry splits at its colon in bash, so the fake `git` was likely never found. Fixed with an MSYS-form entry
  (`/c/...`) and a **canary**: the test first runs `git canary` and asserts the fake logged it; with both, it fails
  against `aa6c6a2f` as it should.
- With the canary, against `aa6c6a2f` it fails, listing the review's forms and their wrapped variants (the output
  read was cut at its first 16 lines, so the full count was not read).
- **On the current tree it found one more way past, older than this unit** (`cc0b325b` allows it too):
  `cat > n.md \<<'EOF'`, body `hi`, `EOF`, then a merge line, on `main`. Bash reads `\<<'EOF'` as an escaped `<` and a
  `<'EOF'` redirect, so the "body" lines run, and so does the merge; the fake `git` logged `merge feat/x`. The guard
  cut `<<'EOF'` as a heredoc, and the kept line's trailing backslash joined the merge line onto `cat` as an argument.
  Fixed red-first (`2 failed, 44 passed`): `_HEREDOC_RE` no longer takes a `<<` after a backslash, so those lines are
  judged as commands. Two of that probe's rows were labelled wrongly by me (`echo hi \` then a merge line: bash joins
  them into one `echo`, so the guard's allow is right).
- After both fixes: `46 passed`; the first probe `32 cases, 0 wrong`; the review's seven all `BLOCK`.

### A second automated review: a delimiter the regex reads short

The harness's security review ran again on the uncommitted fix and flagged `<<E"O"F`: bash's delimiter is `EOF`
(quote removal), so the body ends at the `EOF` line and the merge after it runs, while `_HEREDOC_RE` takes `<<E`
with delimiter `E` and reads the merge as body, skipped in an inert line. Red with `cat <<E"O"F`, `cat <<E'O'F` and
`cat <<E\OF` (body `hi`, `EOF`, then a merge line, then `E`), on `main`: `4 failed, 45 passed`, **the shell
differential among the four** (bash ran the merge). Fixed: a delimiter not followed by the line's end, a blank or a
shell metacharacter (`_DELIMITER_END_RE`) makes the line not plain, so every body is judged. After: `49 passed`; the
first probe `32 cases, 0 wrong`.

### A defect in the differential itself, found by the mutation run

The first mutation run over these tests left two `bash.exe` processes alive after its task was stopped (found with
`Get-CimInstance Win32_Process`, both running `.../work/case.sh`; stopped by id). The likely cause, inferred and not
reproduced: a mutant that lets a non-heredoc `cat` through makes bash wait on stdin, and the test passed its own
stdin to bash, so such a case would hang to the 30 s timeout. Fixed either way: `stdin=subprocess.DEVNULL`. The run's results were for an older version and were not
read; the mutation check was re-run on the final code.

### Mutation check on the final code

Eleven mutants, one at a time, in a detached worktree of the final files (scratch, removed after):

```
skip-unquoted-substitution   KILLED  3 failed, 46 passed
inert-always                 TIMEOUT (600 s)
inert-never                  KILLED  8 failed, 41 passed
ignore-plain-flag            KILLED 10 failed, 39 passed
plain-ignores-comment        KILLED  2 failed, 47 passed
skip-assignments             SURVIVED 49 passed
no-substitution-check        SURVIVED 49 passed
no-cd-allowed                KILLED  2 failed, 47 passed
tee-not-text                 KILLED  2 failed, 47 passed
escaped-operator-recognised  KILLED  2 failed, 47 passed
no-delimiter-end-check       KILLED  4 failed, 45 passed
```

The two survivors were cases nothing reached, not dead code: each test case for them had a quote before the `<<`,
so the plain check fired first. Two cases were added: `cat <<'EOF' | echo "$(bash)"` (the substitution's `bash` reads
the pipe, so it runs the body) and `LESSOPEN=x.sh less <<'EOF'` (an assignment with no quote). The timeout is
`inert-always` letting nearly the whole corpus reach the shell differential. Re-run with `-x`: `inert-always`
`1 failed, 5 passed`, `skip-assignments` `1 failed, 41 passed`, `no-substitution-check` `1 failed, 40 passed`, all
**KILLED**. The test file: `51 passed`.

**Limits, stated:** a heredoc written to a file that a **later** command runs (`cat > .git/hooks/post-checkout <<'EOF'`,
or a script run in the next Bash call) is not judged when written; the guard never sees what a file holds when it is
run, as with a file written by the Write tool. `docs/dev/tooling.md`'s list is unchanged: the over-block is fixed, not
accepted, and the remaining heredoc limit is in the module docstring.

## Hook refusals met in this unit

`block-doubled-backslash` refused three Bash commands for holding `\\`: a heredoc'd Python edit script, a heredoc'd
edit to the scratch mutation script, and a `grep` pattern. Its message names the ways through ("make the file change
with the Edit tool", "write the script with the Write tool"), case (c) of the interim rule; the edits were made with
the Edit and Write tools and the search with the Grep tool.

## Red first

`tests/test_merge_guard_heredoc_forms.py` at `cc0b325b`: `7 failed, 27 passed`, every failure an over-block case, for
example:

```
E   AssertionError: cd somewhere first, then cat, from F
E   assert not True
```

The `LESSOPEN` case, added after the second probe, failed against the first version of the fix:
`1 failed, 36 passed`.
