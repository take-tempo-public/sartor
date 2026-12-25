# Run brief — k1-install, run K1 of the alpha-readiness program: the install proof

> **Purpose:** the brief for run K1: fix item 252's scroll test, build the recall index into the image, check the
> image in CI, write the starters' contract, build the Windows and the macOS and Linux starters with backup and
> restore, test them in CI, and rewrite the install guide. One branch, one pull request, two early pushes, a close-out
> unit, run as an unattended loop.
> **Audience:** `dev` — the headless session that runs each unit, and the owner, who reads the result afterwards.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method, the limits and the stop rules. Each unit reads that plan, then its own section here. Units never edit this
> brief.

Run id `k1-install`; its branch is `chore/run-k1-install`, its units' entries are
`docs/dev/diagnosis/run-k1-install/<unit>.md`. Written on 2026-12-24 as the first commit of the run branch, at `main`
`1d5a538a`, after run A4 (#302) merged. The sitting was held the same day, in the main checkout. The draft this run
builds from is [`run-k1-draft.md`](run-k1-draft.md); where the two disagree, the plan and this brief hold.

## The owner's answers

Question dialogs, 2026-12-24, quoted in full in the run's plan, which the queue names. The ones a unit acts on:

- **Item 252:** "Fix it first in K1 (Recommended)".
- **Pushes:** "All of K1, one early push (Recommended)", then "Two: image check, starter CI (Recommended)".
- **Engine:** "Offer, ask once, run installer (Recommended)". The starter asks once, runs Podman's own installer (the
  package manager on Linux), says plainly when Windows needs an administrator or a restart, and picks up where it left
  off when run again.
- **API key:** "Hidden prompt, via stdin (Recommended)". Hidden typing; the key goes to the container on standard
  input and is written to `/data/.api_key`. Never a command argument or an environment setting. An empty answer starts
  demo mode.
- **Backup and the key:** "No, ask again on restore (Recommended)".
- **Backup form:** "Dated .tar in Documents (Recommended)": one dated `.tar` in a `Sartor backups` folder under
  Documents, made with the app stopped; the starter restarts the app afterwards.
- **Required checks:** "Image now, starters later (Recommended)". The owner turns it on. No unit touches branch
  protection.
- **Charter C-2:** "One sentence in SECURITY.md (Recommended)". The clause is unchanged.
- **Port 5000 taken:** "Next free port, remembered (Recommended)". The container side stays at 5000.
- **Memory floor:** "No floor until measured (Recommended)".
- **A red image job after one fix round:** "Park it, go on with starters (Recommended)".
- **A4's two unfiled sightings:** "K1's close-out files both (Recommended)".
- **Terms:** "Same terms (Recommended)". On hook refusals the standing answer holds: only a way named in the
  refusal's own message.
- **Standing:** the attended test uses an "Image built locally (Recommended)", so every starter takes an image
  override; `a3-145-index`, "Ship the index without measuring".

## Limits for every unit

- No paid call, prompt or model-pin change, migration, tag, Dependabot merge, branch-protection change or plan-gate
  edit. Escape hatches are the owner's. No hand-made marker file. Records are not rewritten.
- `release.yml` and `docker.yml` are not edited and not dispatched. `tests/test_release_workflows.py` keeps its PyPI
  pins. The owner changes the release workflow, present, after this run.
- **Build and start no container image on this machine, and run no engine installer anywhere.** CI builds the image.
  Starters are tested against the stand-in engine.
- A red test first on every code change; the entry quotes its failure line.
- One blast-radius dossier for the branch: `docs/dev/blast-radius/run-k1-install.md`. List a gated surface under
  `## Consumers` before editing it, and edit it with Edit or Write. CI refuses this pull request without it. To judge
  the branch as its pull request (committed files only): `GITHUB_EVENT_NAME=pull_request
  GITHUB_HEAD_REF=chore/run-k1-install GITHUB_BASE_REF=main python -m scripts.enforcement.ci_backstop`.
- An item goes to `open` when its unit starts, and is closed with `verified_by` or set back before the unit ends.
  Open never passes 10 (it is 9 at the start): 252 closes before 216 opens.
- Commit or `git add` every new file before a gate: the gate refuses untracked files.
- Launch a gate the one way `docs/dev/run-unit-orientation.md` §4 names.
- Do not type a merge command, or a push to `main`, in any command, in a throwaway clone or not.
- Units write no CHANGELOG line; their cards tell `closeout` what to write.
- What a unit could not see, its entry says: nothing here runs on a real engine except CI's image job.

## Pushing units (`imagecheck`, `startci`, `closeout`)

The plan's approval covers pushes to `chore/run-k1-install`, one draft pull request, and marking it ready at the
close-out. In order: commit the entry, full gate, `mark gated`, push, `mark pushed`, `ci_wait`
(`run-unit-orientation.md` §5).

- **Required checks red:** one fix round, then park.
- **Required checks green is not the end.** The new jobs are not required checks, so `ci_wait` lists them as advisory
  and does not judge them. Read each new job's conclusion yourself (`gh pr checks`, then `gh run view --log-failed`)
  **before** `mark green`. A red new job allows the same single fix round (fix, full gate, `mark gated`, push,
  `mark pushed`, wait). A second red: park with the log's tail in the entry. The units after you that test against
  the stand-in go on.
- `imagecheck` opens the pull request as a draft (`gh pr create --draft`). `startci` pushes to the same one.
  `closeout` marks it ready (`gh pr ready`).

## Units

Queue order. `after` is in the queue; a park holds back only the units that name it.

### 1. scroll252 — item 252

