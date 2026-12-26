# Installing Sartor

> **Purpose:** how to install Sartor on Windows, macOS or Linux, start it, and look after it
> (stop, back up, restore, update), up to a first generated résumé.
> **Audience:** `user` — humans installing Sartor for the first time.
> **Authoritative for:** the pasted-line install and what it asks for, the source install, what
> gets downloaded and why, API-key setup, troubleshooting.
> Sibling docs:
> [`README.md`](../../README.md) (overview),
> [`docs/user/walkthrough.md`](walkthrough.md) (screen-by-screen guide + flow diagrams),
> [`SECURITY.md`](../../SECURITY.md) (what stays on your machine),
> [`docs/dev/architecture.md`](../dev/architecture.md) (developer view).
> **Type:** how-to

> **Not published yet (2026-12-25).** The [pasted line](#install-with-one-pasted-line) is how
> Sartor will be installed, but there is no release to download, so today the line ends in a
> "404" or "Not Found" error and changes nothing. What works today is the
> [source install](#install-from-source), which needs Python and `git`.

---

## What you need

| | |
|---|---|
| **Windows** | Windows 11. Windows 10 22H2 (build 19045) is accepted only with Podman or Docker already on it, because Podman no longer makes a version for it. Nobody has tried that yet |
| **macOS** | macOS 14 or newer, on a Mac with Apple silicon. An Intel Mac with macOS 14 or newer is accepted only with Podman or Docker already on it, for the same reason. Nobody has tried that yet |
| **Linux** | any system that Podman or Docker runs on, with `curl` |
| **Memory** | no minimum is stated, because none has been measured |
| **Disk space** | about 2.7 GB for Sartor (measured with Docker on Linux), plus Podman and your own data |
| **A browser** | Chrome, Edge, Firefox or Safari. Sartor runs on your computer and you use it in the browser |
| **An Anthropic API key** | optional at first. An API (application programming interface) key is the credential that lets Sartor call Claude. Get one at [console.anthropic.com](https://console.anthropic.com/), or start in [demo mode](#try-it-without-an-api-key-demo-mode) without one |

**The rule for systems:** Sartor supports a system while its maker still ships security updates for
it and a supported Podman or Docker still runs on it. To see which Windows you have, press the
Windows key, type `winver`, and press Enter; on a Mac, choose **About This Mac** in the Apple menu.

This table is for the pasted line. The [source install](#install-from-source) has its own needs.

### What an application costs

Sartor itself is free; the AI calls are billed to your Anthropic account. **About US$0.25
and about two minutes of total AI processing time per application**, summed across every
AI call the application makes. That is the median of 13 real applications, all from one person's use before the first
public release, so treat it as a rough guide rather than a promise. A larger corpus or
job description costs more, and you can check your own numbers in the diagnostics console
(`http://localhost:5000/_dashboard`). The measurement and its caveats are in
[`docs/dev/perf/PERFORMANCE_HISTORY.md`](../dev/perf/PERFORMANCE_HISTORY.md).

Two things cost nothing: [demo mode](#try-it-without-an-api-key-demo-mode), and every step
that doesn't use AI (choosing a template, generating from a saved composition,
downloading).

**Sartor has no built-in spending limit.** To cap what you can spend, set a limit in
[Anthropic's usage limits](https://console.anthropic.com/settings/limits).

---

## Install with one pasted line

*Not published yet: see the note at the top.*

1. **Open a window for commands.**
   - **Windows:** press the Windows key, type `PowerShell`, and press Enter.
   - **macOS:** press `Cmd + Space`, type `Terminal`, and press Enter.
   - **Linux:** open your system's terminal.

2. **Copy the line for your system, paste it into the window, and press Enter.**

   Windows:

   ```powershell
   $f = "$env:TEMP\sartor-windows.ps1"; Invoke-WebRequest -UseBasicParsing "https://github.com/take-tempo-public/sartor/releases/download/v1.0.9/sartor-windows.ps1" -OutFile $f; if ($?) { powershell -NoProfile -ExecutionPolicy Bypass -File $f }
   ```

   macOS and Linux:

   ```bash
   f=$(mktemp) && curl -fsSL -o "$f" "https://github.com/take-tempo-public/sartor/releases/download/v1.0.9/sartor-unix.sh" && sh "$f"
   ```

3. **Answer its questions.** It asks before it gets Podman, and it asks for your API key.
   Both are explained below.

4. **Sartor opens in your browser**, and a Sartor icon is on your desktop. From now on, use
   [the icon](#every-day-after-that). Then see the
   [first-run walkthrough](#first-run-walkthrough).

The line downloads a small script, the **starter**, to a file and runs it. You can read it
first: both starters are in [`starters/`](../../starters/), and
[what each one does](../dev/starters.md), step by step, is written down too.

If the starter stops before Sartor has opened, fix what it names and **paste the same line
again** in a new window. The icon is made last, so until it is there, "start Sartor again"
means the line. The starter looks at what is already done and goes on from there.

### Podman, the first time

Sartor runs inside a **container**: a closed box that holds the app and everything it needs.
A free program, Podman, runs the box. If you already have Podman or Docker, the starter uses
it and skips this step. If not, it asks once whether to get Podman:

- **Windows and macOS:** it opens Podman's download page and names the file to choose. Install
  that file, close the window, open a new one, and paste the line again. The starter then
  sets Podman up, which downloads more files and can take several minutes.
- **Windows** may also be missing a part called WSL (Windows Subsystem for Linux), which
  Podman needs. The starter offers to install it. Windows asks for an administrator, and you
  restart the computer afterwards.
- **Linux:** on Debian, Ubuntu, Linux Mint, Fedora, CentOS Stream, Arch, Manjaro, Alpine and
  openSUSE, it shows the command of your system's own package manager and runs it, which asks
  for your password. On any other system it opens Podman's install page.

Podman alone is enough. Podman Desktop is a different program: on one Mac, installing it did not
bring the `podman` command that the starter looks for.

### Your API key

The starter asks for the key once. **Nothing shows while you paste it**; press Enter when you
have. The key is stored with your Sartor data on this computer, and never in the command
history or in the starter's settings. The starter does not check it with Anthropic, so a wrong key
shows at the first AI step.

Press Enter alone to start in [demo mode](#try-it-without-an-api-key-demo-mode). To enter or
change a key later, use the `key` command below.

### Every day after that

Open the **Sartor icon** on your desktop. On Linux it is also in the menu of programs. It starts
Sartor if it is not running, opens your browser, and leaves a small window open for the
commands below.

Closing that window, or the browser tab, does not stop Sartor. To stop it, type `stop` in the
window, or choose **Settings → Quit Sartor** in the app.

### The commands

Type one of these in the icon's window and press Enter.

| Command | What it does |
|---|---|
| `stop` | stops Sartor and keeps everything |
| `key` | asks for an API key and saves it in place of any earlier one; ends demo mode |
| `backup` | saves a copy of your data in your Documents folder |
| `restore <file>` | puts a backup back |
| `update` | makes a backup, then starts this version of Sartor anew |
| `help` | lists the commands |

### Backups, and moving to another computer

`backup` stops Sartor for a moment and writes one file, with the date and time in its name, to
the `Sartor backups` folder in your Documents. It holds your résumé data, your documents and your
settings, but **not your API key**. If your Documents folder is copied to a cloud service such as
OneDrive or iCloud, the backup is too.

To put one back, type `restore`, a space, and the file's name. The backup **replaces all Sartor
data on this computer**, so the starter first makes a backup of what is there, and goes on only
if you type the whole word `yes`. It then asks for your API key again. Restore only a file that
you made yourself.

To move to another computer, copy the file there, install Sartor with the pasted line, and
restore the file.

To get a single résumé out, download it in the browser as from any web page. No backup is needed.

### Updating

Sartor does not look for new versions. To update, copy the line from the newer release's version
of this page and paste it. The starter asks before it changes anything, and makes a backup first.

To go back, use the earlier version's line, then `restore` the backup from before the update. The
backup matters: an older Sartor may not open data that a newer one has used.

### What the window may say

| Message | What to do |
|---|---|
| `Sartor needs macOS 14 or newer. This computer has macOS 13.7.8.` | Update the system, or try the [source install](#install-from-source) |
| `The Podman download page is open in your browser. Download podman-installer-windows-amd64.msi, install it, close this window, then start Sartor again.` | As it says; "start Sartor again" means pasting the line in a new window |
| `Podman no longer makes a version for Windows 10, so Sartor cannot install it here. If you already have Podman or Docker, start it and try again.` | Without either, use the [source install](#install-from-source) |
| `Restart Windows when the WSL setup has finished, then start Sartor again.` | Restart, then paste the line again |
| `Podman is installed but does not answer: (the reason)` | Start Podman, or restart the computer, and try again. The words at the end are Podman's own |
| `Another container named sartor is already here, and this starter did not make it. Rename or remove it, then start Sartor again.` | You, or someone, ran Sartor [by hand](#run-the-container-by-hand). The starter leaves that container alone |
| `Sartor could not be downloaded: (the reason)` | Check the internet connection and try again |
| `That does not look like an API key. It is one line with no spaces.` | Copy the key again. You have three tries |
| `Port 5000 is in use by another program, so Sartor uses 5001.` | Nothing. Your browser opens at the right address, and the starter remembers it |
| `Sartor started but did not answer within 120 seconds.` | Start it again. The lines printed under the message help if you report the problem |
| `The restore stopped partway, so your data here may not be complete: (the reason). Run restore again, with this backup or another: (the file)` | Do that before you use Sartor again |

### What has not been tried yet

Stated so that you know what you are relying on:

- **The pasted line has not downloaded a real release**, because there is none. It has fetched
  and run a file from a test server. Windows and macOS block some downloaded programs; that a
  pasted line avoids this is expected, not seen.
- **No starter has run with a real Podman or Docker.** Their tests pass on Windows, macOS and
  Linux with a stand-in that records what the starter asks for.
- **Getting Podman through the starter** has not been tried on any system: not the download page,
  not the Linux commands, not the Windows part (WSL).
- **Windows 10 and Intel Macs**, with an engine that was already there, have not been tried.
- **Backup, restore and update** have not run in a real container.
- **The container itself** has been built and run: by CI (continuous integration, the project's
  automatic checks) with Docker on Linux, where it started, made a PDF and kept its data when the
  container was replaced, and by hand with Podman on Windows in October 2026. The version for
  Apple silicon and other ARM computers has never been built.
- **There is no uninstall command.**

---

## Install from source

This works today. It is meant for people who are at home with a terminal: you need
**Python 3.11 or newer** (`python --version`, or `python3 --version` on macOS and Linux) and
[`git`](https://git-scm.com/downloads).

Jump to your platform: [Windows](#windows) · [macOS](#macos) · [Linux](#linux).

### Check your machine first: `sartor --doctor`

Once the code is installed, one command tells you what will work here: Python version, operating
system, whether a key is found, whether PDF output can render, whether the assistant's semantic
search is built:

```bash
sartor --doctor
```

It downloads nothing, changes nothing, and takes about a hundredth of a second.
Run it before `sartor --setup` if you want to know what you are in for. It exits
non-zero only when Python itself is below the floor; everything else it reports
is an optional feature, and Sartor runs without any of them.

**PDF output needs macOS 13 or newer, and about 150 MB of disk space for Chromium** (see
[what gets downloaded](#what-gets-downloaded--why)). Current Playwright releases ship no Chromium build
for macOS 12, so PDF output is unavailable there. Sartor still runs: DOCX, Markdown and the live
in-browser preview need no Chromium, and the app turns the PDF option off when it cannot make one.
No other floor has been measured for a source install.

**A note on `pip install --user` (macOS).** Console scripts installed that way
land in a directory that is not on the default macOS `PATH`, so `sartor` will
not be found even though the install succeeded. Either use a virtualenv, or
invoke it as `python3 -m app` / `python3 app.py` from the repo.

### Windows

1. **Install Python** from [python.org](https://www.python.org/downloads/).
   During install, check **"Add Python to PATH"**.

2. **Open a terminal** — press `Win + R`, type `cmd`, press Enter.
   (PowerShell users: open Windows Terminal or press `Win + X → Terminal`.
   All commands below work in both; see the API-key step for the
   PowerShell equivalent of `set`.)

3. **Clone the repo and navigate into it:**
   ```cmd
   git clone https://github.com/take-tempo-public/sartor
   cd sartor
   ```

4. **Install dependencies:**
   ```cmd
   pip install -e .
   ```
   If `pip` is not found (common with Windows Store Python), use:
   ```cmd
   python -m pip install -e .
   ```

5. **Optional — one-time setup for PDF output + the assistant's semantic
   search** (idempotent; safe to re-run; skip it if you only need
   DOCX/Markdown output and the in-browser preview — you can run this later):
   ```cmd
   sartor --setup
   ```
   This installs the Chromium binary (~150 MB, PDF output) and builds the
   doc-grounded assistant's semantic-recall index (~30 MB model, one-time).
   Without it: PDF export needs Chromium first, and the assistant falls back
   to its lexical/wiki search tiers until the index is built.

6. **Set your API key.**

   - **Recommended — let `--setup` prompt you** (step 5 above already did this
     if you ran it). It reads the key without echoing and writes `.api_key`
     itself, so the key never lands in your command history:
     ```cmd
     sartor --setup
     ```
   - **Environment variable** — convenient, but this line goes into your shell
     history in plaintext:
     ```cmd
     set ANTHROPIC_API_KEY=your-key-here
     ```
     PowerShell equivalent:
     ```powershell
     $env:ANTHROPIC_API_KEY = "your-key-here"
     ```
     Permanent (both shells): `Win + R` → `sysdm.cpl` → Advanced →
     Environment Variables → New under "User variables".
   - **Key file:** create a file named `.api_key` in the repo
     root (or in the folder `SARTOR_HOME` names, if you set it)
     containing only your key.

7. **Run the app:**
   ```cmd
   python app.py
   ```

8. **Open your browser** and visit `http://localhost:5000`.

### macOS

1. **Install Python** (if not already):
   ```bash
   brew install python
   ```
   Or download from [python.org](https://www.python.org/downloads/).

2. **Open Terminal** — `Cmd + Space`, type `Terminal`, Enter.

3. **Clone and enter the repo:**
   ```bash
   git clone https://github.com/take-tempo-public/sartor ~/sartor
   cd ~/sartor
   ```

4. **Install dependencies:**
   ```bash
   pip3 install -e .
   ```

5. **Optional — one-time setup for PDF output + the assistant's semantic
   search** (idempotent; safe to re-run; skip if you only need DOCX/Markdown
   output and the in-browser preview):
   ```bash
   sartor --setup
   ```
   This installs the Chromium binary (~150 MB, PDF output) and builds the
   doc-grounded assistant's semantic-recall index (~30 MB model, one-time).
   Without it: PDF export needs Chromium first, and the assistant falls back
   to its lexical/wiki search tiers until the index is built.

6. **Set your API key.**

   **Recommended** — `sartor --setup` (step 5) prompts for it without echoing
   and writes `.api_key` with owner-only permissions. Nothing reaches your
   history. If you skipped step 5, run it now:
   ```bash
   sartor --setup
   ```

   The alternatives below both put the key in `~/.zsh_history` in plaintext —
   see [API key](#api-key-keep-it-out-of-your-shell-history):
   ```bash
   export ANTHROPIC_API_KEY=your-key-here     # also add to ~/.zshrc to persist
   echo "your-key-here" > .api_key            # same exposure, via the echo line
   ```

7. **Run the app:**
   ```bash
   python3 app.py
   ```

8. **Open your browser** to `http://localhost:5000`.

### Linux

1. **Install Python** (most distros include it; verify):
   ```bash
   python3 --version
   ```
   If missing:
   ```bash
   # Ubuntu / Debian
   sudo apt install python3 python3-pip
   # Fedora / RHEL
   sudo dnf install python3 python3-pip
   # Arch
   sudo pacman -S python python-pip
   ```

2. **Clone and enter the repo:**
   ```bash
   git clone https://github.com/take-tempo-public/sartor ~/sartor
   cd ~/sartor
   ```

3. **Install dependencies:**
   ```bash
   pip3 install -e .
   ```

4. **Optional — one-time setup for PDF output + the assistant's semantic
   search** (idempotent; safe to re-run; skip if you only need DOCX/Markdown
   output and the in-browser preview):
   ```bash
   sartor --setup
   ```
   This installs the Chromium binary (~150 MB, PDF output) and builds the
   doc-grounded assistant's semantic-recall index (~30 MB model, one-time).
   Without it: PDF export needs Chromium first, and the assistant falls back
   to its lexical/wiki search tiers until the index is built.

   On some distros Playwright also needs system libraries. If the Chromium
   install step warns about missing deps, follow its on-screen instructions
   (usually one `apt install` line). On Ubuntu 22.04+ the canonical fallback
   is:
   ```bash
   sudo apt install libnss3 libatk1.0-0 libatk-bridge2.0-0 \
                    libxkbcommon0 libxcomposite1 libxdamage1 \
                    libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 \
                    libcairo2 libasound2
   ```

5. **Set your API key.**

   **Recommended** — `sartor --setup` (step 4) prompts without echoing and
   writes `.api_key` itself. The environment-variable form below is written to
   your shell history in plaintext:
   ```bash
   export ANTHROPIC_API_KEY=your-key-here
   ```
   Permanent: add to `~/.bashrc` or `~/.zshrc`.

6. **Run the app:**
   ```bash
   python3 app.py
   ```

7. **Open your browser** to `http://localhost:5000`.

### First-run setup (`sartor --setup`)

Run the one-time bootstrap instead of the manual
Chromium step:

```bash
sartor --setup   # prompts for your API key, installs Chromium, builds the recall index
```

It does three things, in this order:

1. **Asks for your API key without echoing it**, if no key is already found, and
   writes `.api_key` itself with owner-only permissions. This is the recommended
   way to supply the key — see [API key](#api-key-keep-it-out-of-your-shell-history)
   below for why. It runs first so that a keyless install finds out immediately
   rather than after ~180 MB of downloads. Press Enter to skip.
2. Installs the Chromium binary for PDF output (~150 MB, one-time).
3. Builds the assistant's semantic-recall index (~30 MB model, one-time).

It is idempotent (safe to re-run) and prints what it's doing. If a step fails it
says **which feature** is degraded and which still works, and Sartor runs either
way. It never re-prompts for a key you already have, and it never prompts at all
when stdin is not a terminal (a container build or CI step), so it cannot hang.

`sartor --doctor` reports the same capabilities without changing anything.
`sartor --host` / `--port` override the bind address; `sartor --no-browser`
skips the auto-open; `sartor --idle-timeout MINUTES` stops Sartor after that
long with no page open (see the next section).

### Starting again, and stopping Sartor

Starting `sartor` a second time does not start a second copy. If Sartor already
answers on the port, the second launch opens your browser on the copy that is
running (unless you opted out of the auto-open) and exits. If a different
program is using the port, `sartor` says so, names the port, and exits without
starting; start it on another port with `sartor --port 5001`.

To stop Sartor, choose **Settings → Quit Sartor** and confirm. Closing the
browser tab on its own leaves Sartor running: a page refresh or a second tab
closes a tab too, and stopping the server on each of those would lose your
place. Pressing `Ctrl+C` in the terminal that started Sartor also stops it.

To have Sartor stop by itself once no page is open, start it with
`sartor --idle-timeout 30` (minutes; the smallest value is 5). It is off by
default. An open page counts as in use, so the timer starts when the last tab
closes. The timer does not run out while a request, including a generation that
is still running, is being answered.

Closing a tab, or quitting, with text you typed and have not saved asks you to
confirm first. The prompt appears only in that case.

### API key: keep it out of your shell history

Every obvious way to supply the key writes it into your shell history in
plaintext — `export ANTHROPIC_API_KEY=…`, `docker run -e ANTHROPIC_API_KEY=…`,
and `echo … > .api_key` alike. History files persist, sync, and get backed up.

**Prefer `sartor --setup`**: it reads the key without echoing and writes
`.api_key` with owner-only permissions, so the key never appears in a command
line at all.

If you have already typed a key into a shell and want it gone, note the ordering
trap: closing the terminal re-flushes the in-memory history over the file you
just cleaned, so **`unset HISTFILE` first**, then edit the history file, then
close the terminal. If the key reached a machine you do not control, rotate it
in the [Anthropic Console](https://console.anthropic.com/) — scrubbing history
is damage control, not a fix.

### Local development: headless / container / CI runs (F-18)

The bare `sartor` / `python app.py` happy path is tuned for a local desktop:
it auto-opens your browser and runs with Flask's debug reloader on (verbose
error pages, live-reload). Two env vars turn each off explicitly:

| Var | Effect when `1` |
|---|---|
| `SARTOR_NO_BROWSER` | skip the auto-open (same as `sartor --no-browser`) |
| `FLASK_DEBUG=0` | disable the reloader + verbose error pages |

**You usually don't need to set these by hand.** If neither is set, `sartor`
auto-detects a CI runner (the `CI` env var most CI providers set) or a
container (`/.dockerenv`) and defaults both off in that case — a bare
`python app.py` in a CI smoke step, devcontainer, or Codespace no longer hangs
on a browser open or prints a debug traceback by surprise. Setting either var
explicitly always wins over the auto-detection. The shipped `Dockerfile`
already sets both explicitly, so this only
matters for an ad-hoc run outside that image.

---

## Run the container by hand

*Not published yet: the pull fails until there is a release.*

For people who run containers already. The [pasted line](#install-with-one-pasted-line) does all of
this for you. Use one or the other: the starter does not touch a container it did not make, and
it uses the names `sartor` and `sartor-data`, so the names here are different.

```bash
podman run --name my-sartor -p 127.0.0.1:5000:5000 \
  -e ANTHROPIC_API_KEY=your-key-here \
  -v my-sartor-data:/data \
  ghcr.io/take-tempo-public/sartor:VERSION
```

(`docker run` is identical: substitute the command name.) Then open `http://localhost:5000`.

- **Put an exact version in place of `VERSION`**, such as the one in the pasted line without its
  `v`. A pre-release gets no `latest` tag, so the image's name alone finds nothing until there is
  a final release.
- **The key in this command stays in your shell history**: see
  [below](#api-key-keep-it-out-of-your-shell-history).
- **Keep `127.0.0.1:` in the port setting.** It keeps Sartor reachable from your computer only. The app
  has no login.
- **Name the container and the volume.** All your data is under `/data`. Without `-v` the engine
  gives each new container its own unnamed volume, so a second `run` starts empty.
- **Mount nothing under `/app`.** That is the program, and a mount there hides parts of it.
- **Later, start the same container again**: `podman start -a my-sartor`. To update, remove the container
  and run the newer image on the same volume.

To have the generated files in a folder of yours, add `-v "$PWD/output:/data/output"`. A mount
inside a mount is a standard feature of both engines, but it has not been run here. Under
rootless Podman a folder of yours may not be writable by the container's user (10001) without
`--userns=keep-id:uid=10001,gid=10001`; that is reasoned from the image, not observed.

---

## Try it without an API key (demo mode)

In demo mode every AI step returns a canned, deterministic response instead of calling
the API, so you can walk the full analyze → compose → generate flow with zero spend
before deciding to get a key.

**With the pasted line:** press Enter alone when it asks for the key. The starter remembers
the choice. To leave demo mode, type `key` in the icon's window.

**With a source install:** set `SARTOR_DEMO=1`:

```bash
SARTOR_DEMO=1 sartor                       # macOS / Linux
```

```powershell
$env:SARTOR_DEMO = "1"; sartor             # Windows PowerShell
```

What to expect:

- A persistent banner — "Demo mode — canned AI responses, no API calls" — at
  the top of every page while the flag is set.
- The canned outputs tell one coherent story (an SRE candidate against an SRE
  job posting, adapted from the project's synthetic eval fixtures); they are
  **not** tailored to what you paste in.
- No telemetry: demo runs never write to `logs/llm_calls.jsonl`, so the
  diagnostics dashboard's cost/latency numbers stay real.
- Demo mode never turns on by itself: in a source install, a missing key without the
  flag still produces the normal explicit error at the first AI call. And if a real key
  *is* present alongside the flag, demo still wins: nothing spends.

With a source install, unset the variable and restart to switch back to real AI calls.

---

<a name="what-gets-downloaded"></a>
## What gets downloaded & why

### With the pasted line

| What | From | When |
|---|---|---|
| The starter, one small script | GitHub (`github.com`) | when you paste the line |
| Podman, if you have neither it nor Docker | on Windows and macOS its download page on `github.com`, in your browser; on Linux your system's own package sources | once, if you say yes |
| Windows only: WSL, if it is missing | Microsoft, through Windows' own `wsl --install` | once, if you say yes |
| Windows and macOS: the small Linux system that Podman runs containers in | `quay.io`, by Podman | once |
| Sartor itself, about 2.7 GB on disk | GitHub's container registry (`ghcr.io`) | once for each version |

PDF output and the assistant's search are inside that last download, so there is nothing
more to set up. None of these downloads sends your résumé data or your API key.

### With a source install

A plain `pip install -e .` pulls the ordinary Python packages (Flask, the
Anthropic SDK, Pydantic, SQLAlchemy, …). A few things are fetched *outside*
pip — here's each one, what it's for, and where it lives.

**To run the app you need nothing heavy beyond pip** — just Python, the repo
clone, a modern browser, and your Anthropic API key. DOCX output, Markdown output, and the
live in-browser preview are all Chromium-free (the preview paginates in your own
browser).

**The one sizeable non-pip download is for PDF output: the Chromium browser
binary** (~150 MB, one-time, via `python -m playwright install chromium`). It
renders PDF files (the in-browser preview shares the same HTML/CSS template but
renders browser-side, so the PDF matches the preview). It lives in your OS user
cache (`%LOCALAPPDATA%\ms-playwright` on Windows, `~/.cache/ms-playwright` on
Linux, `~/Library/Caches/ms-playwright` on macOS) — **outside the repo**, never
committed. On Linux, Chromium may also need a few system libraries (`libnss3`,
`libatk1.0-0`, …); the Playwright installer tells you if any are missing. If you
never export PDF, you can skip it.

**Optional — the quality / grounding eval stack (most users never need this).**
Sartor ships an offline *eval harness* that grades whether the AI invented
anything. Turning on its grounding scorers downloads **~3.2 GB** of model
weights (a small NLI model plus a larger fact-checking model) on first use,
cached permanently after. This is a **developer / power-user** feature — it
runs only in the eval harness, **never** in the app you launch with
`python app.py`, and end users don't need it. If you do want to run it, the
exact steps (the hardware-specific `torch` install, the `[eval-grounding]`
extras, sizes, and licensing) live in
[`CONTRIBUTING.md` → "Grounding signal scorers"](../../CONTRIBUTING.md#grounding-signal-scorers-optional-dev-only).

---

## First-run walkthrough

By the end of these eight steps you'll have your first tailored
résumé, ready to download. Total time: about 5
minutes of your own time plus the AI's processing time. Cost: see
[What an application costs](#what-an-application-costs).

After the app is running:

1. **Select or create a user** in the top-right user picker.
   Each user has their own corpus, settings, and output history.

   ![The user picker dropdown in the top-right corner. Each user has their own corpus, settings, and output history.](../screenshots/install_setup_user-picker.png)

2. **Open the Career corpus tab** and click **+ Import résumé** to
   upload your existing résumé (`.docx`, `.pdf` or `.md`). One short
   AI call splits it into roles and bullets in your corpus.
3. **Click the Tailor tab.**
4. Follow the six-step wizard:
   1. **Job description** — paste the job description and click
      **Analyze**.
   2. **Clarify** *(optional)* — answer a few AI questions that
      surface real experience your résumé doesn't mention yet.
   3. **Compose** — review the AI's proposed bullets and summary; pin,
      exclude or add bullets, then **Save and continue to Template →**.
   4. **Template** — choose a layout; preview updates live.
   5. **Generate** — produce the résumé in DOCX, PDF, or Markdown.
   6. **Download** — review, refine, and download.
5. *(Optional)* Generate a cover letter against the finalized
   résumé using the **+ Generate cover letter** button.

For the full screen-by-screen guide — including user-flow and
information-flow diagrams, which steps use AI, and the two human
review gates — read
[`docs/user/walkthrough.md`](walkthrough.md) next.

---

## Troubleshooting

For what the starter itself says, see
[What the window may say](#what-the-window-may-say).

**"I just shipped a UI change but the browser still shows the
old version."**
The app sends `Cache-Control: no-cache` on the HTML shell and
`max-age=0` on `/static/*`, so this shouldn't happen in normal
use. If it does: clear the browser cache for `localhost:5000`
(DevTools → Network → "Disable cache" while DevTools is open,
then reload). One-time fix.

**"Generation fails with 'AI generation response was malformed
after retry.'"**
Rare. The LLM (large language model) occasionally emits raw control characters in its
JSON response — the parser tolerates the common case, but new
failure modes occasionally surface. If you hit this on current
`main`, file an issue with the `detail:` field attached.

**Anthropic API error mid-call (4xx, 5xx, or network drop during a 30–60s analyze or generate call).**
You'll see an error toast in the UI. Your `context_set` for that
iteration is already saved on disk, so nothing is lost — just
click the step's main action button again to retry. Common causes:
network blip (retry), rate-limit hit (wait a minute), invalid API
key (re-check `.api_key` or `$ANTHROPIC_API_KEY`), or your
Anthropic billing cap being exceeded (raise it in the
[Anthropic Console](https://console.anthropic.com/settings/limits)).
The `logs/llm_calls.jsonl` file records every attempt with its
status (and, for a failed call, the error type and message), so you can see
exactly which call failed.

**"Chromium not found" when trying to generate PDF, or the PDF button is greyed out.**
Run `sartor --doctor` first — it says whether Chromium is actually installed and
stops the guessing. The binary lives in your OS user cache, not the repo, so a
fresh clone needs the install step: `sartor --setup`, or
`python -m playwright install chromium`.

**On macOS 12 that command cannot succeed** — current Playwright releases ship no
Chromium build for it — so PDF output is unavailable there no matter how many
times you re-run the install. Sartor disables the PDF option rather than offering
one it cannot produce; use DOCX or Markdown, or the live in-browser preview,
which need no Chromium and match the PDF layout.

**"API key not picked up."**
With the pasted line, type `key` in the icon's window and enter it again. For a source
install:
`sartor --doctor` reports whether a key is found and from where (it never prints
the key itself). If it says the key is missing, `sartor --setup` will prompt for
one without echoing it. To check by hand, confirm one of:
- `echo $ANTHROPIC_API_KEY` (or `echo %ANTHROPIC_API_KEY%` on
  Windows) shows your key in the same shell where you launched
  `python app.py`.
- `.api_key` exists in your data root (the repo root for a source install, the
  folder `SARTOR_HOME` names, or `/data` in the container) and contains only
  the key, no quotes, no trailing newline.

**Port 5000 already in use.**
The starter takes the next free port and tells you. For a source install:
`sartor` says `Port 5000 is in use by another program` and exits when something
that is not Sartor owns the port. (If it is Sartor, the second launch opens the
copy already running instead; see
[Starting again, and stopping Sartor](#starting-again-and-stopping-sartor).)
Start on another port with `sartor --port 5001`, or stop the other program. To
find it on Windows: `netstat -ano | findstr :5000` for the PID, then
`taskkill /PID <pid> /F`. On macOS/Linux: `lsof -i :5000`, then `kill <pid>`.
On macOS 12 and later, the system's AirPlay Receiver listens on `:5000`; turn it
off in System Settings or use another port.

**"My data is somewhere I can't find."**
See the "What gets saved on your machine" section in
[`README.md`](../../README.md). The short answer: `configs/`,
`resumes/`, `output/`, `db/resume.sqlite`, `logs/` — all under
your data root: the repo root for a source install, the folder `SARTOR_HOME`
names if you set it, and `/data` in the container. With the pasted line that is a storage
area that Podman or Docker manages, named `sartor-data`, not a folder you can open: use
`backup` in the icon's window for a copy of everything.

---

## Verifying a source install

`pytest` and `ruff` aren't part of the app itself — they're **dev-only**
tooling, so the plain install steps above don't pull them in. Install the
`[dev]` extra first:

```bash
pip install -e '.[dev]'
```

(Windows `cmd`: drop the quotes — `pip install -e .[dev]`. If `pip` isn't
found, use `python -m pip install -e .[dev]` / `python -m pip install -e
'.[dev]'` as in step 4 above.)

Then:

```bash
python -m pytest -q
```

Should report `1200+ passed`. Then:

```bash
python -m ruff check .
```

Should report `All checks passed!`.

If either fails on a fresh clone, check the Python version and
re-run `pip install -e '.[dev]'` (a partial install can leave
dependencies out of sync).
