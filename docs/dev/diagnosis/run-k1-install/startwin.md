# Run k1-install, unit startwin

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## What was done

- **`starters/sartor-windows.ps1`**, the Windows starter: every step of `docs/dev/starters.md`, and the commands `menu`,
  `stop`, `key` and `help`. `backup`, `restore` and `update` are unit `backup`'s. Until then a yes to an update stops with
  `backup-failed` and changes nothing, so no version of this file updates without a backup.
- **`tests/test_starter_windows.py`**, 34 tests. All ran under **Windows PowerShell 5.1** (5.1.26100, printed by the probe
  below), never `pwsh`. On another system only the four that read the script run.
- `starters` is on the wiki-relevance list and `*.ps1` has a line-ending rule. The dossier has this unit's section.

## What changed on the contract page, for `startunix` and `backup`

Building it showed gaps. The page now says:

- **Our own running container is stopped before the port is looked at.** In the page's old order its own port counted as
  taken, and the app would have moved to another port at a restart.
- **`menu-ask` is new**: the menu had no words. A failed start still offers the menu, because the icon's window would close
  on the message.
- **`icon-failed` is new**: Windows can refuse a program the desktop. The app runs by then, so it is said and no more.
- **Where Podman makes no version (`engine-old`), nothing is asked first.** The old order asked "Get it now?" and then said no.
- **After a no to an update**, the saved copy stays the earlier starter. A newer copy would ask again at every click.
- `stop` never starts an engine, and `key` makes the app new only when demo mode changed.
- `{detail}` leaves out a last line that only points at `--help`, as `docker run` ends an error (from memory, not seen here).

## Red first

`tests/test_starter_windows.py` before the script existed: the four text tests failed.

```text
E   FileNotFoundError: [Errno 2] No such file or directory: '...starters...sartor-windows.ps1'
```

(The folder parts of that path are cut here.) Then the script was broken six ways, one at a time, in a copy: the label check
gone, the stop before the port gone, the IPv6 look gone, the key in an environment setting, settings read with a guessed
encoding, the saved copy replaced after a no. Five tests failed as they should. The settings test passed on a broken script,
because it did not check the port; it does now, and fails (`assert '5000' == '55986'`).

## Seen in a real console

The tests give answers through a pipe. A one-off probe typed into a real, hidden 5.1 console window, with the stand-in
engine and this computer's own Windows version. The key was saved, showed as stars, and was nowhere else:

```text
key on screen: False; saved: True
exit 0; other places: []
5.1.26100.10068 go * codes: 22 end
```

The last line is why the starter handles Ctrl+V itself: `Read-Host` was given the keystroke (character 22), not the
clipboard. Reading the clipboard then was **not** tried, so as not to touch this computer's own.

## A test that failed only beside others

With four workers, `test_the_whole_way_from_nothing` failed once: `port-moved` came after `starting`, so the stand-in
refused a port that had just been found free. It had passed alone. Measured: Windows hands out its free ports in a row
(`56318, 56319, 56320, ...`), and in 1286 tries no connection to an unused port succeeded. So the likely cause (inferred:
the clash itself was not recorded) is that a test whose starter moved to "the next port" took the one a test beside it had
just been given. `port_block()` in `tests/starters/harness.py` now gives each test 25 ports of its own, below the range the
system picks from. **`startunix` should use it too.** The starter is unchanged.

## Refusals

- `block-doubled-backslash` refused two long commands. It names the Write tool, which was used.
- The one-time pause on the first Write (item 87) fired; the call was re-run.

## Not seen

- Any real engine, `wsl --install`, the download page opening, or a browser opening.
- The icon being clicked. The test reads the shortcut's file: it names the saved copy and `menu`. It has PowerShell's own
  icon, because the repo holds no `.ico`.
- Windows 10, an ARM computer, or a computer that forbids scripts by policy.
- How each engine words a refused port. The starter looks for a few phrases; one it does not know becomes `start-failed`
  with the engine's words.
