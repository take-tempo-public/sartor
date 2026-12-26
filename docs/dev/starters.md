# The starters: what each one does

> **Purpose:** the contract both starters are built to: names, steps and their order, the engine
> calls, every message and exit code, and the rules for the engine, the port, the API key and
> backups.
> **Audience:** `dev` — anyone building, testing or changing a starter.
> **Authoritative for:** a starter's behavior. The tests read the tables on this page, so a
> starter that differs from it fails. How a person installs Sartor is in
> [install](../user/install.md); how a release is made is in [releasing](releasing.md).

A **starter** is one script that a person downloads with one pasted line. It sets up a container
engine, the Sartor image, the data volume and the API key, starts the app and opens the browser.
After that a desktop icon runs it. Everything it does goes through the engine's command line.

**Status:** both starters are written. Neither is published, and nothing here has run on a real
engine except where it says so.

## Names

| What | Value |
|---|---|
| Windows starter | `starters/sartor-windows.ps1`, for Windows PowerShell 5.1 |
| macOS and Linux starter | `starters/sartor-unix.sh`, for a POSIX `sh` |
| Image | `ghcr.io/take-tempo-public/sartor:<version>` |
| Container | `sartor`, with the label `app.sartor.starter=1` |
| Helper containers | `sartor-backup`, `sartor-restore` |
| Data volume | `sartor-data`, mounted at `/data` |
| Settings folder, Windows | `%LOCALAPPDATA%\Sartor Starter` |
| Settings folder, macOS | `~/Library/Application Support/Sartor Starter` |
| Settings folder, Linux | `${XDG_DATA_HOME:-~/.local/share}/sartor-starter` |
| Backup folder | `Sartor backups` in the person's Documents folder |

The settings folder is deliberately not called `sartor`: that is where an installed Python package
keeps its data ([`sartor_home.py`](../../sartor_home.py)). It holds the saved copy of the starter
that the icon runs, and `settings.txt`, one `name=value` per line:

| Setting | Meaning |
|---|---|
| `version` | the starter version that last started the app |
| `image` | the image that last started the app |
| `override` | the image override, when one is in use |
| `port` | the port on this computer |
| `mode` | `key` or `demo` |

Write the file whole to a second name and rename it, so a stop halfway leaves the old one. A
missing file, or a missing or unreadable value, means the default, never an error.

## Version and image

- A starter carries **one exact version** in one line of its own. A pre-release has no `latest`
  image tag and is not GitHub's "latest release", so nothing may ask for the latest Sartor.
- That version is the image tag, spelled as in the git tag without its `v` (`1.1.0-alpha.1`). A
  test compares it with `pyproject.toml` through
  [`scripts/release_version.py`](../../scripts/release_version.py), so a version bump that forgets
  a starter fails.
- **Image override:** `SARTOR_IMAGE` names a local image. The starter then never downloads one, and
  stops if that image is not there. The override is kept in the settings, because the icon starts
  without it. `SARTOR_IMAGE=published` ends it.

## Running a starter

The pasted line **saves the script to a file and then runs the file**. It never pipes the script
into a shell: the script's questions would then read the script itself as the answers.

