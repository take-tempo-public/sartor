# Run k1-install, unit startunix

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## What was done

- **`starters/sartor-unix.sh`**, one POSIX shell script for macOS and Linux: every step of `docs/dev/starters.md`, and the
  commands `menu`, `stop`, `key` and `help`. `backup`, `restore` and `update` are unit `backup`'s; until then a yes to an
  update stops with `backup-failed` and changes nothing.
- **The tests both starters share are now one set**, `tests/starters/scenarios.py`. They came out of
  `tests/test_starter_windows.py`: the test names before and after are the same but for one, which joined the message check,
  and that file still passes (33). Unit `backup` writes each shared test once.
- **`tests/test_starter_unix.py`** runs that set on this starter and adds what only macOS or Linux has.
- **The page** has a new section on the icon, and says how Linux runs its package command.

## Where it ran, and where it did not

**No Mac and no Linux computer has run this script.** It ran here, on Windows, under the two shells that come with Git:

- `dash`, the stricter one, which the tests use here: 71 passed, 2 skipped (with `tests/test_starter_contract.py`).
- `sh`, which is bash 5, for one run with the harness changed and changed back: 70 passed, 2 skipped. That was before the
  last small edits to `engine_shown`.

`startci`'s jobs are the first real macOS and Linux. Three tests skip on Windows and first run there: a key typed into a real
terminal is not shown, `wget` in place of `curl` (Linux), and the real system's name, processor and version.

## Choices made here that the page left open

- **`curl`, or else `wget`,** asks the app whether it is ready and looks for taken ports. From memory, not checked: Ubuntu's
  desktop has `wget` and not `curl`.
- **On Linux the icon is also in the menu of programs,** because many Linux desktops show none on the desktop.
- **The package command runs in the window itself,** not through a pipe, so its password and its questions work. Its own
  error is on the screen, and the message gives the exit code.
- **A `case` is kept out of `$( )`.** From memory, not seen here: macOS's bash 3.2 cannot read one there.

## Red first

`tests/test_starter_unix.py` before the script existed: every test failed.

```text
E   FileNotFoundError: [Errno 2] No such file or directory: '...starters...sartor-unix.sh'
```

(The folder parts of that path are cut here.) Then the script was broken eight ways, one at a time, and each was caught: the
label check gone, the stop before the port gone, the IPv6 look gone, the answer left exported, the saved copy replaced after a
no, the icon's path not quoted, any version accepted, the exit code of a shown call lost.

## Refusals

- `block-doubled-backslash` refused two commands. It names the Write tool, which was used, or the text was changed.
- The one-time pause on the first Write (item 87) fired; the call was re-run.
- A Write to a scratch file was refused because an earlier unit had left a file of that name in the temp folder, and the next
  command ran that old file. It stopped at its first check and wrote nothing. Use a name with the unit in it.

## Not seen

- Any real engine, `sudo`, any package manager, the download page or a browser opening.
- Either icon being double-clicked. The Mac one was run by a shell from a folder with a space, a quote and a `$` in its name.
  macOS may ask whether Terminal may use the Desktop folder; GNOME may still ask before it starts a desktop icon.
- busybox (Alpine), bash 3.2 (macOS), openSUSE's and the others' real names in `/etc/os-release`.

## The first fast gate failed

On `086265e8`: 1 failed, 5901 passed, in 18 minutes with 1.98 GB free at the start. The page's check takes a single word in
backticks for the id of a message or a call, and two of the new sentences had one. Reworded, and the gate run again; its
result is in the unit's card.

```text
FAILED tests/test_starter_contract.py::TestThePage::test_every_id_the_text_uses_is_in_a_table
```