`tests/ux/regression/test_20260708_busy_states_and_chip.py::test_restore_scroll_y_loses_to_post_restore_growth`
schedules a page change in an animation frame, waits a fixed 150 ms, and fails its own setup check when the frame ran
late. Choice (a) on the item: wait for the change up to a limit, then go on, so a change that never comes still fails.
Proof, in the entry: hold animation frames back for longer than 150 ms and show the test fail before the change and
pass after it. Then loop the whole file, not only the one test. Test code only. Close item 252.

### 2. recall — the assistant's index and text search in the image (item 145)

- `Dockerfile`: the `build_vector_index` step prints a warning and goes on when the index is not built; the image has
  no git and no repository. Make the index build without git, and make the image build **fail** when the index is
  missing.
- `recall/sources/git_grep_source.py` runs `git grep`, so in the image the text-search tier returns nothing (read from
  code at `be092b91`, not seen in a container). Give it a way to read the shipped files without git. A source clone
  keeps today's behaviour.
- Red tests first; they need no image. The owner's note on `a3-145-index`: "the assistant is a key feature and must
  perform as good as it possibly can with every install type".

### 3. imagecheck — the image check in CI (item 145), push 1

A new CI job, in `ci.yml` or a new workflow that runs on pull requests to `main`; never `docker.yml`. It builds the
image for amd64, starts it on a fresh volume, waits for healthy, makes a PDF, checks the index is there, replaces the
container and checks the data survived. Pin the job with a test, as the other workflows are pinned. Third-party
actions are pinned by commit hash, as the existing workflows do. Then push 1 (above). The entry records how long CI
took to build the image and the job's name, which the owner needs to make it required.

### 4. contract — what every starter does, and the stand-in engine

- One page under `docs/dev/`, registered as the docs lints require: names, the exact version a starter fetches (an
  alpha has no "latest": draft, point 5), the image override, every message, exit codes, the order of steps, and the
  owner's answers above as rules (engine, key, port, backup).
- A stand-in container engine for tests: it records its calls and can be told to fail at any step. Both starters'
  tests use it, on all three systems.
- The app's side of the key rule: an entry point that reads the key from standard input and writes `/data/.api_key`,
  and does nothing else (`sartor --setup` cannot be reused as it is: it goes on to download Chromium). Red test first.
  If the file it lands in is a gated surface, the dossier first.
- The engine step: cite, from Podman's own published documentation, the installer command for each system. Where
  none can be cited, the contract says that on that system the starter opens the download page and says so, and the
  entry records it for the owner. Also check that the installer named brings an engine (item 100's tester had Podman
  Desktop and no engine).

### 5. startwin — the Windows starter

PowerShell 5.1, which Windows ships with. To the contract: floor check (Windows 10), find or install the engine,
fetch or override the image, volume, key, start, wait for healthy, open the browser, desktop icon, stop. Its tests run
against the stand-in. They must run under Windows PowerShell 5.1, not only PowerShell 7; the entry says which ran them.

### 6. startunix — the macOS and Linux starter

One POSIX shell script, the same steps, the floor check (macOS 13), a double-click icon on each system. Its tests run
against the stand-in. This machine has Git Bash only, so the entry says what was run where, and that macOS and Linux
are first seen in `startci`'s jobs.

### 7. backup — back up, restore, update

In both starters, to the contract. Restore refuses to overwrite data without a clear yes, and asks for the key again
afterwards, saying why. Update takes a backup first. If one starter parked, build it in the other and say so.

### 8. startci — item 216, push 2

Item 216's `blocked_on` names a question that has its answer ("Starter tests and the image check only
(Recommended)", 2026-12-18): reopen it here. CI jobs run each finished starter's tests on its own system, with the
stand-in engine: Windows, macOS, Linux. A parked starter gets no job, and the entry says so. Item 216's done-when
includes a starter broken on purpose turning its own job red: show it without leaving a broken commit on the branch,
or say how it was shown. Then push 2 (above). These jobs are not to be made required yet.

### 9. docs — the install guide

`docs/user/install.md` rewritten around the pasted line, without PyPI, marked not yet published, with no memory floor
and the untested parts named (the pasted line against the download block, the engine installer, the download itself).
`docs/dev/releasing.md` to match. One sentence in `SECURITY.md` on what the starter fetches and from where. Follow
`docs/dev/doc-style-guide.md`; grep every label the guide quotes against the starters' own messages.

### 10. closeout — the handoff, the full gate, the pull request

As run A4's: CHANGELOG, a scoped wiki pass (`scripts/wiki_relevance.py` decides), the run record
`docs/dev/diagnosis/run-k1-install/closeout.md`, the handoff from the template, the full gate, push, the draft marked
ready, `ci_wait` to exit 0. **Never a merge.** Also:

- File the two sightings run A4 left: the advisory `pip-audit` failure (a pillow advisory with no fix version, also
  red on `main` at #300 and #302) as a `watching` item pointing at run L; and, as a note on item 251, that the secrets
  scan counts a listed file it could not read as scanned.
- Carry the open lines of `docs/dev/handoffs/run-a4-leftovers.md` part 1. Settled at this sitting: line 1 (the draft's
  questions, answered above), line 2 (#302 merged as `1d5a538a`), line 3 (unit 1), line 4 (both branches pruned), line
  5 (run B gets its own sitting after K1 merges: one approval is stamped to one branch, read in
  `scripts/run_loop.py`'s `preflight`, and B holds two prompt changes).
- Put first in the owner's list what only the owner can do next: make the image check required (with the job's name),
  the attended install on the Windows machine from a locally built image, and the change to `release.yml`.

## The monitor

[`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only status report every 30 minutes", with
`<run>` replaced by `k1-install`. Its prompt says only the close-out pushes; in this run `imagecheck` and `startci`
push too, so a pull request appears early.
