```toml
schema = 1
id = 218
kind = "item"
title = "The Docker base image digest is never updated: dependabot.yml has no docker entry"
status = "open"
decision_owner = "user"
branches = ["chore/board-picks-sweep"]
refs = [
  "Dockerfile:27-30",
  ".github/dependabot.yml",
  "docs/dev/work/items/0200-ci-gaps-found-in-the-release-readiness-review.md",
  "docs/dev/work/items/0171-dependabot-merge-policy-and-major-bumps.md",
]
summary = "Dockerfile says Dependabot bumps the base digest; dependabot.yml has no docker ecosystem, so nothing does."
```

Split out of item 200 (point 3) on the owner's pick of 2026-12-13: "Split into three items".

**Observed 2026-12-08 on `main` at `14b3352` (item 200's observation, not re-checked today):** `Dockerfile:27-29`
says Dependabot will bump the base image digest, and `.github/dependabot.yml` has no `docker` ecosystem entry. So the
comment describes something that does not happen, and the pinned digest stays where it was set.

**For the owner:** add the `docker` ecosystem to `dependabot.yml` (one more class for item 171's policy table: a
base image bump is exercised by `docker.yml`, which no PR check runs), or correct the comment and bump by hand
before each release.

## Updates

### 2026-12-13 -- filed on `chore/board-picks-sweep`

Filed from item 200's point 3. Nothing built.
