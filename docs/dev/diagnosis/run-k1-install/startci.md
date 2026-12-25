# Run k1-install, unit startci

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## What was done

- **A new CI job in `.github/workflows/ci.yml`, run on three systems.** The names, for the owner, once they have been
  stable: `Starter: Windows`, `Starter: macOS`, `Starter: Linux`. No starter parked, so each has its job.
- **Each runs its starter's tests and the contract page's,** with the stand-in engine. It installs four packages and not the
  app, so it is quick and nothing but a starter can turn it red.
- **A missing shell fails these jobs.** The tests skip without one, and a job in which everything skipped would be green.
- **Every run then breaks the starter on purpose** (a wrong label on the container, in the runner's own copy) and wants the
  test to fail. That is item 216's "turns its own job red", shown on each system with no broken commit.
- `tests/test_starter_ci.py` pins all of this.

macOS is `macos-15`, not `macos-latest`, so a new version is a change somebody makes. `ubuntu-latest` is Ubuntu 26.04.

## Changed in the tests, from reading them for macOS and Linux

None of these four was seen to fail: this machine has neither system. Each is reasoned from the code.

- **The search for the test's key followed links.** The `wget` test links every program of the computer into its folder, so
  each start would have read them all, and stopped at one it may not read. Links are now passed over.
- **Ports.** macOS and Linux keep a port busy for up to a minute after its last connection. A worker has 20 blocks of
  ports, so a quick one could have run out. The tests now ask for such a port to be given.
- **The stand-in app looked up the computer's name** when it started, which can take seconds on a Mac.
- **The typed-key test slept half a second** for the echo to go off. It now waits until it is off.

## Red first

`tests/test_starter_ci.py` before the job existed: 6 failed, 1 skipped.

```text
E   KeyError: 'starters'
```

## The job's steps, run here before the push

In a copy of the tree, in a new environment with only the four packages:

- Windows: 75 passed, 1 skipped, in 3 min 51 s with 8 workers. The starter broken: exit code 1, 1 failed.
- The macOS and Linux starter, under Git's `dash`: 67 passed, 3 skipped. Broken: exit code 1, 1 failed.
- With PowerShell taken off the path: `Failed: this job must run the starter: needs Windows PowerShell`.

## Item 216

Reopened: its old `blocked_on` named an answered question. It is set back to `blocked` on the one thing left, the result of
this push, because nothing may be committed after `green`. The close-out reads the result in this unit's card and closes it.

## Refusals

- `verify-binary-on-path`: `free` is not on this machine. The command was run without it.
- The one-time pause on the first Write (item 87) fired; the call was re-run.

## Not seen

- The three jobs themselves: their result comes after the push and is in the unit's card.
- A real engine, an installer, a real browser or an icon being double-clicked, on any system.
- Windows 10 or 11: the Windows runner is Windows Server. An Intel Mac, macOS 13, 14 or 26.
- busybox, Fedora, Arch and the other Linux systems the page names.

## The full gate

On `35918f09`, 2.66 GB free at the start:

```text
5940 passed, 17 skipped, 1 xfailed in 1226.97s (0:20:26)
[ux] networkidle pre-drain: 2 stall(s) in 115 reach(es), 26.2 s waiting
223 passed, 5958 deselected in 761.57s (0:12:41)
gate: all steps passed.
```

## The first push was red: a backup could replace another

CI run 51813614945 on `add7baf5`. `Starter: Windows` and `Starter: macOS` passed. `Starter: Linux` failed, and so did two
required checks that run the same tests on Linux (Python 3.12 and 3.13; 3.11 passed).

```text
tests/starters/scenarios.py:417: in test_a_backup_is_a_dated_file_without_the_key
E   AssertionError: assert 1 == 2
tests/starters/scenarios.py:464: in test_a_restore_puts_everything_back_but_the_key
E   AssertionError: assert 'two' == 'one'
```

**This is a defect of the starters, not of the tests.** A backup is named by the second. Two in one second had one name,
and on macOS and Linux the second replaced the first. A restore makes a backup of what is there before it reads the given
file, so it could replace the very backup it was given, and then "restore" the present data. A person would have to
restore within a second of a backup, or get the same name again when the clocks go back. On Windows it ended in
`backup-failed`, with nothing lost.

**The fix, this unit's one fix round:** both starters wait for the next second while a file of that name is there, and the
contract page says so. A new shared test puts files at the next eight names. Red first, on both starters:

```text
E   AssertionError: assert {b'././@PaxHe... earlier one'} == {b'an earlier one'}
E     The backup was not made: Exception calling "MoveTo" with "1" argument(s): "Cannot create a file when that file already exists.
```

After it, the four starter test files together: 144 passed, 4 skipped.

The three tests that Windows skips passed on both systems in that run: the typed key is not shown, `wget` does without
`curl`, and the real system is known. The broken starter failed its test on Windows and macOS; Linux did not get that far.

`pip-audit` was red too: advisory, and already known (the plan's answer 15). Its log was not read here.

**A trap:** two `pytest` runs at once, without `-n`, use the same ports, and one failed with `port-moved`. Give one of them
another `PYTEST_XDIST_WORKER`, or use one run with `-n`.

The second full gate, on `051cefe2`, 2.35 GB free at the start:

```text
5942 passed, 17 skipped, 1 xfailed in 1168.83s (0:19:28)
[ux] networkidle pre-drain: 2 stall(s) in 115 reach(es), 25.3 s waiting
223 passed, 5960 deselected in 759.39s (0:12:39)
gate: all steps passed.
```
