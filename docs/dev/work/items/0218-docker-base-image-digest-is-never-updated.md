```toml
schema = 1
id = 218
kind = "item"
title = "The Docker base image digest is never updated: dependabot.yml has no docker entry"
status = "closed"
decision_owner = "user"
branches = ["chore/board-picks-sweep", "chore/run-loop-2026-12-19"]
refs = [
  "Dockerfile:27-30",
  ".github/dependabot.yml",
  "docs/dev/work/items/0200-ci-gaps-found-in-the-release-readiness-review.md",
  "docs/dev/work/items/0171-dependabot-merge-policy-and-major-bumps.md",
]
summary = "Dockerfile says Dependabot bumps the base digest; dependabot.yml has no docker ecosystem, so nothing does."
verified_by = [
  "tests/test_dependabot_config.py",
  "PR #280 (dependabot/docker/python-168d3a5): Dependabot's first digest refresh from the docker entry",
]
resolution = "dependabot.yml has a weekly docker entry holding the 3.13 line (#276, #279), and Dependabot opened its first digest bump from it (PR #280)."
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

### 2026-12-15 -- built on `chore/dependabot-docker-entry` (run loop-2026-12-15, unit c-218)

Owner's pick (2026-12-15): "docker entry, weekly (Recommended)".

- **Re-observed on `main` at `003aed45`:** `Dockerfile:27-29` still said the tag "lets Dependabot bump the digest", and
  `.github/dependabot.yml` still had only `pip`, `github-actions` and `npm`. Item 200's 2026-12-08 observation held.
- **Built:** a weekly `docker` entry for `/` in `dependabot.yml`, with the other entries' PR limit (5) and
  minor/patch group. The Dockerfile comment now names that entry; it also said "trailing tag comment", but the tag is
  part of the image reference, not a comment, so that wording was corrected too, within the same three lines so no `Dockerfile:N` cite elsewhere moves.
  The `dependabot.yml` comment says how Dependabot groups a digest refresh or a tag bump was not verified. `docs/governance/enforcement.md`'s
  E-2 row lists `docker` among the ecosystems.
- **Held by:** `tests/test_dependabot_config.py`, which had no predecessor (no test or check read `dependabot.yml`).
  It was red before the entry; four mutations (interval, directory, a bare digest, an empty file list) each failed it.
- **Not seen:** Dependabot's own parse of the new entry and its first docker PR happen only on GitHub after merge.
  No PR check builds the image, so a base image bump stays untested until `docker.yml` runs (item 171).
- **Status:** left `open` for the owner (`decision_owner = "user"`). The PR number is in the run log entry for c-218.

### 2026-12-15 -- the first docker PR, and an `ignore` for the Python line (`chore/dependabot-python-minor-ignore`)

Owner's direction (2026-12-15): "yes, do the Dependabot python minor-version ignore".

- **Seen:** PR #277, opened after #276 merged: `bump python from 3.13-slim to 3.15-slim in the docker-minor-patch group`.
  Its commit records `dependency-name: python`, `dependency-group: docker-minor-patch` and no `update-type`. CI tests
  3.11 to 3.13.
- **Built:** the `docker` entry ignores `python` semver-major and semver-minor, so only the pinned 3.13 line is left to
  refresh. Held by `test_docker_entry_holds_the_python_version_line` (red first).
- **Not verified:** that Dependabot classes a docker tag change as semver-minor; GitHub's docs did not settle it. If #277
  is not withdrawn after the merge, a `versions: [">= 3.14"]` ignore is the fallback. Status unchanged.

### 2026-12-15 -- watching, by the owner's pick (`chore/run-brief-loop-2026-12-16`)

Asked at the scope sitting for run `loop-2026-12-16` (session `0c15a064`, question dialog). The owner: "Watching (Recommended)". The entry is built and merged (#276), the Python line is held (#279), and #277 (python 3.15) was closed 2026-12-16T04:02Z (`gh pr view 277`). What is left can only come with time: confirm, in a few weeks, that Dependabot opens a digest refresh for the pinned 3.13 line. Status `open` to `watching`.

### 2026-12-20 -- the owner's picks of 2026-12-18 recorded (run `loop-2026-12-19`, unit `picks`)

Quoted from `docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, which quotes each pick as saved on the decisions page; the page itself was not read here. "(rec.)" marks a pick the doc lists as matching the card's recommendation. No status change in this unit.

- `a1-b-fixed` (round 1, "The owner's picks, 2026-12-18"): "Close all" (rec.). This item is on the card's list ("Close as already fixed").
- **Run:** A1, close as fixed (unit `closes`), per the revised run sequence ("The program as revised, 2026-12-18 (current)").

### 2026-12-20 -- closed (run `loop-2026-12-19`, unit `closes`)

The owner's pick `a1-b-fixed`: "Close all" (`docs/dev/diagnosis/alpha-readiness-program-2026-12-17.md`, "Close as already fixed"; recorded on this item by unit `picks`). Re-read at `223050db`. Where a bullet says the test fails, that was run with the fix mutated out in memory (the repo untouched). Evidence: `docs/dev/diagnosis/run-loop-2026-12-19/closes.md`, "Item 218".

- With the docker entry removed from a copy of the config, 2 of the 4 tests fail.
- Newly seen (the 2026-12-15 entry listed it as not seen): `gh pr view 280`, `chore(deps): bump python from eb43ff1 to 168d3a5`, author `app/dependabot`, opened 2026-12-16T04:02:41Z, `OPEN`. Not merged here; this run makes no Dependabot merge.
- Still not seen: an image built from a bumped base. No PR check builds one (item 171).
- `decision_owner = "user"`: closed on the owner's pick quoted above.
