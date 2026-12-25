# Releasing Sartor — what is left to build, the one-time setup, and the tag

> **Purpose:** the maintainer runbook for publishing Sartor: what must change before the first
> tag, the console steps CI can't do, and what each release takes.
> **Audience:** `dev` — the maintainer (the steps marked `[HUMAN]` need GitHub and GHCR,
> GitHub's container registry, console access).
> **Authoritative for:** the publishing prerequisites, the rehearsal and the release trigger.
> Versioning rules live in [`../governance/charter.md`](../governance/charter.md) (D-7); the
> release-cut checklist lives in [`RELEASE_ARC.md`](RELEASE_ARC.md) (Epic E); what a starter does
> is in [starters](starters.md); publication status is tracked in
> [`work/items/0099-install-docs-document-unpublished-paths.md`](work/items/0099-install-docs-document-unpublished-paths.md).

> **Status: nothing has been published, and no tag may be pushed yet.** Neither publish workflow
> had ever run, and the remote had no tags, when this was last checked (2026-12-08). So
> everything below about what the workflows do is read from their files, not observed.

## Before the first tag

A release is one thing: **the container image on GHCR, and the starters on the GitHub release that
fetch it** (owner's decision, 2026-12-18, item 145). PyPI (the Python package index) is not used: the
name `sartor` there belongs to another project.

The workflows do not match that yet. A pushed `v*` tag starts both:

| Workflow | What a tag does today | What must change first |
|---|---|---|
| [`release.yml`](../../.github/workflows/release.yml) | builds the wheel, then **tries to publish it to PyPI** | the `publish` and `publish-testpypi` jobs go; a job attaches both files in [`starters/`](../../starters/) and their checksums to the GitHub release |
| [`docker.yml`](../../.github/workflows/docker.yml) | builds amd64 and arm64 and pushes the image | nothing |

**Change `release.yml` only with the owner present**, together with
[`tests/test_release_workflows.py`](../../tests/test_release_workflows.py), which pins its PyPI and
TestPyPI jobs. Until that is on `main`, a tag would try to publish to PyPI and leave the
[install guide's](../user/install.md) pasted line with nothing to download.

Also still to be seen, each for the first time: an install on a real Windows machine from a
locally built image (`SARTOR_IMAGE`, [starters](starters.md#version-and-image)), and the arm64
image, which no CI job builds.

## One-time setup (`[HUMAN]`)

**GHCR, after the first image push:** set the package public and link it to the repo
(org → Packages → package settings). A new package is private, and until it is public every
starter ends with `Sartor could not be downloaded`.

There is nothing to set up on PyPI or TestPyPI.

## Rehearse without publishing

- **The image:** from the Actions tab, run **Container image (GHCR)** by hand on `main`. It builds
  both platforms and pushes nothing. CI already builds, starts and checks the amd64 image on every
  pull request.
- **The starters:** CI runs their tests on Windows, macOS and Linux with a stand-in engine. The
  script itself can be fetched from the branch's raw address, which tries the pasted line but
  not the release's address or the image's download.
- **Release (PyPI)**, run by hand with its default target, builds the wheel and publishes nothing. Do
  not choose `testpypi`: there is no project there for it.

## Each release

1. **Change the version in four files, in one pull request.** Tests fail when one is forgotten.

   | File | Form |
   |---|---|
   | `pyproject.toml`, `version` | `1.1.0a1` |
   | `starters/sartor-windows.ps1`, `$Version` | `1.1.0-alpha.1` |
   | `starters/sartor-unix.sh`, `VERSION` | `1.1.0-alpha.1` |
   | `docs/user/install.md`, the address in both pasted lines | `v1.1.0-alpha.1` |

   Merging it publishes the guide, so its lines find nothing until step 4 is done. Go on without
   a long pause.
2. **Tag that commit and push that one tag by name:**

   ```bash
   git tag v1.1.0-alpha.1
   git push origin v1.1.0-alpha.1
   ```

   Never push every tag at once. This clone holds ten older local tags, and GitHub creates
   no workflow event when more than three tags are pushed together, so nothing would run. The
   tag is semver (`v1.1.0-alpha.1`); the package version is its PEP 440 form (`1.1.0a1`), and
   the workflow checks that the two agree.
3. **Wait for both workflows.** The image must be there before anyone can use a starter.
4. **Check the GitHub release:** it has notes, both starters and their checksums, and is marked as a
   pre-release when it is one.
5. **Paste the guide's line** on a computer without Sartor.

**Every address names an exact version.** GitHub's "latest release" leaves pre-releases out, and
`docker.yml` gives a pre-release no `latest` tag, so neither finds an alpha.

**On the first release,** take the "Not published yet" notes out of
[`docs/user/install.md`](../user/install.md), and from its list "What has not been tried yet" what
has been seen by then.
