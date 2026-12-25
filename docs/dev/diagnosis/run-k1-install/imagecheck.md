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
