```toml
schema = 1
id = 249
kind = "item"
title = "Three guard false blocks seen in run a2-guards and not fixed there: two in verify-binary-on-path, one in block-merge-to-main"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-a2-guards", "chore/run-f1-followups"]
refs = [
  "scripts/enforcement/guards/verify_binary_on_path.py",
  "scripts/enforcement/guards/block_merge_to_main.py",
  "docs/dev/diagnosis/run-a2-guards/quote53.md:105-109",
  "docs/dev/diagnosis/run-a2-guards/record206.md",
  "docs/dev/tooling.md",
  "docs/dev/diagnosis/run-f1-followups/guards.md",
]
summary = "Two verify-binary-on-path false blocks on grep patterns; the merge guard refuses a read-only merge-base loop."
resolution = "Both grep-pattern shapes were already fixed by item 53's change and are now tested; the merge guard's refusal is listed in tooling.md with its way round."
verified_by = [
  "tests/test_verify_binary_quote53.py::test_quotes_inside_a_substitution_do_not_block",
  "docs/dev/diagnosis/run-f1-followups/guards.md",
]
```

Each is a guard refusing a harmless command. None was fixed in run `a2-guards`; each is outside the item its unit
was fixing.

**`verify-binary-on-path`, two shapes** (found by unit `quote53`'s scan of past transcripts, not reproduced there):

- `'^from' not found on PATH`, on a command of the form `for ...; do grep -nE "argparse|sys.argv|de...`: a word
  from inside a quoted `grep` pattern in a `for` loop's body is taken for the command's leading binary.
- Two "binaries" taken from inside a quoted `grep` pattern on a command ending `$S/red-one.log)`. The pattern names
  a local path, so it is not quoted here; the transcript reference is in `quote53.md:107-108`.

**`block-merge-to-main`, an eighth harmless refusal** (met live in unit `record206`, 2026-12-22): a read-only `for`
loop that ran `git merge-base`, `git diff --stat` and `git diff` per row and merged nothing. Probed against the
guard's own `claude_check` (nothing run): `git merge-base` alone is allowed in every form tried;
`base=$(git merge-base $1^1 $2); echo "== merge $1"` is refused and `base=$(git merge-base $1 $2); echo "merge $1"`
is allowed. So the refusal comes from the guard's fail-closed rule on text it cannot parse that holds `git`, the
word `merge` and a `$`. Which character tips the parse (`^1` or `==`) is **not established**. Way round used: run
each `git merge-base` and `git diff` as its own plain command. It is not yet in `docs/dev/tooling.md`'s list of
harmless refusals, which says "seven".

**The owner's standing position on the merge guard** (2026-12-11, 2026-12-18, 2026-12-21): each over-block has a
one-step way round, and narrowing the guard is how its defects opened. So the likely outcome for the third bullet is
a line in `tooling.md`, not a code change.

## Updates

### 2026-12-23 -- filed at the close-out of run `a2-guards`

`watching`: nothing is being built. The first step for whoever takes it is a reproduction of each shape at the
branch head, as unit `quote53` did for item 53.

### 2026-12-24 -- one more false match by the merge guard (run a4-leftovers, unit gaps3)

`block-merge-to-main` refused a heredoc script that would have added tests: it read the words for a merge inside the
tests' text. `block-doubled-backslash` refused the same command, rightly. The Edit tool was used, which carries no
command for either guard to read. Status unchanged.

### 2026-12-29 -- each shape run, and closed (run `f1-followups`, unit `guards`)

- **Both `verify-binary-on-path` shapes no longer reproduce.** The real commands were taken from the two transcripts
  and run through the guard twice: refused by the version before `c729ad86` (item 53's fix), allowed by today's. Each
  holds quotes inside a `$(...)`, which is what that fix passes over. No guard code changed; both shapes are now cases
  in item 53's test.
- **The merge guard's refusal does reproduce, and what tips it is now known:** a space before the word "merge", not `^1`
  or `==`. `$(` outside quotes stops the guard from splitting the line, and the word rule then accepts "merge" up to six
  words after `git`. As expected above, it is a line in `docs/dev/tooling.md` (the eighth), not a code change.
- **The 2026-12-24 false match** is the seventh on that list: every heredoc body is judged as commands.
