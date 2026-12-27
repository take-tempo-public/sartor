```toml
schema = 1
id = 255
kind = "item"
title = "The container image takes the newest package versions at build time, so the same commit can stop building"
status = "closed"
decision_owner = "agent"
branches = ["chore/run-k1-install", "chore/run-k1-followups", "chore/run-b-evalprep"]
refs = [
  "Dockerfile",
  "pyproject.toml",
  "docs/dev/diagnosis/run-k1-install/imagecheck.md",
  "docs/dev/diagnosis/run-k1-followups/lock255.md",
  "docs/dev/work/items/0171-dependabot-merge-policy-and-major-bumps.md",
]
summary = "The image now installs the exact Python versions in image-constraints.lock. Keeping them current is item 171."
resolution = "Both pip installs in the Dockerfile read image-constraints.lock, and the required image job fails on any package the file does not pin."
verified_by = [
  "CI run 51883709897 (pull request #304), job `Container image: build, start, PDF, data`",
  "tests/test_image_check.py",
]
```

## Observed

- The image job's first run (CI run 51773069232, 2026-12-25) could not build the image. `pyproject.toml` allows any
  Playwright below 2.0, the build took 1.66.1, and its `node` needs `libatomic.so.1`, which the slim base image lacks.
  Nothing on the branch had caused it. Fixed by installing `libatomic1`.
- `Dockerfile` runs `pip install -e .` with no lock or constraints file.

**What catches it now:** the job `Container image: build, start, PDF, data` builds without a cache on every pull request.
A new package version is noticed at the next pull request, not before. A release image could still hold versions that no
check has seen, if one comes out between the last pull request and the tag.

**What would close it:** the image installs from a list of exact versions that something keeps current, or a written
decision that the pull-request check is enough. Not weighed here.

## Updates

### 2026-12-25 — the image installs exact versions (run k1-followups, unit lock255)

The owner chose a "Constraints file from CI". `image-constraints.lock` holds the 61 versions the last green image job on `main`
installed (CI run 51840452833), and both `pip install` commands in the `Dockerfile` read it. `tests/test_image_check.py` fails when
one stops reading it, or when a package `pyproject.toml` names is missing from it. The image job fails when the image holds any
package the file does not pin at that version. `scripts/image_constraints.py` rebuilds the file; nothing runs it automatically.

Still open: no image has been built with the file yet. The run's pull request is the first. `setuptools`, `wheel` and the apt
packages are not pinned. Nothing keeps the file current, which is item 171's question.

### 2026-12-26 — closed: an image was built with the file (run b-evalprep, unit records)

Pull request #304 merged on 2026-12-26 as `9cdf7689`. Its image job (CI run 51883709897, job 160408855098) passed. The log
shows the build step running `pip install --constraint image-constraints.lock -e .`, and `tests.image_check` ending
"check OK", which includes the comparison of every installed package with the file.

The run's two choices that the plan had not named, that comparison and the `.lock` ending, were put to the owner. Answer,
question dialog, 2026-12-25: "Both stand (Recommended)" (quoted from `docs/dev/diagnosis/run-b-evalprep.md`).

**Not covered by this closure:** `setuptools`, `wheel` and the apt packages are still not pinned, so a change in one of
those could still stop a build. Who keeps the file current is recorded on item 171.
