```toml
schema = 1
id = 255
kind = "item"
title = "The container image takes the newest package versions at build time, so the same commit can stop building"
status = "watching"
decision_owner = "agent"
branches = ["chore/run-k1-install"]
refs = [
  "Dockerfile",
  "pyproject.toml",
  "docs/dev/diagnosis/run-k1-install/imagecheck.md",
  "docs/dev/work/items/0171-dependabot-merge-policy-and-major-bumps.md",
]
summary = "The image installs from pyproject's ranges, no lock. A newer Playwright had already broken the build."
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
