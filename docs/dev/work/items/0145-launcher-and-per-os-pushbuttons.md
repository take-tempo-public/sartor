```toml
schema = 1
id = 145
kind = "item"
title = "One-line install: a starter per system that sets up and runs the Sartor container"
status = "open"
decision_owner = "agent"
branches = ["chore/release-v1.1.0"]
refs = ["app.py", "Dockerfile", ".github/workflows/release.yml", ".github/workflows/docker.yml", "docs/dev/work/items/0099-*.md", "docs/dev/work/items/0100-*.md"]
summary = "A pasted line fetches a starter: engine, image, data volume, key, icon, backup. No PyPI. Drafted as run K1."
```

**Owner decisions, 2026-08-16** (chat, sartor session `77c25381`). Until now they lived only in
the agent's memory note `project-launch-requirements-launcher-pushbutton`, which says the work
items were "owed on the next branch". A grep of `docs/dev/work/items/` on 2026-10-02 found none
filed. They are filed here on the owner's direction.

1. **Both distribution paths stay.**
   - The app wheel on PyPI (`release.yml`).
   - The GHCR container (`Dockerfile` + `docker.yml`).
   - The container is the encouraged default; the wheel is the dev / opt-out path.
2. **One thin stdlib launcher on PyPI,** with the verbs `doctor / install / up / down / status /
   logs / update / open` and two backends:
   - **`install --container`:** pull GHCR by tag/digest, using Podman or Docker.
     `-p 127.0.0.1:5000:5000 -v sartor-data:/data -e SARTOR_HOME=/data`.
   - **`install --native`:** a managed venv; pip the app wheel; run `--setup`.
   - **`up` opens the host browser.** The image sets `SARTOR_NO_BROWSER=1`, because
     `webbrowser.open` inside the container can't reach the host.
   - Add a `HEALTHCHECK` to the image.
   - Collapse install.md's five `-v` mounts to the single `SARTOR_HOME` root.
3. **Per-OS pushbutton wrappers for both paths:** `sartor.cmd` (Windows), `sartor.command` (mac),
   `sartor.sh` + `.desktop` (Linux).
   - Each is a thin "python present? → `pip install --user sartor` → `sartor up`" wrapper.
   - All the logic lives in the Python launcher.
   - On Windows, `doctor` says plainly that the container backend needs WSL2 plus Podman or
     Docker Desktop, and points at the native path as the fallback.
4. **Rejected: bundling a browser in the image.** Use the host browser via the port map.

**Depends on:**
- **Item 146** (health endpoint and single-instance check). `up`, `status` and `down` are built
  on it.
- **Item 3** (PyPI/GHCR publish) for the end-to-end path.

**Sequencing (owner, 2026-10-02):** part of the Open drawdown before the 1.1.0 alpha. The
owner's fresh-clone e2e test exercises it.

## Updates

### 2026-10-02 — filed on `chore/release-v1.1.0` (owner-directed)

### 2026-10-16 — taken up (owner pick); cut into three branches

Owner decisions, chat, 2026-10-15/16:

- **Keep 145 whole, in three sequential branches:**
  1. `feat/data-root` — every user-data writer honours `SARTOR_HOME`, plus the Dockerfile
     `SARTOR_HOME`/`VOLUME`/`HEALTHCHECK` and `install.md`'s single mount. Dossier:
     `docs/dev/blast-radius/data-root.md`.
  2. `feat/launcher` — the launcher and both backends.
  3. `feat/pushbuttons` — the per-OS wrappers.
- **Shape: one distribution, `sartor`, with a stdlib-only core.** The verbs import only the stdlib;
  the server is imported lazily; the heavy dependencies move to a `sartor[app]` extra that
  `install --native` puts in a managed venv. No second distribution name.
- **Why:** the launcher serves the two *published* paths (wheel, GHCR container), not the source
  clone. Nothing is published yet (item 3), so the end-to-end test waits on it; branch 1 does not.

