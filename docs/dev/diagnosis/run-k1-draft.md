# Run K1, the install proof: a draft for the owner to read

> **Purpose:** what run K1 would build, in order; what each unit needs from the owner; what cannot be tested without
> the owner; and the open questions, each with a recommendation. Read it before K1's sitting.
> **Audience:** `dev` — the owner, and the session that holds K1's sitting.
> **Authoritative for:** nothing. It is a draft: no unit here is approved. The decisions it rests on are in
> [`alpha-readiness-program-2026-12-17.md`](alpha-readiness-program-2026-12-17.md) ("The alpha's install method,
> decided 2026-12-18" and "The program as revised"). The scope is on items
> [145](../work/items/0145-launcher-and-per-os-pushbuttons.md) and
> [216](../work/items/0216-ci-tests-run-on-linux-only.md).

Written 2026-12-24 by run `a4-leftovers`, unit `k1draft`, from the tree at `be092b91`. Nothing was built, and no image
was built or started.

## Read this first: five things that shape K1

1. **No image is published, so nothing can be installed the way a user will.** On 2026-12-24 `git ls-remote --tags
   origin` and `gh release list` were empty, and `docker.yml` and `release.yml` had no runs. The owner's answer for the
   attended test is "Image built locally (Recommended)". The starter therefore takes an **image override**: a setting
   that names a local image and skips the download.
2. **`release.yml` still publishes to PyPI on any pushed `v*` tag** (its `publish` job), under the name `sartor`, which
   belongs to another project there. **No tag may be pushed until that job is gone.** It changes only with the owner
   present. The same push would start `docker.yml`, the only thing that publishes the image, so the two are tied.
3. **Units cannot see the image they change.** This laptop is short of memory (2.69 GB free when this was written, with
   the Podman machine running at its 2 GiB limit), so unattended units build no image and CI does. But under run A3's
   method only `closeout` pushes, so CI would build the image for the first time at the very end, with one fix round
   left. Question 1 asks for one earlier push.
4. **The assistant is weaker in the image than recorded.** Item 145 records that the image has no recall index. The
   code shows a second loss: the text-search tier runs `git grep` (`recall/sources/git_grep_source.py:135`), and the
   image has neither git nor a repository, so it returns nothing. That leaves the wiki pages and the chat history. Read
   from the code, not seen in a container. It bears on the owner's note that the assistant "must perform as good as it
   possibly can with every install type".
5. **The usual "latest release" address will not find an alpha.** GitHub defines the latest release as "the most recent
   non-prerelease, non-draft release" (its REST documentation, read 2026-12-24), and `docker.yml` gives an alpha no
   `latest` image tag either. The pasted line and the starter must both name an exact version.

## The units, in order

One branch, one pull request, a close-out unit. "Needs" is what the owner settles at the sitting.

| # | Unit | What it does | Needs from the owner |
|---|---|---|---|
| 1 | `recall` | Build the index in the image without git, and give the text-search tier a way to read the shipped files without git. The image build **fails** if the index is missing; today it prints a warning and goes on (`Dockerfile`, the `build_vector_index` step). Red tests first; no image needed for them. | Nothing: `a3-145-index` "Ship the index without measuring" |
| 2 | `imagecheck` | A new CI job, not an edit to `docker.yml`: build the image for amd64, start it on a fresh volume, wait for healthy, make a PDF, check the index is there, replace the container and check the data survived. | Question 1 (the early push) |
| 3 | `contract` | One page saying what every starter does: names, version, image override, messages, exit codes, and each step's order. Plus a stand-in container engine for the tests, which records its calls and can be told to fail. | Questions 2 to 5 |
| 4 | `startwin` | The Windows starter, in PowerShell 5.1, which Windows ships with: floor check, find or install the engine, fetch or override the image, volume, key, start, wait for healthy, open the browser, desktop icon, stop. | Question 2 |
| 5 | `startunix` | The macOS and Linux starter: one POSIX shell script, the same steps, a double-click icon on each system. | Question 2 |
| 6 | `backup` | Back up, restore and update, in both starters. Restore refuses to overwrite data without a clear yes. Update takes a backup first. | Questions 4 and 5 |
| 7 | `startci` | CI jobs that run each starter's tests on its own system, with the stand-in engine. This is item 216's new scope. | Whether these become required checks (question 6) |
| 8 | `docs` | Rewrite `docs/user/install.md` around the pasted line, without PyPI, still marked as not yet published. Update `docs/dev/releasing.md` to match. | Nothing |
| 9 | `closeout` | CHANGELOG, scoped wiki pass, run record, handoff, full gate, push, `ci_wait`. | The owner merges |

**Then, with the owner present, not in the loop:** the attended install on the owner's Windows machine from a locally
built image, and the change to `release.yml`: remove both PyPI jobs, attach the starters and their checksums to the
GitHub release. `tests/test_release_workflows.py` pins the PyPI jobs and changes in the same commit.

**If K1 has to be cut,** `recall`, `imagecheck` and `contract` stand alone. The starters can follow in a second run.

## What cannot be tested without the owner, or before a publish

| What | Why | When it is first seen |
|---|---|---|
| The starter's download of itself and of the image | Nothing is published. Once a branch is pushed, the script can be fetched from the repository's raw address, which tests the pasted line but not the release address or the image pull | The first pre-release (run K2) |
| That a pasted line avoids the "downloaded file" block | The program marks it "Not tested yet" | Windows: the attended test, using the raw address. macOS: K2 |
| Installing Podman on a machine without it | The owner's machine already has Podman 5.8.3 and WSL. The attended test covers finding the engine, not installing it. | K2, or a clean Windows machine |
| The Windows 10 floor | The owner's machine runs Windows 11 | K2, if a tester has Windows 10 |
| Anything on a Mac beyond the script's own tests | No supported Mac is named for K1 | K2 |
| Rootless Podman, and Docker | The October build ran on rootful Podman only (item 145, "Open, container") | The CI job can cover one engine on Linux; the rest in K2 |
| The arm64 image | The proposed CI job builds amd64 only. `docker.yml` builds both, and has never run | A manual run of `docker.yml`, which builds without publishing, if the owner approves it |
| A non-technical person getting through it | That is the gate for the cut | K2 |

**The engine install is the largest unknown.** On 2026-09-02 a real macOS install failed five times in a row at that
step (item 100). K1 can test the starter's messages against a stand-in engine, not whether a person gets past it.

## Open questions, each with a recommendation

1. **May the run push once early, as a draft pull request, after `imagecheck`?**
   Recommended: **yes**, and once more after `startci`. The image is then built early in the run, not at the end.
   The cost is a public draft and a wait for CI in those units. If no, `recall` and `imagecheck` are a small run of
   their own, merged before the starters begin. Not checked: how the run queue handles several pushes on one branch;
   the sitting should settle that first.
2. **How far does the starter go in installing Podman?**
   Recommended: it **offers to install it, asks once, and runs Podman's own installer** (the package manager on Linux).
   It says in plain words when Windows needs an administrator or a restart, and picks up where it left off when run
   again. The alternative, opening a download page, is easier to build, but item 100's tester had already installed
   Podman Desktop and still had no engine. The program names Podman Desktop's installer; check first that it brings one.
3. **How is the API key taken?**
   Recommended: the starter asks with hidden typing and passes the key to the container on standard input, which writes
   `/data/.api_key`. Never as a command argument or environment setting, where it can be read back. An empty answer
   starts demo mode. The app's own `sartor --setup` prompt cannot be reused as it is: it goes on to download Chromium.
4. **Does a backup include the API key?**
   Recommended: **no**. Backups get copied and emailed; the starter asks for the key again after a restore, and says so.
5. **Where do backups go, and in what form?**
   Recommended: one dated `.tar` file in a `Sartor backups` folder under Documents, made with the app stopped so the
   database is not caught mid-write. The starter restarts the app afterwards.
6. **Which new CI checks are required?**
   Recommended: the **image check at once**, as the program says ("one required check"), and the starter tests after a
   week without a false failure. Required checks are a branch protection setting, so only the owner can turn them on;
   until then a red one does not block a merge. Today six checks are required, and none of them builds the image.
7. **Does charter C-2 (egress) need an amendment?**
   Recommended: **no change to the clause, and one sentence in `SECURITY.md`**. C-2 lists what the app sends. The
   starter is outside the app, and downloads from GitHub and, for the engine, Podman's site. This replaces
   `a3-145-charter`, which the program says to re-check.
8. **What if port 5000 is taken?** On recent macOS the system's AirPlay receiver commonly holds it (general knowledge,
   not checked here).
   Recommended: the starter tries 5000, then the next free port, remembers it, and opens the right address. The
   container side stays at 5000, so the image's health check still holds.
