# Run brief — k1-followups: five loose ends run K1 left behind

> **Purpose:** the brief for run `k1-followups`: pin the image's package versions (item 255), give the scroll test a
> case that sees a broken restore loop (item 254), read the pillow advisory (item 253), move the starters' system
> floors, and correct `README.md`'s Install section. One branch, one pull request, a close-out unit, run as an
> unattended loop.
> **Audience:** `dev` — the headless session that runs each unit, and the owner, who reads the result afterwards.
> **Authoritative for:** nothing. The run's approved plan holds the owner's answers, what the approval covers, the
> method, the limits and the stop rules. Each unit reads that plan, then its own section here. Units never edit this
> brief.

Run id `k1-followups`; its branch is `chore/run-k1-followups`, its units' entries are
`docs/dev/diagnosis/run-k1-followups/<unit>.md`. Written on 2026-12-25 as the first commit of the run branch, at
`main` `0f0bdf99`, after run K1 (#303) merged. The sitting was held the same day, in the main checkout.

## The owner's answers

Chat and one question dialog, 2026-12-25, quoted in full in the run's plan, which the queue names. The ones a unit
acts on:

- **Scope:** "draft the K1 follow-ups plan, yes to README and the floor rule".
- **Terms:** "Same terms (Recommended)". One branch and one pull request; the run pushes and marks the pull request
  ready; the owner merges. On hook refusals the standing answer holds: only a way named in the refusal's own message.
- **Item 255:** "Constraints file from CI (Recommended)". A committed file of the exact versions the last green image
  job installed; the Dockerfile installs with it; a test fails if it stops; a refresh script that nothing runs
  automatically.
- **Item 254:** "Add a test, keep the loop (Recommended)". A new test turns the CSS rule off and then judges the loop;
  the old docstring is corrected; no product code changes.
- **Floors:** "macOS 14, Win 10 22H2 (Recommended)". Refuse below macOS 14 and below Windows 10 22H2 (build 19045).
  An engine install is offered on Windows 11, Apple silicon and Linux only. Windows 10 22H2 and Intel Macs keep
  working with an engine already installed, stated as untested.
- **The floor rule** the numbers come from: Sartor supports a host system while its vendor still ships security
  updates for it and a supported container engine still runs on it.

## What the sitting checked (2026-12-25, `main` at `0f0bdf99`)

Read at that commit. A unit that finds the tree different says so in its entry.

- **Where the floors are tested.** Unix: `check_floor()` at `starters/sartor-unix.sh:858` (macOS below 13), called
  from `do_start` and `do_update`; the Intel `engine-old` refusal is in `get_engine` (`:367`). Windows: `Assert-Floor`
  at `starters/sartor-windows.ps1:595`, called from `Invoke-Start` and `Invoke-Update`. It tests
  `$SystemVersion.Major -lt 10` only. Windows 10 and 11 both have major 10, so the new floor needs a build comparison.
  `engine-old` on Windows is `:248` (build below 22000).
- **The old floor numbers** also stand at `docs/dev/starters.md:88` and `docs/user/install.md:27` and `:173`.
  `docs/user/install.md:228` says "macOS 13" for the source install's PDF output. That is a different floor and no
  unit changes it.
- **No file this run's plan names is a gated surface** (`scripts/enforcement/blast_radius.py`), `Dockerfile`
  included.
- **CI on `main` at `0f0bdf99` reads `failure` as a whole** (run 51840452833), only because of `pip-audit`. Its image
  job is green (job 160269757038), and that job's log has pip's `Successfully installed` line.
- **`Starter: macOS` was cancelled on that run.** GitHub's annotation: "The job was not acquired by Runner of type
  hosted even after multiple attempts". It was green on #303.
- **Pillow is not named in `pyproject.toml`.** It comes through `pdfplumber>=0.11,<1.0` (`pyproject.toml:30`).

## Limits for every unit

- No paid call, prompt or model-pin change, migration, tag, Dependabot merge, branch-protection change or plan-gate
  edit. Escape hatches are the owner's. No hand-made marker file. Records are not rewritten.
- `release.yml` and `docker.yml` are not edited and not dispatched.
- **Build and start no container image on this machine, and run no engine installer anywhere.** CI builds the image.
  Starters are tested against the stand-in engine.
- A red test first on every code change; the entry quotes its failure line.
- One blast-radius dossier for the branch, only if a unit reaches a gated surface:
  `docs/dev/blast-radius/run-k1-followups.md`. List the surface under `## Consumers` before editing it.
- Open items stay at 9. Items 253, 254 and 255 are `watching`; this run opens none.
- Commit or `git add` every new file before a gate: the gate refuses untracked files.
- Launch a gate the one way `docs/dev/run-unit-orientation.md` §4 names.
- Run `tests/test_tree_walk_gate.py` alone before any gate in a unit that added a folder walk.
- Memory stop: wait 10 minutes, confirm nothing the unit started still runs, retry once, then park with NOT GATED in
  the subject.
- A measurement that contradicts the plan, or two failed attempts at one obstacle: park.
- Do not type a merge command, or a push to `main`, in any command, in a throwaway clone or not.
- Units write no CHANGELOG line; their cards tell `closeout` what to write.
- What a unit could not see, its entry says.

## The pushing unit (`closeout`)

The plan's approval covers pushes to `chore/run-k1-followups`, opening one pull request, and marking it ready. No
other unit pushes. In order: commit the entry and the handoff, full gate, `mark gated`, push, `mark pushed`, `ci_wait`
(`run-unit-orientation.md` §5).

- **A red required check:** one fix round (fix, full gate, push), then park with the log's tail.
- **The image job is a required check now, and CI is the first build of `lock255`'s change.** If it is red because of
  the constraints file and one fix round does not turn it green, revert `lock255`'s Dockerfile change with a new
  commit, keep the file and the script, and say so in the handoff.
- **The three starter jobs are not required checks**, so `ci_wait` does not judge them. Read each one's conclusion
  before `mark green`. A red one caused by `floors` gets the same single fix round. A cancelled one with GitHub's
  runner annotation is reported in the handoff and is not a red caused by the run.

## Units

Queue order. `after` is in the queue; a park holds back only the units that name it.

### 1. lock255 — item 255, the image installs exact versions

- A committed constraints file holding the exact versions the newest green image job on `main` installed. Read them
  from that job's log (`gh run view --log`, as `imagecheck` did in run K1). Pick the newest image **job** whose
  conclusion is `success`; the run around it can read `failure` (see "What the sitting checked").
- `Dockerfile` installs with the file. `.dockerignore` must not keep it out of the build.
- Red test first, in `tests/test_image_check.py`: it fails while the Dockerfile's install names no constraints file,
  and when a package the image installs is missing from the file.
- A script under `scripts/` that rebuilds the file from a named run's log. Nothing runs it automatically.
- No image is built here; CI's image job at the close-out is the first build. Say so in the entry.
- Item 255 gets the result. Whether it closes is for the close-out, once the image job has been seen green.

### 2. scroll254 — item 254, a test that sees a broken restore loop

- A new test in `tests/ux/regression/test_20260708_busy_states_and_chip.py` that turns `overflow-anchor: none`
  (`static/style.css:122`) off in the page and then judges the restore loop.
- Proof, quoted in the entry: with the loop fired once only, the new test is red.
- Correct the docstring of `test_restore_scroll_y_loses_to_post_restore_growth` to say what it checks.
- Loop the whole file, not only the new test. Test code only; no product code changes.
- Close item 254 with the new test as `verified_by`.

### 3. pillow253 — item 253, read the advisory (after `lock255`)

- Read the advisory with `gh api` on GitHub's advisory database. No paid call.
- Read the code that hands files to `pdfplumber`.
- Write into item 253: what the flaw is, and whether Sartor can reach it, with `path:line`.
- If the advisory itself names a fixed version: add the lower bound in `pyproject.toml` (pillow has no line there
  today), update the constraints file, and leave a CHANGELOG note on the card for `closeout`.
- If it names none: no code change. A reachable flaw with no fix is written up for the owner, and nothing is worked
  round.

### 4. floors — the starters' system floors

- First the contract page, `docs/dev/starters.md`: the floor is macOS 14 and Windows 10 build 19045, with the floor
  rule in the owner's words. The tests read its tables, so the page and the scripts change together.
- Then both starters: the `floor` refusal below macOS 14 and below Windows 10 build 19045. `engine-old` is unchanged
  for Windows 10 and Intel Macs.
- Then their tests in `tests/starters/`, red first.
- `docs/user/install.md`: the needs table says the rule, the numbers, and that Windows 10 and Intel Macs work only
  with an engine already there, untested. The message example at `:173` follows the new number.
- Tested against the stand-in only. Say so in the entry.

### 5. readme — `README.md`'s Install section (after `floors`)

- No PyPI path, and no container command without a version. It points at the install guide and says not yet
  published. The source install stays.
- Red test first, in `tests/test_install_guide.py`: it fails while `README.md` names a `pip install sartor` path.
  This is the mechanism the K1 handoff declared missing.

### 6. closeout — the handoff, the full gate, the pull request

As run K1's: CHANGELOG, a scoped wiki pass (`scripts/wiki_relevance.py` decides), the run record
`docs/dev/diagnosis/run-k1-followups/closeout.md`, item updates, the handoff from the template, the full gate, push,
one pull request marked ready, `ci_wait` to exit 0. **Never a merge.** Also:

- Carry the open lines of `docs/dev/handoffs/run-k1-install.md` part 1. Settled before this run: line 1 (#303 merged
  as `0f0bdf99`) and line 2 (the image check is a required check). Settled by this run if their units finish: line 5
  (the floors, answered as quoted above) and line 7 (`README.md`).
- The board header still reads Open 9.

## The monitor

[`../unattended-runs.md`](../unattended-runs.md), "The monitor: a read-only status report every 30 minutes", with
`<run>` replaced by `k1-followups`.