Why branch 1 comes first: item 2's `-v sartor-data:/data -e SARTOR_HOME=/data` loses the SQLite DB,
the LLM log, `.api_key` and the onboarding CLI's paths today, because only `config._default_base_dir()`
reads `SARTOR_HOME` (enumeration in the dossier above).

**Branch 2 outline (not started; written down so it survives this session):**

- A stdlib-only `sartor_cli/` package: dispatch, state file, a `Runner` protocol for subprocesses,
  a lazy `serve`, a `doctor` reusing stdlib `preflight` and `instance`.
- Native backend: a managed venv with `sartor[app]==V`. Container backend: Podman, then Docker;
  `create -p 127.0.0.1:P:5000 -v sartor-data:/data -e SARTOR_HOME=/data`.
- Dependencies move to the `[app]` extra, with `dev` self-referencing it; the entry point becomes
  `sartor_cli.main:main`; bare `sartor` keeps serving in a clone. An AST stdlib-only boundary test;
  a two-phase `release.yml` smoke.
- **First commit is an instrument** (C-7): does a built wheel ship `alembic.ini` (H3) and
  `personas/cover_letter.html` (H4)? Both are hypotheses from reading code.
- **Owner questions at its start:** the C-2 wording (charter.md:98-100 names "the single-instance
  probe"; the launcher adds a loopback shutdown POST and a health read); the PEP 668 fallback for
  `pip install --user`; whether bare `sartor` with no runtime runs `up`; H2 (the image's recall index is not built: no
  `git` in the base image, observed); separate native/container data; whether `sartor` is free on PyPI.

**Branch 1 (`feat/data-root`) — what it did, and what it leaves open.** Evidence is in the dossier's
`## Observed` (O1–O13); this lists only the obligations.

- *Done and observed:* every user-data writer follows `SARTOR_HOME` through `sartor_home.py` (12 of 13
  probed sites ignored it before, 13 of 13 after); bundled personas resolve from the shipped directory
  (download: 404 before, 200 after, on the real app and in a built image); the cover-letter preview and
  `preview-edited` work under `SARTOR_HOME` and in the image; a derived-set test fails on an
  unclassified runtime file that anchors a path on itself, and another fails if `.dockerignore` drops a
  file directly under `personas/`.
- *Done and observed, the container* (a local build on **rootful** Podman 5.8.3, 2026-10-16, dossier
  O10–O13): `HEALTHCHECK` healthy after 34–35 s; a fresh named `/data` volume owned by uid 10001; data
  survives remove-and-recreate **and an image update** on the same volume; Chromium renders a PDF as that
  user; `podman stop` took 11.0 s and 11.2 s with the default signal against 1.3–1.7 s with SIGINT (now
  `STOPSIGNAL SIGINT`; exit code 0, and the instance file is released); a read-only root filesystem
  (writable only `/tmp`, a home tmpfs and `/data`) serves every flow tested.
- *Fixed because the build found it:* `.dockerignore`'s `personas/*/` also excluded the **file**
  `personas/cover_letter.html`, so the image lacked it and the container's cover-letter preview and PDF
  failed. That pre-dates this branch. My earlier claim that the file was in the image was an untested
  inference; it is retracted in the dossier (O7, O11).
- *Open, container:* **rootless** Podman (ownership of a named volume and of a bind mount; the machine
  was rootful); the CI-built GHCR image; Docker; the LLM generation path and `--setup` inside the image.
  `/app` was **not** made root-owned: a read-only rootfs works for the flows tested, but a root-owned
  `/app` would break any writer there, and `install.md` used to recommend `sartor --setup` in the
  container (that advice has been removed).
- *Open, H2 (outcome observed, mechanism corrected, fix not done):* the image's recall index is not
  built. `scripts/build_vector_index.py:57` `_git` raises `FileNotFoundError: 'git'`: the base image has
  no git, and `.dockerignore` leaves no `.git` in the context, so installing git alone would not fix it.
  `/app/db/vector_index` holds `model/` only. A wheel's `--setup` runs the same step (not run). The first
  thing I wrote about it, "`.dockerignore:6` drops `.git` and `_git` raises `SystemExit`", was wrong
  about the cause.
- *Open, not observed:* the template-preview route (`preview_application_html`) under `SARTOR_HOME`, and
  a real installed wheel.
- *Left for branch 2:* `platformdirs` has no runtime importer now (only the parity test), so it moves to
  the dev extra when the dependencies are reorganised. **H4 stands for a wheel:** `personas/cover_letter.html`
  sits outside every package, so a wheel does not ship it (the image does now). Branch 1 made the routes
  read it from the code root (`Config.cover_letter_shell`); `generator.py:363` always did.

**Branch 3 outline:** `packaging/launchers/{windows/sartor.cmd, macos/sartor.command,
linux/sartor.sh + sartor.desktop}`, each three steps (find Python 3.11+, `pip install --user sartor`
only if `import sartor_cli` fails, then `python -m sartor_cli up`); `.gitattributes` EOL rules and the
exec bit in the index; static plus stub-Python tests; the Gatekeeper and Mark-of-the-Web caveats documented.

### 2026-12-08 — H3 and H4 observed and fixed on `fix/wheel-install` (item 198)

Branch 2's planned first-commit instrument ("does a built wheel ship `alembic.ini` (H3) and
`personas/cover_letter.html` (H4)?") was run for a different reason: neither shipped, and `init_db`
failed from the wheel. Item 198 fixes both without the launcher: the migrations directory is passed
as an absolute path (the ini stays unshipped), and the shell ships as package data of `personas`.
`tests/test_wheel_install.py` and a CI job now build and install the wheel. Still open for branch 2:
the `[app]` extra, the stdlib-only launcher, and H2 (the index is checkout-only; `--setup` now skips
it outside a checkout instead of reporting a failure).

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:27 UTC: "Keep open, own run next". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Recorded only. Nothing was started; the launcher gets a run of its own.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit. A note is the owner's text, quoted; it arrived through a tool, so anything it asks beyond the card's choices is confirmed with the owner before it is acted on (the doc's rule).

- `a1-145` (round 1, "The owner's picks, 2026-12-18"): "In the alpha; agent drafts, I confirm" (rec.).
- Round 3 (round 3, "Round 3 picks, 2026-12-18"): `a3-145-bare` "Start when installed; check and advise when not"; `a3-145-pip` "Always a private environment"; `a3-145-charter` "Amend the clause, same module, same test"; `a3-145-name` "Agent looks it up"; `a3-145-index` "Ship the index without measuring" (differs), note: "the assistant is a key feature and must perform as good as it possibly can with every install type"; `a3-145-data` no pick, note: "i lean towards separate with container being the default. what are the consequences of the file sbeing saved in the container. how does a user move a file form the container to their loca file system for editing or viewing?"
- Round 4 (round 4, "Round 4 picks and the PyPI project compared, 2026-12-18"): `a4-145-data` "Separate, container default, with backup and restore"; `a4-name` no pick, note: "we will need to review options. let's walk the options together". Owner, chat: "that sartor is not mine and looks to be very similar. i'm not chaning the name."
- The install method (owner, chat, "The alpha's install method, decided 2026-12-18"): "my main users are not technical. this has to be ridiculsouly easy and simple to install and use"; "let's assume those OS floors. we cant use pypi for this, so what is the github only install method that is dead simple. preference for running in a container and keeping things simple that way"; "let's run with this for the alpha". The doc's table of what this supersedes: `a3-145-pip` superseded; `a3-145-bare` superseded for users; `a4-145-data` container only, backup and restore stay; `a3-145-index` stands; `a3-145-charter` to re-check in run K; `a3-145-name` and `a4-name`: "The lookup is done; PyPI is not used"; "Item 145's design (launcher package, two backends, three wrappers) | Rewritten in run K around the starter".
- Planning session (question dialogs, "The owner's answers at the planning session"): signing, "i will not pay for the apple developer fee. we need a method that a user can install themselves without the grace of apple or anyone else", then "One pasted line, then an icon (Recommended)"; Linux, "Yes, same one-line install (Recommended)".
- **Run:** K1 ("item 145 and item 216 rewritten"), per the revised run sequence ("The program as revised, 2026-12-18 (current)"). The revised program supersedes this item's title and scope; its status is kept here and run K1 rewrites it.

### 2026-12-24 -- the scope, rewritten around the starter (run `a4-leftovers`, unit `k1draft`)

**This section is the item's current scope.** Everything above stays as the record, and where it disagrees with this
section, this section holds. The source is the owner's decision of 2026-12-18 (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`,
"The alpha's install method, decided 2026-12-18"). The status is unchanged. The title was "Stdlib launcher
(doctor/install/up/down/status/logs/update/open) + per-OS pushbutton wrappers" and the summary "Owner pre-launch
requirement (2026-08-16), unfiled till now: stdlib launcher, two backends, per-OS one-click wrappers."

**What this item delivers now:** one install, the container, through one starter file per system, fetched from GitHub.

1. **One pasted line** in PowerShell (Windows) or Terminal (macOS, Linux) fetches and runs the starter. No signing.
2. **The starter** refuses a system below the floor (macOS 13, Windows 10) with one message; finds or helps install a
   container engine (Podman); fetches the image by exact version; creates the data volume; takes the API key once into
   the data folder; starts the app; opens the browser.
3. **A desktop icon** starts the app from then on. The starter also stops, updates, backs up and restores.
4. **An image override** names a local image and skips the download. No image is published, and the owner's answer for
   K1's attended test (2026-12-24) is "Image built locally (Recommended)".
5. **The image carries the recall index** (`a3-145-index`, "Ship the index without measuring"), and its build fails
   without it. H2 above is the open defect. A second one, read from code and not seen in a container: the text-search
   tier runs `git grep` (`recall/sources/git_grep_source.py`), and the image has no git, so that tier returns nothing.
6. **A required CI check** that the image builds, starts and makes a PDF. The starters' own CI tests are item 216.
7. **`docs/user/install.md`** rewritten around the pasted line, without PyPI.

**Superseded, not to be built:** the stdlib Python launcher package and its verbs, the `sartor[app]` extra, the
`--native` backend and managed venv, the wrappers that `pip install --user sartor` (branches 2 and 3 above), and
anything on PyPI. Branch 1 (`feat/data-root`) is built and stands: the starter rests on its single `/data` volume.

**Only with the owner present:** `release.yml` publishes to PyPI on a `v*` tag under a name that is not ours. Those
jobs go, and the starters and their checksums are attached to the GitHub release, before any tag is pushed.

**Done when:** the starters and the image check are on `main`; the owner has installed on their Windows machine from a
locally built image; and the release workflow is changed. The download from GitHub cannot be proven before a publish,
so it belongs to run K2, with the two-person test that gates the cut.

The draft of the run, its units and the owner's open questions: `docs/dev/diagnosis/run-k1-draft.md`.

### 2026-12-25 -- the recall index and text search work without git (run `k1-install`, unit `recall`)

Point 5 of the scope above, both defects. The image build runs `scripts/build_vector_index.py --from-tree`, which lists
the copied files itself and stops the build when no index comes out. The text-search tier reads the files on that list
when there is no git checkout. Seen in a plain folder with no git on the path, holding what the image ships; not yet
seen in a container, which is unit `imagecheck`'s job. Tests: `tests/test_shipped_files_search.py`. A wheel install
still has neither.

### 2026-12-25 -- a CI job builds and checks the image (run `k1-install`, unit `imagecheck`)

Point 6 of the scope above. The job `Container image: build, start, PDF, data` in `ci.yml` builds the image for amd64 on
every pull request, checks what is in it, starts it, makes a PDF and checks that the data survives a new container
(`tests/image_check.py`). It becomes a required check when the owner adds that name to branch protection. Not covered:
arm64, Podman, and an update from an older image.

### 2026-12-25 -- the starters' contract (run `k1-install`, unit `contract`)

`docs/dev/starters.md` says what both starters do; `tests/starters/` is a stand-in engine that accepts the page's calls and
no others; `python -m save_key` stores the key from standard input. Nothing here ran on a real engine. **For the owner:**
Podman 6.0 dropped Windows 10 and Intel Macs, which the floors of 2026-12-18 allow. The question and a recommendation are
in `docs/dev/diagnosis/run-k1-install/contract.md`.

### 2026-12-25 -- the system floors move (run `k1-followups`, unit `floors`)

Answers the question in the section above, and replaces the floors in point 2 of the scope. Owner, 2026-12-25: "macOS 14,
Win 10 22H2 (Recommended)". The starters refuse below macOS 14 and below Windows 10 build 19045. Windows 10 22H2 and Intel
Macs are used with an engine that is already there, untested, and are offered none. The numbers and the rule behind them are
in `docs/dev/starters.md`, "System floors".

### 2026-12-25 -- the Windows starter (run `k1-install`, unit `startwin`)

`starters/sartor-windows.ps1` does every step of the contract page except back up, restore and update (unit `backup`). Its
tests run under Windows PowerShell 5.1 with the stand-in engine. It has not run with a real engine.

### 2026-12-25 -- the macOS and Linux starter (run `k1-install`, unit `startunix`)

`starters/sartor-unix.sh`, one POSIX shell script, does every step of the contract page except back up, restore and update
(unit `backup`). The tests both starters share are now one set, `tests/starters/scenarios.py`. It has run only under the
two shells that come with Git for Windows, with the stand-in engine: no Mac, no Linux computer, no real engine. CI's jobs
(unit `startci`) are the first real macOS and Linux.

### 2026-12-25 -- back up, restore and update (run `k1-install`, unit `backup`)

Both starters make a dated backup in the Documents folder without the API key, put one back after a typed yes and a backup
of what is there, and back up before every update. Tested with the stand-in engine only; the page's two `tar` commands also
ran under a real GNU tar, outside a container. No backup has been made or restored in a real container.

### 2026-12-25 -- the install guide around the pasted line (run `k1-install`, unit `docs`)

Point 7 of the scope above. `docs/user/install.md` leads with the pasted line for each system, marked not yet published, and
lists what has not been tried. The source install, which is what works today, stays in it. `docs/dev/releasing.md` says what
must change in `release.yml` before any tag, and `SECURITY.md` has the sentence on what the starter downloads and from where.
`tests/test_install_guide.py` compares the guide with the starters and runs both lines against a server on this computer.

### 2026-12-25 -- what is left after run K1 (run `k1-install`, unit `closeout`)

Of the "Done when" above: the starters and the image check are on pull request #303, not merged when this was written. The
install on the owner's Windows machine and the change to `release.yml` are the owner's, and still open. Also open, none
of it in the run's scope: `README.md`'s Install section still says a `pip install sartor` is planned; the starters have no
uninstall command; the Windows icon is PowerShell's own.

### 2026-12-25 -- after run K1's follow-ups (run `k1-followups`, unit `closeout`)

#303 is merged (`0f0bdf99`), and `README.md`'s Install section no longer mentions PyPI: that line of the section above is done.
The rest of it stands. Two things seen since, neither changed:

- `preflight.py:MACOS_CONTAINER_FLOOR` is still macOS 13, so on a Mac with macOS 13 `sartor --doctor` finds nothing wrong for the
  container path, and the starter refuses the same Mac.
- Nothing checks that "Not published yet" is taken out of `README.md` and `docs/user/install.md` at the first release.

### 2026-12-26 -- the key prompt gives no instructions (the owner, at the attended install; session `d11c43b9`)

The owner, at the starter's key prompt on their Windows machine: "it prompts me for an api key but no instructions
for this? are there already plans for making this more user friendly? if not capture that. even a cli needs great ux."

**What the prompt says** (`starters/sartor-windows.ps1`, `key-ask`): "Paste your Anthropic API key and press Enter.
It stays hidden. Press Enter alone to try Sartor without one." It does not say what a key is, where to get one, that
use is billed, how to paste into the window, that nothing appears while pasting, or how to add a key later.
`docs/user/install.md` links to the Anthropic console; the prompt does not.

**No plan covered this:** a search of the work items for the key prompt found only "takes the API key once".

**The requirement, in the owner's words:** "even a cli needs great ux". It covers every message and question the
starters show, not only this one. Read for the Windows starter only; the macOS and Linux starters were not read.

**Not decided:** which run does it. Run `b-evalprep` does not: it changes no starter.

### 2026-12-26 -- the attended install, first part (the owner's Windows machine; session `d11c43b9`)

Started with `SARTOR_IMAGE=localhost/sartor:walkthrough`, an image built on the machine from `main` at `9cdf7689`.
Podman 5.8.3 and a running Podman machine were already there, so the starter getting Podman installed was **not
tested**.

**Seen:**
- The starter's own lines, pasted by the owner: "The key is saved on this computer, with your Sartor data.",
  "Starting Sartor.", "Sartor is ready at http://localhost:5000".
- Read by the session afterwards: `podman ps` showed container `sartor` on the walkthrough image, healthy, published on
  `127.0.0.1:5000`; `/healthz` answered 200; `/data/.api_key` was present with mode 600; the starter's copy and
  `settings.txt` were in the starter's folder under the local application data folder.
- The icon, `Sartor.lnk`, was on the desktop, which on this machine is the OneDrive desktop folder. The owner:
  "found it, the icon works".

**Friction, for the starters' wording and look:**
- The key prompt, in the entry above.
- The owner had to ask where the icon was ("where is the launcher icon"). The starter does not say where it put it,
  and it carries PowerShell's own picture.

**Not done yet, the owner's to do at a later sitting:** one real analysis with the saved key (a saved key is not
shown to be a working one), a backup, and a restore. Item stays open.

