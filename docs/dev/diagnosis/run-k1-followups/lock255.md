# Run k1-followups, unit lock255

Branch `chore/run-k1-followups`. The run's brief is `docs/dev/diagnosis/run-k1-followups.md`.

## What was done

- **`image-constraints.lock`**: the 61 exact versions, pip included, that the newest green image job on `main` installed
  (CI run 51840452833, job 160269757038, commit `0f0bdf99`). Written by the script below from that job's log. A separate
  reading of the same log gave the same 61.
- **`Dockerfile`**: both `pip install` commands read that file.
- **`scripts/image_constraints.py <run id>`** rebuilds the file from a CI run's log. Nothing runs it automatically.
- **The image job now also compares** every package in the built image with the file, and fails on one that is not pinned at
  that version. No local test can see what pulls in what, so this is the check for the packages Sartor does not name
  itself. A local test checks the ones `pyproject.toml` names, each inside its range.
- Small changes the new file needed: a line-ending rule in `.gitattributes`, its class in `scripts/wiki_relevance.py`, and the
  comment in `.github/dependabot.yml` that said no such file exists. Dependabot's settings are unchanged.

**Why the name ends in `.lock`:** Dependabot reads every `.txt` or `.in` file in the root, or one folder down, whose
contents look like requirements (`req_txt_and_in_files` in dependabot-core's `python/shared_file_fetcher.rb`, read
2026-12-25). A `.txt` would have started weekly pull requests against the file, which is the owner's question (item 171).

**Moving to newer versions takes a build that chooses them.** A build that uses the file only repeats it. So: delete the
pins to move, open a pull request, let the image job finish (red, because of the new comparison), then run the script with
that run's id. The script's first lines say the same.

## Red first

`tests/test_image_check.py` with the script written and nothing else changed: 13 failed, 5 errors, 26 passed.

```text
E   AssertionError: RUN python -m pip install --upgrade pip
E   FileNotFoundError: [Errno 2] No such file or directory: '...image-constraints.lock'
```

With the file in place and its numpy line taken out:

```text
E     Left contains one more item: 'numpy>=1.24,<2.5: pinned None'
```

## Seen on this machine, without a container

- `pip install --dry-run` for Python 3.13 on Linux, with `pyproject.toml`'s dependencies and these 61 versions, resolves for
  both amd64 and arm64, wheels only. It named the same 60 packages plus `colorama`, which pip adds on Windows only.
- pip stops with `ResolutionImpossible` when a pin is outside a range. It does not ignore the pin.
- `tests/image_check.py` still imports with the standard library alone, as its CI job needs.

## Refusals

- `block-doubled-backslash` refused one long shell command. Its message names the Write tool, and that was used.
- `require-consumer-enumeration` refused the commit: `scripts/wiki_relevance.py` is gated, and this unit had edited it with a
  script run in the shell, which `run-unit-orientation.md` §3 forbids. The edit was reverted, the dossier
  `docs/dev/blast-radius/run-k1-followups.md` was written, and the line was added again with the Edit tool. The plan had not
  foreseen a gated file: a new file in the root needs a line there.
- The one-time pause on the first Write (item 87) fired once; the call was re-run.

## Not seen

- **No image was built with this file.** The image job on the close-out's pull request is the first build, and the first run of
  the new comparison. If the comparison names a package the base image brings itself, that is a line to add to the file.
- `setuptools` and `wheel`, which pip fetches for the build step, are not pinned: the log does not give their versions. The apt
  packages are not pinned either.
- arm64 was resolved, not built.

## The gate

A fast gate; its result is in this unit's card, because nothing may be committed after it.
