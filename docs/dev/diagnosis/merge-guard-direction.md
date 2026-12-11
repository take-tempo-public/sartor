# Diagnosis — `block-merge-to-main` blocks merging `main` into a feature branch, and allows switching to `main` and merging

> **Status:** both behaviours OBSERVED on demand, by calling the guard's own `decide()`. The cause is read
> from the code that produced them and is deterministic.
> **Branch:** `fix/merge-guard-direction` (work item 210)

---

## Symptom

Two complaints about one guard, in opposite directions.

1. **It blocks a harmless merge.** On a feature branch, `git merge origin/main` (bringing the branch up
   to date) is refused with "git merge/push targeting main or master". Three earlier sessions met it and
   used `gh pr update-branch` instead; the first written sighting is
   `docs/dev/diagnosis/unattended-run-2026-12-09.md:353-357`.
2. **It allows the merge it exists to stop.** Not reported by anyone before this branch. Found by the
   probe below: a command that gets onto `main` and merges in the same line is allowed when the session
   starts on a feature branch.

---

## Observed

A scratch probe built two throwaway repos (one on `feat/x`, one on `main`), then called
`scripts.enforcement.guards.block_merge_to_main.decide(command, cwd)` once per command and repo. Run on
2026-12-11 at `733471f9`; the guard file is unchanged between that commit and this branch's first commit.
The probe is `tests/test_enforcement_core.py`'s `_make_repo` pattern in a loop; it is not in the repo.
`<main repo>` stands for the absolute path of the throwaway repo that is on `main`.

```text
shape                                  | on feat/x | on main
--------------------------------------------------------------
merge main                             | BLOCK     | BLOCK
merge origin/main                      | BLOCK     | BLOCK
merge --ff-only origin/main            | BLOCK     | BLOCK
-C . merge main                        | BLOCK     | BLOCK
env-prefixed merge main                | BLOCK     | BLOCK
bash -c merge main                     | BLOCK     | BLOCK
heredoc merge main                     | BLOCK     | BLOCK
fetch && merge origin/main             | BLOCK     | BLOCK
merge feature (no main word)           | allow     | BLOCK
checkout main && merge                 | allow     | BLOCK
switch main ; merge                    | allow     | BLOCK
checkout main (newline) merge          | allow     | BLOCK
checkout - && merge                    | allow     | BLOCK
-C <main repo> merge                   | allow     | BLOCK
cd <main repo> && merge                | allow     | BLOCK
cd <main repo, /c/ form> && merge      | allow     | BLOCK
bash -c checkout main && merge         | allow     | BLOCK
checkout -b new main && merge          | allow     | BLOCK
merge-base main HEAD                   | allow     | allow
grep merge text                        | allow     | allow
pull --ff-only                         | allow     | allow
push origin main                       | BLOCK     | BLOCK
push origin feat/x                     | allow     | allow
hatch + merge main                     | allow     | allow
```

The commands behind the labels, where the label is not the command:

- "checkout main && merge" is `git checkout main && git merge feat/y`; "switch main ; merge" is
  `git switch main; git merge feat/y`; "checkout - && merge" is `git checkout - && git merge feat/y`.
- "-C <main repo> merge" is `git -C <main repo> merge feat/y`; "cd <main repo> && merge" is
  `cd <main repo> && git merge feat/y`, once with a `C:/...` path and once with the Git Bash `/c/...` form.
- "bash -c checkout main && merge" is `bash -c 'git checkout main && git merge feat/y'`;
  "checkout -b new main && merge" is `git checkout -b new main && git merge feat/y`.
- "heredoc merge main" is `bash <<EOF`, a line `git merge main`, then `EOF`.

What the table shows:

- **O-1. On `feat/x`, all eight commands that merge `main` into the current branch are blocked.** That is
  the false positive (rows 1 to 8).
- **O-2. On `feat/x`, the eight commands that end with a merge landing on `main` are allowed** (rows 10 to
  17). So are a plain merge of another branch (row 9) and row 18, both correctly: `git checkout -b new main`
  lands on `new`, not on `main`.
- **O-3. On `main`, every merge is blocked,** whatever it names.
- **O-4. A push to `main` is blocked from either repo; the hatch allows; `merge-base`, a `grep` and
  `pull --ff-only` are allowed.** None of this is in question.

The code that decides, read at `scripts/enforcement/guards/block_merge_to_main.py:190-201`:

- **O-5.** `_Verdict.merge()` blocks when any argument contains the word `main` or `master`, or when the
  branch at the payload's `cwd` is `main`. `_Verdict.raw()` blocks on `merge` followed anywhere by `main`
  (`_MERGE_MAIN_RE`), or on any `merge` when that same branch is `main`.
- **O-6.** `_judge_segment` (`:252-275`) calls both for a `git merge` segment. Nothing in the file reads a
  `checkout`, a `switch`, a `cd` or the value of `-C`: the only directory ever asked for its branch is the
  payload's `cwd` (`_on_main`, `:185-188`).

**A third behaviour, found while writing the tests.** A new test case failed in a way the design did not
predict, so the guard as it was at `4f3ea6a1` (before any change) was loaded from git and called in the
same two repos:

```text
echo "$(git merge feat/y)"                 | feat/x allow | main allow
echo "$(git merge main)"                   | feat/x allow | main allow
echo `git merge feat/y`                    | feat/x allow | main BLOCK
printf "%s" "$(git merge feat/y)"          | feat/x allow | main allow
git merge feat/y                           | feat/x allow | main BLOCK
```

