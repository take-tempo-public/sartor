# Run k1-install, unit contract

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## Read this first: Podman no longer supports two kinds of computer the floors allow

The owner's floors are Windows 10 and macOS 13. Podman 6.0.0 (2026-06-24) dropped both Windows 10 and Intel Macs. From
its release notes, read as raw text on 2026-12-25:

```text
- Support for running on Intel Macs has been removed.
- Support for running on Windows 10 has been removed.
```

- The Windows guide at `v6.2.1` agrees: "you need Windows 11 or later", "WSL v2.5.1 or later is required", and "The Podman
  installer no longer automatically installs WSL."
- `v6.2.1` (2026-11-24, the latest) ships one macOS installer, `podman-installer-macos-arm64.pkg`. `v5.8.3` (2026-06-12)
  still had `-amd64.pkg`, and its Windows guide accepted "a recent release of Windows 10".

**What the contract does:** the floors stay as the owner set them. An engine already on the computer is used. On Windows 10
and on an Intel Mac without one, the starter says it cannot install Podman there, and stops.

**For the owner, one question:** what should those people get? (a) Refuse them, and state Windows 11 and Apple silicon as
the floors. (b) Install Podman 5.8.3 there, a release line that no longer gets new features. (c) Point them at Docker.
Recommended: (a) for the alpha. It is honest, and it costs no untested path. Whether 5.8.3 still gets security fixes was
not looked up.

**This did not park the unit:** the plan already says what to do where no installer can be cited, nothing is installed in
this run, and the answer changes one message and one table row.

## The other thing the owner should know: Windows and macOS get a download page, not an installer run

The owner chose "Offer, ask once, run installer". Podman's documentation names the installer files for Windows and macOS
but gives **no command** for either, and the plan says that such a system gets the download page. So the starter opens the
page and names the exact file. Linux gets the documented package command. Opening the MSI from the starter would be a small
change once someone has seen it work on a real machine.

## What was done

- **`docs/dev/starters.md`**, published in the dev docs: names, the steps in order, the rules for the engine, port, key and
  backups, every engine call, and every message with its exit code.
- **`tests/starters/`**, the stand-in engine. It builds the list of calls it accepts from the page, so a starter that makes
  another call is refused. It records each call, can fail at any step, writes the key with the real `save_key.py`, and
  answers `/healthz`. `harness.py` hides this computer's own Podman behind a trap.
- **`save_key.py`**, run as `python -m save_key`. Not a flag of `sartor`: importing `app` took 2.17 s and made `configs/`,
  `output/` and `resumes/` in the data folder, so it could not "do nothing else". `app.py` now imports the writing function.

## Choices made here that the plan left open

- **Ready means `/healthz` answers on this computer's port**, not the engine's own health state. It proves the port too, and
  works if Podman's default image format drops the health check (not tried).
- **A container without the starter's label is never touched**, even if it is called `sartor`.
- **A restore first backs up what is there**, then checks the file, and only then empties the volume.
- **There is no check for a newer version.** A person updates by pasting the newer line.
- **The backup folder may be in a cloud-synced Documents folder.** The message says so. The owner chose the place.
- **The Windows and macOS virtual machine comes from `quay.io`.** The sentence for `SECURITY.md` should name it.

## Red first, and what the tests showed

`tests/test_save_key.py`, before the module existed:

```text
E   ModuleNotFoundError: No module named 'save_key'
```

- Every call on the page reached a program unchanged from Windows PowerShell 5.1 and from Git's `sh`.
- The page's backup and restore commands ran under GNU `tar` in Git's shell, on folders here: the key is left out, a restore
  replaces everything, and a file cut short or of another kind changes nothing. With the page's first check
  (`tar -tf ...`) taken out, the bad-file tests fail.
- The stand-in costs about 0.4 s a call on this machine, most of it starting Python and the shell.

## Refusals

- `verify-binary-on-path`: `free` is not on this machine. Dropped.
- `block-doubled-backslash` and `block-long-bash-command` refused one long command. They name the Write tool; it was used.
- The one-time pause on the first Write (item 87) fired; the call was re-run.

## Not seen

- Any real engine: rootless Podman, `cp` and `machine` on Windows or macOS, a key piped through a real `run -i`.
- Any installer, `wsl --install`, or the download page. The Linux commands are Podman's, quoted, not run.
- `sh` on macOS and Linux: this machine has Git's only. The real-`tar` tests skip where `tar` is not GNU, so on macOS.

## The first fast gate failed

On `6b96d76e`: 1 failed, 5817 passed. The new tests walk their own temp folders and were not on the reviewed list, which
unit `recall`'s card had said to do. Listed, and the gate run again; its result is in the unit's card.

```text
E   AssertionError: Recursive file walk(s) outside the reviewed list.
```