9. **How much memory must the machine have?**
   Recommended: no stated floor yet. The attended test records what the container uses while it makes a PDF, and the
   floor comes from that number.

## What run B does not need from K1

**All of run B, evaluation preparation, is independent of K1.** Its contents, from the program's table: item 209's code
half; the builder fixes for the six fault classes; the freeze code; the synthetic-set consumer list; the tier proposal;
step 4's run-size flags; the second education call (105); the field-vocabulary instruction and its measure (41); item
5's reproduction; the subscription-judge study; 184's scope; 137's frontmatter. That work is in `evals/`, `analyzer.py`
and item files. K1's is in `Dockerfile`, `.github/workflows/`, the starters, `recall/` and the install guide.

Three cautions about running them back to back:

- **Shared files.** Both would edit `CHANGELOG.md`, `BOARD.md` and the wiki. Cut B from `main` after K1 merges, or
  expect to resolve those by hand.
- **Prompt changes are not free to prove.** 105's second call and 41's instruction change what is sent to the model.
  B can build them and test them free, but their paid checks are in run C. The sitting should say whether they may
  merge before that.
- **Not verified:** that two runs can be queued under one approval in one folder. `run_loop.py --dry-run` settles it at
  the sitting.

## What was checked, and what was not

- **Read at `be092b91`:** the program doc, items 145, 216, 99, 100, 101 and 3, `Dockerfile`, `.dockerignore`,
  `docker.yml`, `release.yml`, `ci.yml`, the install guide, the release runbook, `scripts/build_vector_index.py` and
  the assistant's sources.
- **Run on 2026-12-24, read only:** the tag, release and workflow-run lists; the required checks on `main`;
  `podman --version` and `podman machine list`; free memory.
- **Not checked:** whether an image already sits in GitHub's registry (the token may not list packages; no run of
  `docker.yml` exists to have put one there); what GitHub's Windows and macOS runners can do with a real engine; how
  long CI takes to build the image; Podman's installer on any system.
- **From the October build, not repeated:** 3 min 27 s to build, 1.71 GB, healthy after 34 s, data kept across a
  replaced container (`docs/dev/blast-radius/data-root.md`, O10).