- **O-7. A merge inside a `$(...)` in the arguments of `echo` or `printf` is allowed on `main`.** The
  backtick form is blocked. `_judge_segment` returns at once for a text-only command
  (`block_merge_to_main.py:262-263` at that commit), and the splitter does not refuse a `$(` inside double
  quotes: for `git commit -m "$(cat <<'EOF' ... EOF)" && git merge main` it returned two segments.
- **O-8. The first fix for O-7 over-blocked.** Sending every segment that contains `$(` or a backtick to
  the raw regexes blocked a `printf` on this branch whose text held an escaped `\$(`, the word `merge` and
  the word `main`. Seen as a live hook block in this session, on the edited guard.

---

## Falsified

- **"The guard does not know the current branch."** It does (`_on_main`), and uses it to add a block, never
  to remove one. The false positive comes from the word test, not from missing branch knowledge.
- **"Fixing `merge()` is enough."** `raw()` runs on the same segment and blocks on its own regex, so the
  plain shapes would stay blocked.
- **"Row 18 (`git checkout -b new main && git merge feat/y`) is part of the hole."** My first reading of
  the table counted nine hole shapes. That merge lands on `new`. The count is eight, and the pushed
  `docs/dev/handoffs/board-picks-2026-12.md` says nine.
- **"A commit message built by `$(cat <<'EOF' ...)` makes the whole command unparseable."** The splitter
  returned the merge as its own segment, so on a feature branch it is a plain merge and is allowed.
- **"Any `$(` or backtick in a segment means a substitution."** Dead by O-8: a single-quoted or escaped
  one is text.

---

## Inferred

- The word test was the original shell hook's whole rule, kept through two rewrites because every change
  was allowed to add a block and never to lose one. That history is read from the module docstring, not
  from the old hook's authors.
- How often the hole (O-2) has been used by an agent is unknown. No record of one was looked for.

---

## Falsification

Both directions are already reproduced by the table. The tests that pin them, written before the fix:

- **Must fail on this branch before the fix:** on a `feat/x` repo, each plain "merge `main` into the
  current branch" command is allowed; each "get onto `main`, then merge" command is blocked.
- **Must pass before and after:** on a `main` repo every merge is blocked; a push to `main` is blocked;
  the hatch allows; the item 136 text cases stay allowed.

If the first group passes before the fix, the table above is wrong and the branch stops.

---

## The fix

In `scripts/enforcement/guards/block_merge_to_main.py` only. `scripts/enforcement/gitutil.py` is a gated
surface and is called as it is.

A merge is judged by **where it lands**, followed through the one command line:

- The guard starts at the payload's `cwd` and follows `cd`/`pushd` to a literal path, and `git -C <path>`.
  A Git Bash `/c/...` path is read as `c:/...` on Windows.
- A `git checkout` or `git switch` earlier in the line sets where a later merge lands: `main`, another
  named branch, or unknown (`checkout -`, a variable).
- **Lands on `main`:** block. **Lands on a known other branch:** allow, whatever the merge names.
  **Unknown** (a directory or target the guard cannot read): block. It fails closed.
- A cleanly parsed `git merge` is no longer also run through the raw regexes.
- A switch to another named branch never removes a block: a switch can fail (and `;` runs on regardless),
  so on `main` every merge still blocks, as O-3 has it.
- **For O-7:** a segment holding a `$(` or a backtick that the shell would run (outside single quotes, not
  backslash-escaped; one pass over the segment) also gets the raw regexes, whatever its command word.

Left as it was, on purpose:

- **Text the guard cannot parse into commands** (`bash -c '...'`, a heredoc body, `$(...)`) keeps the old
  rule, so `bash -c 'git merge main'` on a feature branch is still blocked. That text now also blocks when
  it holds a merge together with a `checkout`, `switch`, `cd`, `pushd`, `-C`, `--git-dir` or `--work-tree`.
- When the payload's own `cwd` is not a repository, the old word test still applies.
- Pushes, the hatch, the wiki-freshness arm and the native git hooks.

**Not modelled (declared):** `git symbolic-ref HEAD refs/heads/main`, an `eval` that changes directory, and
a branch switch made by a script the command runs. A second process that switches the branch between the
hook and the merge is outside any PreToolUse check.

**Cost:** one `git rev-parse` per distinct directory a merge runs in, cached for the command, and only for
commands that contain a merge. Before, the word test sometimes skipped that call.

---

## Acceptance bar

- The new tests fail before the fix and pass after, with no rerun.
- Re-running the probe gives: rows 1 to 5 and 8 `allow` on `feat/x`; rows 6 and 7 still `BLOCK` (the
  declared limit); rows 10 to 17 `BLOCK` on `feat/x`; row 18, the `on main` column and rows 19 to 24
  unchanged.
- In this repository, on this branch, the hook lets `git merge --ff-only origin/main` through.
- `python -m scripts.gate` passes.

**Result, 2026-12-11, on the fix commit's tree.**

- Before the fix, 36 of the new tests failed (commit `03497559`): 9 plain merges of `main` into a feature
  branch were blocked, and 27 switch-or-move cases were allowed or mis-placed.
- After it, `python -m pytest tests/test_enforcement_core.py` gives 246 passed and 2 skipped, with no rerun
  plugin output.
- The probe re-run matches the first bullet above, row for row.
- The gate result and the live-hook check are in `docs/dev/handoffs/merge-guard-direction.md`.