| Command | What it does |
|---|---|
| (none) | the steps below, in order |
| `menu` | the same, then offers the other commands (`menu-ask`) until an empty answer or the window is closed; what the icon runs |
| `stop` | stops the app and keeps everything |
| `key` | asks for an API key and saves it, replacing any saved one; ends demo mode |
| `backup` | makes a [backup](#backups) |
| `restore <file>` | puts a backup back, and starts the app |
| `update` | makes a backup, then starts this starter's image in a new container, the same image too |
| `help` | lists these |

- When the steps fail under `menu`, the offer still comes, because the icon's window would otherwise close on the message.
  The exit code is the steps' own.
- `stop` never sets up or starts an engine: when none answers, nothing runs, so it says `not-running`.
- `key` uses the image that last started the app, and gets the image and the volume if they are not there. If the mode
  changed while the app runs, it does steps 9 to 12 again.
- `restore` without a file, or anything after another command, is a wrong command.

## System floors

Sartor supports a host system while its vendor still ships security updates for it and a supported
container engine still runs on it. That rule, and the two numbers, are the owner's (2026-12-25).

| System | Oldest version | In words, the `{floor}` of the message |
|---|---|---|
| macOS | `14.0` | `macOS 14` |
| Windows | `10.0.19045` | `Windows 10 22H2 (build 19045)` |

- Windows 10 and 11 both call themselves 10.0, so the build number is what counts. Linux has no floor.
- **Windows 10 22H2 and Intel Macs pass the floor but get no engine from the starter**
  ([`engine-old`](#the-engine)): Podman 6 dropped both. They work only with an engine that is already
  there, and nobody has tried that on a real one.
- The numbers do not move by themselves. Look at them again when Apple or Microsoft ends a version.

## The steps

In this order. A step that fails prints its message and exits; running the starter again picks up
at the same place, because each step first looks at what is already there.

1. **System floor.** Below [the floor](#system-floors): `floor`. Linux has none.
2. **Engine.** See [the engine rule](#the-engine).
3. **Our container.** `container-inspect`. If a container named `sartor` exists without the label,
   someone else made it: `foreign`, and it is not touched.
4. **Already running, same image, and it answers:** say `running`, open the browser, and finish.
5. **Different image from last time** (the `image` setting is set and differs): this is an update.
   Ask `update-ask`. On yes, do step 6 first, so that a failed download stops nothing. Then make a
   [backup](#backups), if there is a volume, and go on at step 7.
   On no, go on with the old image if it is still there, or else exit with `update-no`. If the old one is
   running and answers, that is step 4.
6. **Image.** `image-inspect`; if it is absent, say `image-get` and `pull`. With an override, never pull.
7. **Volume.** `volume-inspect`; if it is absent, `volume-create`.
8. **Key.** See [the key rule](#the-api-key).
9. **Port.** If our container is running, `stop` it first, or its own port would count as taken. See
   [the port rule](#the-port).
10. **Start.** Remove our stopped container, then `run`. A container
    is always made new: it holds nothing, because all data is in the volume.
11. **Wait.** Ask `http://127.0.0.1:<port>/healthz` until it answers with `"app"` equal to `"sartor"`,
    for up to 120 seconds, and look every few seconds at whether the container is still running. This
    is asked from the person's side, so it also proves the port works. It does not use the engine's
    own health state, which an image built in Podman's default format may not carry (not tried here).
12. **Settings, icon, browser.** Write the settings, save the starter's copy, make the icon if there
    is none, open `http://localhost:<port>`, and say `ready`. After a no at step 5, keep the copy that is there:
    it goes with the image that runs. An icon that cannot be made is `icon-failed`, and the start goes on.
    See [the icon](#the-icon).

## The engine

Look for `podman`, then `docker`, on the `PATH`. The first one whose `info` works is used, for every
call of that run.

If `podman` is there but `info` fails, on Windows and macOS its virtual machine is missing or
stopped: `machine-list`; if it lists none, say `machine-new` and run `machine-init`; then
`machine-start`; then `info` once more. If it still fails: `engine-down`, with the engine's own last
line. On Windows, a failed `machine-init` first offers `wsl-ask`.

If neither is there and the table says `engine-old`, say that and ask nothing. Otherwise offer once to
help (`engine-ask`). On no: `engine-none`. On yes, the table says what happens. It rests on Podman's own documentation, read 2026-12-25: the
[installation page](https://podman.io/docs/installation), the
[Windows guide](https://github.com/containers/podman/blob/v6.2.1/docs/tutorials/podman-for-windows.md)
and the [6.0.0 release notes](https://github.com/containers/podman/releases/tag/v6.0.0).

| System | What the starter does | What Podman documents |
|---|---|---|
| Debian 11+, Ubuntu 20.10+, Linux Mint | asks for the password and runs `sudo apt-get update`, then `sudo apt-get -y install podman` | these commands |
| Fedora, CentOS Stream 9+ | `sudo dnf -y install podman` | this command |
| Arch, Manjaro | `sudo pacman -S podman` | this command |
| Alpine | `sudo apk add podman` | this command |
| openSUSE | `sudo zypper install podman` | this command |
| Any other Linux | opens the installation page | no command, or one for a system not listed here |
| Windows 11 | opens the download page and names the file, `podman-installer-windows-amd64.msi` or `-arm64.msi` | an MSI from the release page, by default for one user and with no administrator. **No command line** |
| Windows 10 | says `engine-old` and exits | 6.0 removed support for Windows 10 |
| macOS, Apple silicon | opens the download page and names the file, `podman-installer-macos-arm64.pkg` | "Use the Installer (Recommended)". **No command line** |
| macOS, Intel | says `engine-old` and exits | 6.0 removed support for Intel Macs |

- **The download page** is `https://github.com/containers/podman/releases/latest`. The starter opens
  it because no installer command is documented for those two systems, and nothing in this project
  has tried one. After opening it: `engine-page`, and exit. The person installs, and starts again in
  a new window, where the `PATH` is new.
- **An engine that is already there is used on every system**, `engine-old` ones too. Only getting a
  new one is refused.
- **`wsl-ask`** runs `wsl --install` as administrator, the command the Windows guide gives, because
  the Podman installer "no longer automatically installs WSL". Then `wsl-restart`, and exit.
- **Does the installer bring an engine?** On Linux the package is the engine. On Windows and macOS it
  brings the `podman` command; the engine is inside the virtual machine, which `machine-init`
  downloads from `quay.io`. That is why those two steps are the starter's own. The starter does not
  point at Podman Desktop, which on a tester's Mac had left no engine (item 100).

- **On Linux the starter shows each command, then runs it in the same window**, so that the
  password and any question of the package manager work as usual. After the last one it looks for the
  engine on the `PATH` and goes on. A command that fails is `engine-failed`, with its exit code.

## The icon

- **Windows:** a shortcut on the desktop, `Sartor.lnk`.
- **macOS:** a file on the desktop that Terminal runs, `Sartor.command`.
- **Linux:** `sartor.desktop`, on the desktop and in the menu of programs
  (`${XDG_DATA_HOME:-~/.local/share}/applications`), because many Linux desktops show no icons on the
  desktop. GNOME also wants the one on the desktop marked as trusted, which the starter tries.

Each runs the saved copy as the menu, in a window of its own.

## The port

The port inside the container is always 5000. On this computer it is the remembered port, or 5000.
If something else answers there, take the next free one, up to 20 further, and say `port-moved`. If
none is free: `port-none`. Remember the port that worked.

A port is **taken** when anything accepts a connection on it at `127.0.0.1` or `::1`. Both matter:
the browser may try either for `localhost`. If the engine still refuses the port at `run`, try the
next one, once. The app is only ever published on `127.0.0.1`.

The remembered port comes first because a browser keeps what it stores per address, port included.

## The API key

1. `mode=demo`: start in demo mode, say `demo`, and do not ask again. `key` ends it.
2. Otherwise `key-check`. If a key is saved, use it and do not ask.
3. If not, ask `key-ask` with hidden typing. An empty answer is demo mode.
4. Give the key to `save-key` **on standard input**, with a line end. Never put it in an argument, an
   environment setting, a file, or a message.
5. `save-key` exits 0 when it is saved. On 3 it was not a key: say `key-bad` and ask again, three
   times in all, then exit. Anything else: `key-failed`.

[`save_key.py`](../../save_key.py) does the writing, and nothing else. It does not ask Anthropic
whether the key works; a wrong key shows at the first AI step. The app reads the file at each AI
step, so a new key needs no restart. Leaving demo mode does: `SARTOR_DEMO` is set on the container.

## Backups

**What it is:** one file, `sartor-backup-YYYY-MM-DD-HHMMSS.tar`, in the backup folder, holding
everything in the volume except the API key and the running copy's instance file. Backups get
copied and mailed; the key must not travel with them. When a file of that name is there, the starter
waits for the next second: a backup never takes the place of another.

**Making one:** without a volume, `backup-nothing`. It runs in the image that last started the app,
or, when that one is gone, in this starter's own: only its tar program is used. Say `backup-start`, and
`stop` the app if it runs. `helper-rm`, `backup`, then `copy-out` to a name ending in `.partial`,
which is renamed only when it is there and not empty, so a half-made file never looks like a
backup. `helper-rm` again. Say `backup-done` with the full path, or `backup-failed`.

The backup command then starts the app again if it was running (steps 9 to 12, with the image it had).
A failed backup does so too, whatever it was made for, and ends the command. The message comes
before the start, so that a start that fails cannot hide it.

On macOS and Linux only the person can read the file, and the folder if the starter made it.

**Restoring one:**

1. Find the file. A name without a folder is also looked for in the backup folder. Quotes around the
   name are dropped, and on macOS and Linux a backslash before a character: that is how a
   terminal writes a file dropped into it. No such file: `restore-missing`.
2. Steps 2 and 3. If the volume exists, ask `restore-ask`. Only the typed word `yes` goes on;
   anything else is `restore-no`, and nothing has changed.
3. Step 6, with this starter's own image, so that an earlier starter with an earlier backup is the
   way back to an earlier version. Then a backup of what is there now, which stops the app; if that
   fails, nothing has changed. Without a volume, step 7 instead.
4. `helper-rm`, `restore-create`, `copy-in`, `restore`, `helper-rm`. The command in
   `restore-create` first reads the file to its end and looks for the database in it. Only then does it
   empty the volume and unpack, so a damaged or wrong file changes nothing: `restore-bad`, and the
   app starts again if it was running. A key in the file is removed after unpacking, also
   when that failed: a file from someone else must not bring a key of theirs.
5. If `restore` ends with anything but 0 or 3, the volume may be half filled: `restore-half`, which
   names the backup made at 3, or the given file when there was none. The app is not started on it.
6. Say `restore-done`. Unless in demo mode, say `restore-key`, because the key was not in the
   backup. Go on from the key step.

**Updating** always makes a backup first, when there is data, and stops if that fails. There is no
check for a newer version: a person updates by pasting the newer release's line. A starter also
cannot tell an older version from a newer one, so going back is an update like any other. The
database may not open in the older app, and the backup is the way out.

**Privacy.** On many computers the Documents folder is copied to a cloud service (OneDrive, iCloud).
A backup holds the person's résumé data, so `backup-done` gives the full path and says so.

## Engine calls

Every call a starter may make, and no others: the stand-in engine refuses the rest. `{image}`,
`{port}` and `{file}` are filled in. No argument contains a double quote, because Windows PowerShell
5.1 loses those on the way to a program. A host file is always given as `./name`, from inside its
folder: an engine can read the colon in `C:\` as the end of a container's name.

| Step | Arguments |
|---|---|
| `info` | `info` |
| `machine-list` | `machine list --format {{.Name}}` |
| `machine-init` | `machine init` |
| `machine-start` | `machine start` |
| `image-inspect` | `image inspect {image}` |
| `pull` | `pull {image}` |
| `volume-inspect` | `volume inspect sartor-data` |
| `volume-create` | `volume create sartor-data` |
| `container-inspect` | `container inspect -f {{.State.Status}}/{{.Config.Labels}} sartor` |
| `key-check` | `run --rm -v sartor-data:/data {image} test -s /data/.api_key` |
| `save-key` | `run --rm -i -v sartor-data:/data {image} python -m save_key` |
| `run` | `run -d --name sartor --label app.sartor.starter=1 -p 127.0.0.1:{port}:5000 -v sartor-data:/data {image}` |
| `run-demo` | `run -d --name sartor --label app.sartor.starter=1 -p 127.0.0.1:{port}:5000 -v sartor-data:/data -e SARTOR_DEMO=1 {image}` |
| `logs` | `logs --tail 20 sartor` |
| `stop` | `stop sartor` |
| `rm` | `rm sartor` |
| `helper-rm` | `rm -f sartor-backup sartor-restore` |
| `backup` | `run --name sartor-backup -v sartor-data:/data:ro {image} tar -C /data --exclude=./.api_key --exclude=./sartor-instance.json -cf /tmp/sartor-backup.tar .` |
| `copy-out` | `cp sartor-backup:/tmp/sartor-backup.tar {file}` |
| `restore-create` | `create --name sartor-restore --user 0 -v sartor-data:/data {image} sh -c 'set -e; if tar -tf /tmp/sartor-restore.tar ./db/resume.sqlite; then find /data -mindepth 1 -delete; code=4; if tar -C /data --numeric-owner -xpf /tmp/sartor-restore.tar; then code=0; fi; rm -rf /data/.api_key /data/sartor-instance.json; exit $code; else exit 3; fi'` |
| `copy-in` | `cp {file} sartor-restore:/tmp/sartor-restore.tar` |
| `restore` | `start -a sartor-restore` |

What the answers mean:

- `container-inspect` prints the state, a slash, then the labels. Ours contain
  `app.sartor.starter:1`. A non-zero exit means there is no such container; the engine was just seen
  to work.
- `key-check` exits 0 with a key, 1 without. 125 and above is the engine failing, not an answer.
- `helper-rm` clears a helper that an earlier, interrupted run left. Its exit code is ignored: some
  engines fail when there is nothing to remove.
- `restore` exits 3 when the file is no backup, before anything was changed, and 4 when unpacking failed.
- `restore-create` runs as the container's own root so that it can read the copied file whatever its
  permissions, and put back each file's owner.

## Messages and exit codes

These exact words, in both starters. All plain ASCII: Windows PowerShell 5.1 reads a script without
a byte-order mark in the computer's old code page. A starter's own file is ASCII for the same reason.
`{detail}` is the engine's own last line, leaving out one that only points at `--help` and the ones with which
`tar` only says that it stops. `{engine}` is `Podman`
or `Docker`. For an image of ours, `{old}` and `{new}` are its version, and for any other its name. A dash
means the starter goes on. Anything unforeseen exits 1, and a wrong command exits 2 after the `help` text.

| Id | Exit | Words |
|---|---|---|
| `floor` | 10 | `Sartor needs {floor} or newer. This computer has {found}.` |
| `engine-ask` | - | `Sartor runs inside Podman, a free program that is not on this computer yet. Get it now? (y/n)` |
| `engine-none` | 11 | `Sartor cannot run without Podman. Start this again when you want to install it.` |
| `engine-page` | 11 | `The Podman download page is open in your browser. Download {asset}, install it, close this window, then start Sartor again.` |
| `engine-page-other` | 11 | `The Podman install page is open in your browser. Install Podman for your system, close this window, then start Sartor again.` |
| `engine-old` | 11 | `Podman no longer makes a version for {found}, so Sartor cannot install it here. If you already have Podman or Docker, start it and try again.` |
| `engine-failed` | 11 | `Podman did not install: {detail}` |
| `engine-down` | 12 | `{engine} is installed but does not answer: {detail}` |
| `machine-new` | - | `Setting up Podman for the first time. This downloads a few files and can take several minutes.` |
| `machine-up` | - | `Starting Podman.` |
| `wsl-ask` | - | `Podman could not finish its setup. Windows may be missing a part called WSL. Install it now? Windows will ask for an administrator. (y/n)` |
| `wsl-restart` | 13 | `Restart Windows when the WSL setup has finished, then start Sartor again.` |
| `foreign` | 14 | `Another container named sartor is already here, and this starter did not make it. Rename or remove it, then start Sartor again.` |
| `image-get` | - | `Downloading Sartor {version}. This can take several minutes.` |
| `image-failed` | 15 | `Sartor could not be downloaded: {detail}` |
| `image-missing` | 15 | `The image {image} is not on this computer.` |
| `volume-failed` | 16 | `The place for your data could not be made: {detail}` |
| `key-ask` | - | `Paste your Anthropic API key and press Enter. It stays hidden. Press Enter alone to try Sartor without one.` |
| `key-bad` | 17 | `That does not look like an API key. It is one line with no spaces.` |
| `key-failed` | 17 | `The key could not be saved: {detail}` |
| `key-saved` | - | `The key is saved on this computer, with your Sartor data.` |
| `demo` | - | `Demo mode: the AI answers are examples, and nothing is sent. To use a real key, choose key.` |
| `port-moved` | - | `Port {old} is in use by another program, so Sartor uses {port}.` |
| `port-none` | 18 | `No free port was found between {first} and {last}.` |
| `starting` | - | `Starting Sartor.` |
| `start-failed` | 19 | `Sartor did not start: {detail}` |
| `start-slow` | 19 | `Sartor started but did not answer within {seconds} seconds.` |
| `running` | - | `Sartor is already running at http://localhost:{port}` |
| `ready` | - | `Sartor is ready at http://localhost:{port}` |
| `icon-failed` | - | `The Sartor icon could not be made: {detail}` |
| `menu-ask` | - | `Type {commands}, or press Enter alone to close this window. Closing it does not stop Sartor.` |
| `stopped` | - | `Sartor is stopped. Your data is kept.` |
| `not-running` | - | `Sartor is not running.` |
| `update-ask` | - | `Sartor will change from {old} to {new}. Your data is backed up first. Go on? (y/n)` |
| `update-no` | 20 | `Nothing was changed. The earlier Sartor is not on this computer, so it was not started.` |
| `backup-start` | - | `Making a backup. Sartor stops for a moment.` |
| `backup-done` | - | `Your backup is {path}. It holds your resume data but not your API key. If this folder is copied to a cloud service, the backup is too.` |
| `backup-failed` | 21 | `The backup was not made: {detail}` |
| `backup-nothing` | 21 | `There is no Sartor data on this computer to back up.` |
| `restore-ask` | - | `This replaces all Sartor data on this computer with the backup. A backup of what is here now is made first. Type yes to go on.` |
| `restore-no` | 22 | `Nothing was changed.` |
| `restore-missing` | 22 | `There is no file {path}` |
| `restore-bad` | 22 | `The backup could not be restored: {detail}` |
| `restore-half` | 22 | `The restore stopped partway, so your data here may not be complete: {detail}. Run restore again, with this backup or another: {path}` |
| `restore-done` | - | `Your data is restored.` |
| `restore-key` | - | `A backup never holds your API key, so please enter it again.` |

`key-bad` exits only after the third try. On `start-failed` and `start-slow`, print `logs` as well.

## Settings for tests

A starter reads these from the environment. They exist for the tests, are not documented for users,
and change no rule above.

| Variable | Effect |
|---|---|
| `SARTOR_STARTER_ENGINE` | the engine program to use, with no search; `none` means none is found, until a package manager has run |
| `SARTOR_STARTER_SYSTEM` | the system and version to report, such as `macos-arm64 12.7`, `windows-amd64 10.0.19045`, `ubuntu-amd64 24.04` |
| `SARTOR_STARTER_HOME` | the settings folder |
| `SARTOR_STARTER_DOCUMENTS` | the Documents folder |
| `SARTOR_STARTER_DESKTOP` | the folder the icon goes in, and the only one |
| `SARTOR_STARTER_OPEN` | a file: each page that would be opened, and each command that would be run as administrator, is added to it as a line, and nothing is opened or run |
| `SARTOR_STARTER_WAIT` | the seconds to wait in step 11 |

The macOS and Linux starter asks the app whether it is ready with `curl`, or with `wget` where there is
no `curl`. With neither it says so and exits 1.

When standard input is not a terminal, every answer, the key included, is read from it, one line
each. The end of the input counts as an empty answer.

**The stand-in engine** is [`tests/starters/engine.py`](../../tests/starters/engine.py), and
[`tests/starters/harness.py`](../../tests/starters/harness.py) sets it up. It accepts the calls
above and no others, records each, can be told to fail at any step, keeps a real folder as the
volume, runs the real `save_key.py`, and answers `/healthz` on the published port. It proves what a
starter asks for, not what an engine does with it.
