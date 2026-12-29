# Run f1-followups, unit guards

Branch `chore/run-f1-followups`. The run's brief is `docs/dev/diagnosis/run-f1-followups.md`.
Items 251 and 249, both closed. No paid call. No prompt, metric, schema or product code changed.
The caller list, written before the first guard edit, is `docs/dev/blast-radius/run-f1-followups.md`, "Unit guards".

## Observed: item 251

The new tests against the unchanged guards, `22 failed, 9 passed`:

```text
FAILED ...TestAFailedListingIsARefusal::test_at_pre_commit[block-secrets]          (and the three other guards)
E    +  where False = GuardResult(blocked=False, messages=()).blocked
FAILED ...::test_a_staged_file_git_cannot_hand_over[block-secrets-notes.txt]       (and two more)
E    +  where False = GuardResult(blocked=False, messages=()).blocked
FAILED ...::test_a_secret_under_a_name_outside_ascii_is_found
E    +  where False = GuardResult(blocked=False, messages=()).blocked
FAILED ...TestTheCiSecretsScan::test_a_listed_file_it_cannot_read_is_refused_by_name
E   assert 0 == 1
FAILED ...TestATemplateThatIsNotUtf8::test_it_is_refused_by_name[evidence]         (and [consumers])
E   UnicodeDecodeError: 'utf-8' codec can't decode byte 0xff in position 0: invalid start byte
```

**Worse than filed: it needed no failure of git.** git quotes a file name outside ASCII (`"caf\303\251.txt"`), and the
guard then asked for a file of that quoted name, got nothing, and passed. So a key in a staged `café.txt` went through
`block-secrets` at commit time and through the CI scan. No tracked name here is outside ASCII today.

## What changed for item 251

- `gitutil.staged_files` and `staged_content` raise `StagedReadError` where they gave an empty value, and the listing
  uses `-z`. Without `-z` the raise would have refused every commit holding such a name.
- `block-secrets`, `route-security-lint`, `ruff-changed` and `validate-context` turn that into a refusal. The message
  names the guard and the read that failed, and claims only that nothing was checked. `ruff-changed` still allows a
  folder in no repository.
- `block-secrets` now reads all staged files from one git process: 25 files cost 26 processes before, 2 now.
- `ci_backstop.check_secrets` refuses a listed file it could not read, by name, so its count is of files it read. A
  secret and an unread file are both reported.
- Both dossier guards refuse a `TEMPLATE.md` that is not UTF-8, by name.

## Observed: item 249

- **The two `verify-binary-on-path` shapes no longer reproduce.** The 333 different Bash commands in the two
  transcripts `quote53.md` names were run through the guard's `decide` (nothing executed). The version before
  `c729ad86` refuses the reported commands, with the reported words; today's refuses none. Item 53's fix covered them.
  No guard code changed; both shapes are now cases in `tests/test_verify_binary_quote53.py`.
- **The merge guard's refusal reproduces, and what tips it is a space before the word**, not `^1` or `==`:

  ```text
  True  base=$(git merge-base $1^1 $2); echo "== merge $1"
  False base=$(git merge-base $1^1 $2); echo "merge $1"
  True  base=$(git merge-base $1 $2); echo "a merge $1"
  True  base=$(git merge-base a b); echo "== merge x"
  False base=$(git merge-base $1 $2); echo "== base $1"
  ```

  It is the eighth spelling in `docs/dev/tooling.md`, which did say seven and listed seven. That line says the owner
  was not asked about the eighth by itself.

## Found, not fixed, for the close-out to carry

1. A `TEMPLATE.md` that is missing or locked still reads as empty text, which turns off one check: refusing an
   untouched copy of the template. Throwaway repositories rely on the missing case.
2. `capture-before-compact` reads the same template and would still raise on one that is not UTF-8. It is a warning to
   the person and can't refuse anything. Read, not run.
3. A submodule entry named like a secret file (`x.key`) was refused by `block-secrets` before and is not now, because
   its content belongs to another repository. There is no submodule here.
4. `docs/wiki/` names neither changed function; the close-out's pass decides whether a page needs a word.

5. **One pytest run did not end.** `tests/test_enforcement_core.py` with `-n 3`, beside two other suites, printed all 272
   results with no failure, then its main process stayed busy (about 3.5 cores, no workers left) for over a minute
   until I stopped it. It printed no verdict, so it was not counted; the file was run again in four parts. Not looked
   into; the same command was not tried on the code before this change.

## Checked

- `tests/test_guards_failed_reads.py` (31 tests) passes with the change. Ten parts of the change were then undone one at
  a time in scratch copies, and the file failed each time.
- Seventeen other guard, hook and commit test files, none of them edited: `tests/test_enforcement_core.py` 270 passed
  and 2 skipped, the rest 311 passed and 2 skipped. `tests/test_verify_binary_quote53.py`, with its two new cases: 14
  passed.
- `python -m scripts.enforcement.ci_backstop` on this checkout: `2789 tracked files scanned, clean.`
- `python -m ruff check .`, `ruff format --check .` and `python -m mypy .` are clean.
- **Ordinary work still goes through:** this clone has the git hooks on (`core.hooksPath` is `.githooks`), so the
  commit holding this entry passed the Bash hook and every `pre-commit` guard with the change in place.

## Stops and refusals

- `block-doubled-backslash`, once: a heredoc script. Its message names the Write tool, which was used.
- The item-87 witness paused the first Write once; the same call was run again.
- No existing guard test failed on the change, so the park rule did not apply.

## Not seen

- A real git failure during a real commit; the tests break a throwaway repository on purpose.
- The changed scan inside GitHub's CI, and any of this on Linux.
