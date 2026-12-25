# Run k1-install, unit imagecheck

Branch `chore/run-k1-install`. The run's brief is `docs/dev/diagnosis/run-k1-install.md`.

## What was done

- **A new CI job in `.github/workflows/ci.yml`: `Container image: build, start, PDF, data`** (id `image-check`). That name
  is the one the owner adds to branch protection. It runs on every pull request to `main`, builds for amd64 without a
  cache, pushes nothing, and stops after 30 minutes.
- **`tests/image_check.py`**, which the job runs before and after the build:
  1. Before it, it writes twelve files that must not ship (a key, `.env` files, a profile, a database and so on). A CI
     checkout holds none of these, so without them "no user data in the image" would pass whatever `.dockerignore` said.
  2. In a container with no network: the index files are there and hold text, the assistant's wiki, text and vector
     searches each find something, none of the twelve files is there, and the user is uid 10001.
  3. It starts the image on a fresh volume, on 127.0.0.1 only, and waits up to 120 s for the image's own health check.
  4. It creates a profile (a file) and a role (a database row), makes a PDF and reads a word back out of it.
  5. It stops the container (exit code 0 required), removes it, starts a new one on the same volume, and compares the
     profile, the role and the PDF's checksum.
- `tests/image_probe.py` runs inside the container for step 2. `tests/test_image_check.py` pins the job and shows the
  check refusing each kind of bad image. The dossier has this unit's section.

The files are in `tests/` so that they ship in neither the wheel nor the image.

## Red first

`tests/test_image_check.py` before the job existed: 5 failed, 22 passed (the 22 test the script, written just before).

```text
E   KeyError: 'image-check'
```

## Seen on this machine, without a container

The script's requests, sent to the real app on a temporary data folder: the profile and the role were created, the PDF was
45,044 bytes and held the word, and two reads gave the same data.

The probe, run in this clone (which has git and an older index), found 21, 20 and 20 hits for the three searches. It
reported the missing `shipped_files.txt` and the clone's own `.api_key`, as it should here.

## Refusals

- `verify-binary-on-path`: `docker` is not on this machine. The command was only a version check; it was dropped.
- `block-doubled-backslash` and `block-long-bash-command` refused one long shell command. Their messages name the Write
  tool, and it was used.
- The one-time pause on the first Write (item 87) fired once; the call was re-run.

## Not seen

- arm64, Podman and rootless engines: the job uses Docker on amd64. `docker.yml` also builds arm64, and has never run.
- An update from an older image on the same volume: the job replaces the container with one of the same image.
- Anything that calls the model: the job has no key.
- The image job's result, its build time and the image's size come after the push. They are in the unit's card and not
  here, because nothing may be committed after `green`.

## The full gate

On `87486fd2`, 2.85 GB free at the start:

```text
5783 passed, 12 skipped, 1 xfailed in 731.74s (0:12:11)
[ux] networkidle pre-drain: 2 stall(s) in 115 reach(es), 25.9 s waiting
223 passed, 5796 deselected in 726.60s (0:12:06)
gate --result: PASSED on this tree -- exit 0, failed step None
```

## The job's first run was red: the image could not be built

Pull request #303, CI run 51773069232, job 160054854927, commit `2c726655`. The required checks were green
(`ci_wait` exit 0). The image job failed after 38 s, in the build:

```text
/usr/local/lib/python3.13/site-packages/playwright/driver/node: error while loading shared libraries:
libatomic.so.1: cannot open shared object file: No such file or directory
```

This is not from this branch's changes. `pyproject.toml` allows any Playwright below 2.0, the image gets the newest
(1.66.1), and the `node` inside it needs a library the slim base image does not have. Read from the two Linux wheels, without
running them, `libatomic.so.1` is the only library that 1.66.1 needs and 1.60.0 (the version on this machine) does not.
Which release between them began to need it was not looked up.

**The fix, this unit's one fix round:** the `Dockerfile` installs `libatomic1` before Playwright runs. Red first:

```text
E   AssertionError: the Dockerfile does not install libatomic1
```

**What the failure had hidden** was tried here, in a plain folder with the image's exact package versions (61 of them, from
the job's log, less `sartor`): the index built in 53 s with 10,244 chunks; with the network blocked, the three
searches found 21, 20 and 20; the new Playwright made the same 45,044-byte PDF. That was on Windows, not in a container.

The job's last step, which prints the app's log after a failure, no longer adds a second error when there is no container.

`pip-audit` was red too. It is advisory, and its red was already known (the plan's answer 15); its log was not read here.

The second full gate, on `17fef32f`, 1.37 GB free at the start:

```text
5784 passed, 12 skipped, 1 xfailed in 850.45s (0:14:10)
[ux] networkidle pre-drain: 2 stall(s) in 115 reach(es), 26.7 s waiting
223 passed, 5797 deselected in 764.27s (0:12:44)
```