### 2026-12-26 -- a long blank wait before the first message (the owner, same install; session `d11c43b9`)

The owner, after starting Sartor from the icon: "slow starting with long dead screen before feedback that sartor is
starting. note that for improvement later". The window shows nothing for a long time before "Starting Sartor."

**Not measured:** how long the wait was, or which step it is spent in. The starter runs several engine commands before
its first message (finding the engine, the Podman machine, the image, the volume, the key check, each a `podman` call
on Windows); which of them is slow was not looked at. Measure before changing anything.

**For later, with the other wording and look points above:** say something at once, before the first engine command.

### 2026-12-26 -- the owner's answers to the follow-ups handoff (run `b-evalprep`, unit `records`)

The owner answered in question dialogs on 2026-12-25. The quotes are copied from the run's brief,
`docs/dev/diagnosis/run-b-evalprep.md`; the questions are in `docs/dev/handoffs/run-k1-followups.md`, part 1. Nothing was
built from them in this unit.

- **Line 2, is macOS 14 still the right floor:** "Keep 14, recheck at cut (Recommended)". It stays the floor, and is looked
  at again at the release cut.
- **Line 3, Windows 10 LTSC 2021 (build 19044):** "Accept refusal (Recommended)". The starter goes on refusing it.
- **Line 4, `preflight.py:MACOS_CONTAINER_FLOOR`:** "Raise at next change (Recommended)". It goes to 14 with the next change
  to that file. Until then `sartor --doctor` accepts macOS 13 and the starter refuses it.
- **Line 6, "Not published yet" and the PyPI lines:** "Yes, same branch (Recommended)". The branch that changes `release.yml`
  also takes "Not published yet" out of `README.md` and `docs/user/install.md`, and sorts which PyPI lines in
  `docs/dev/RELEASE_ARC.md` and `docs/dev/RELEASE_CHECKLIST.md` are records.

**Unenforced:** no check reminds anyone of the recheck in line 2, the raise in line 4 or the clean-up in line 6. This
section is the only reminder.

**The image of the attended install** (from the same brief, seen by session `d11c43b9` on 2026-12-26): it was built from a
clean export of `main` at `9cdf7689` and passed `tests.image_check check`, run with `podman` in place of `docker`. So the
image check has now passed under Podman once. Podman 5.8.3 was already on that machine, so an install there cannot test the
starter getting Podman installed. That needs another computer.
