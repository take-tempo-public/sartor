```toml
schema = 1
id = 99
kind = "item"
title = "install.md documents two distribution paths that have never been published"
status = "blocked"
blocked_on = "item 3: the owner-only GitHub settings that publishing needs (owner's pick, decisions page, 2026-12-13)"
decision_owner = "agent"
branches = [
  "feat/install-onboarding-preflight","docs/container-persistence-guidance"]
depends_on = [3]
refs = [
  "docs/install.md:40-71",
  ".github/workflows/docker.yml:12-15",
  ".github/workflows/release.yml",
  "docs/dev/work/items/0003-human-github-toggles.md",
]
summary = "install.md documents a GHCR image and a PyPI wheel that have never been published; every documented path fails."
```

**Found during a live macOS install by a non-maintainer** (2026-09-02). `docs/install.md`
presents `docker run ghcr.io/take-tempo-public/sartor` as "the lowest-friction path" and a
PyPI wheel as the alternative. Neither artifact exists.

**Verified, not inferred** (all four checks run 2026-09-02 with `gh` authenticated, against
a working tree whose other workflows show recent runs):

- `git ls-remote --tags origin` returns **nothing**. All ten local tags (`v0.2.0`
  through `v1.0.9`) exist only in the maintainer's clone.
- `.github/workflows/docker.yml` and `release.yml` both trigger on
  `push: tags: ["v*"]`. Neither has ever run — `gh run list --workflow=` is empty for both.
- `gh release list` is empty.

**Consequence.** A user following the install doc today fails at the first command on any
operating system. The container path fails with a manifest error; the pip path fails with
"no matching distribution". The doc describes an intended future state in the present tense,
with no indication that these are unreleased.

**Distinct from item 3.** Item 3 tracks the owner-only GitHub toggles that gate publication
(and its "repo rename" half is now stale — the remote *is* `take-tempo-public/sartor`).
This item is about the **documentation** asserting availability regardless of whether those
toggles are ever flipped. Both need to be true before install.md is honest; only one is an
agent's to fix.

**Proposed fix.** Until a tag is pushed and both workflows are green, install.md's container
and pip sections need an unmissable pre-release marker, and the source-clone path — the only
one that works today — needs to be documented as the current install method rather than a
developer footnote.

## Updates

### 2026-09-02 — filed from a live macOS install session

Found only because a user got far enough to attempt an install. The macOS version floor
(item 100) blocked the container path first and masked this one; had that user been on a
supported macOS, the image pull would have failed instead.

### 2026-09-03 — documentation half landed; item deliberately kept open

`feat/install-onboarding-preflight` fixed the documentation defect this item
describes. `docs/install.md`'s container and PyPI sections now carry an
unmissable pre-release marker citing the four verification checks; the source
clone is promoted from developer footnote to "the path that works today"; and
the maintainer section states the publication status outright. `README.md`
asserted the same availability — it is the front door, so it was corrected in
the same commit rather than left misleading.

**The item stays `open` by owner decision (2026-09-03).** The stricter reading
was chosen over closing on the docs alone: install.md being *honest* is not the
same as the documented paths *working*, and this item closes only when a version
tag is pushed and both publish workflows are green. That work is gated on item 3
(owner-only GitHub console settings), which this item already depends on.

Nothing further is owed from an agent here until an artifact is published.

### 2026-09-29 — maintainer section moved out of the user guide (`feat/user-docs`, Epic D D3)

The one-time publishing setup this item's closure depends on moved from
`docs/user/install.md` to [`docs/dev/releasing.md`](../../releasing.md), since a first-time
installer never needs it. The install guide's pre-release warnings stay, and they now link
there. Re-verified the same day: `git ls-remote --tags origin` returns 0 lines,
`gh release list` is empty, and `gh run list --workflow=release.yml` shows no runs. The
item's state is unchanged.

### 2026-12-08 — the wheel itself was broken; fixed on `fix/wheel-install` (item 198)

A wheel built from `main` at `14b3352` could not set up its database and would have been refused by
PyPI (item 198). So "push a tag and both workflows go green" would not have produced a working
install. Re-verified the same day: `git ls-remote --tags origin` returns 0 lines and `gh release list`
is empty. This item's state is unchanged.

### 2026-12-08 — the runbook was wrong in two ways; rewritten (`chore/release-rehearsal-path`)

`docs/dev/releasing.md` still told the maintainer to delete a `GATE` step that `release.yml` no
longer has, and to push every tag at once, which with ten older local tags makes GitHub create no
workflow event at all. It now describes a TestPyPI rehearsal first and a single named tag.
`release.yml` could also have published to PyPI from any manual run; it can't now
(`tests/test_release_workflows.py`). Neither workflow has been executed, so this item stays open.

### 2026-12-13 -- the owner's pick on the decisions page (`chore/board-picks-sweep`)

Owner, decisions page, saved 2026-12-13 11:23 UTC: "Mark blocked on item 3". Owner, question dialog, 2026-12-13, on the picks saved after the session began: "Record all, do status changes (Recommended)". Done: status is now `blocked`, `blocked_on` item 3 (it already depended on item 3).
