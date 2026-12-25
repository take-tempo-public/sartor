# Run k1-install, unit backup

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## What was done

- **Both starters have `backup`, `restore <file>` and `update`,** and a yes to an update now makes a backup and goes on.
- **The tests are shared** (`tests/starters/scenarios.py`): each is written once and runs on both starters. The macOS and
  Linux file adds two: a file dropped into a Mac's terminal, and a Linux without a Documents folder.
- **The contract page** has the rules made exact, one call changed and one new message.

## What changed on the contract page, and why

- **An update gets the new image before it stops anything.** In the old order a failed download came after the backup had
  stopped the app, and left it stopped.
- **A restore that stops partway is told apart from a file that is no backup.** The command in the container exits 3 when it
  refuses the file, before it changes anything: `restore-bad`, and the app runs again. Any other failure is the new
  `restore-half`: it names the backup to put back, and the app is not started on data that may be incomplete.
- **A backup's message comes before the app starts again,** so a start that fails cannot hide where the backup is.
- **A restore uses this starter's own image.** An earlier starter with an earlier backup is then the way back to an earlier
  version. The backup itself uses the old image, or this starter's when the old one is gone.
- **A name alone is looked for in the backup folder too,** because the icon's window has no folder a person knows.
- **`{detail}` leaves out tar's closing line.** GNU tar 1.35 ends its errors with
  `tar: Exiting with failure status due to previous errors` or `tar: Error is not recoverable: exiting now` (seen here).
- In demo mode a restore does not ask for the key.
- On macOS and Linux the backup is readable only by the person. On Windows it has the Documents folder's own rights.

## Red first

The tests on the starters as they were: 35 failed, 95 passed, 3 skipped. For example:

```text
E   assert 'image-failed' in ['update-ask', 'backup-failed']
E   AssertionError: assert 'backup-failed' in []
```

Then both starters were broken nine ways, and the macOS and Linux one a tenth, one at a time in a copy. Every one is
caught. Two of those results were not good at first:

- Taking out the look at the copy's size was **not** caught: no test had an empty copy. The stand-in can now make one.
- Taking out the backup before a restore failed, but the copy also lacked a module that the key step needs, so it would
  have failed anyway. Run again with the module, next to an unbroken copy that passed.

The new tests, but for `test_nothing_to_back_up`, also pass on the macOS and Linux starter under Git's `sh`, which is bash 5.

## A key inside a backup

The commit's security review found that a restored file could hold an API key: the starter would then find a key and not
ask, and the person's data would go to someone else's account. The command in the container now removes the key file after
unpacking. The second review found the first fix incomplete: an unpacking that failed ended the command before the
removal, and the next start would have used that key. It now happens either way, and a failed unpacking exits 4. The
fast gate that had started on the first fix was stopped. The test with the real `tar`, before each fix:

```text
E   AssertionError: assert not True
E   assert 2 == 4
```

A restored file is otherwise trusted: whoever made it chose the data. The question before a restore does not say so.

## A trap on the page

A `|` in a call breaks the page's table, for Markdown and for the tests' parser: 108 tests failed at once on a command with
`||`. The command now uses `if ... then ... else`.

## Refusals

- `block-doubled-backslash` refused one command. It names the Write tool, which was used.
- The one-time pause on the first Write (item 87) fired; the call was re-run.

## Not seen

- **Any real engine.** Nothing here has shown a real container's `cp`, or that `start -a` hands on the exit code 3. If an
  engine does not, a wrong file gives `restore-half` instead of `restore-bad`: too careful, not harmful.
- The three commands on a Mac, on Linux, or in bash 3.2. The file's rights (`0600`) are checked only there.
- Dropping a file into a real terminal window. What each one writes is from memory.
- A Documents folder that a cloud service manages, or a full disk. A large backup: it needs room twice, once inside the
  container and once in Documents.
- macOS asking whether Terminal may use the Documents folder. A no should give `backup-failed`.
