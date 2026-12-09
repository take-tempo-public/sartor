# Releasing Sartor — the one-time publishing setup, the rehearsal, and the tag

> **Purpose:** the maintainer runbook for publishing Sartor: the one-time console setup
> that CI can't do, a rehearsal on TestPyPI, and the recurring tag that fires both publish
> workflows. Moved out of the user install guide in Epic D sprint D3, because a first-time
> installer never needs it.
> **Audience:** `dev` — the maintainer (the console steps below are `[HUMAN]`: they need
> GitHub, PyPI, TestPyPI and GHCR console access).
> **Authoritative for:** the publishing prerequisites, the rehearsal and the release trigger.
> Versioning rules live in [`../governance/charter.md`](../governance/charter.md) (D-7); the
> release-cut checklist lives in [`RELEASE_ARC.md`](RELEASE_ARC.md) (Epic E); publication
> status is tracked in
> [`work/items/0099-install-docs-document-unpublished-paths.md`](work/items/0099-install-docs-document-unpublished-paths.md).

> **Status, re-verified 2026-12-08 (first verified 2026-09-02): nothing has been published,
> and neither workflow has ever run.** `git ls-remote --tags origin` returns no tags (the
> local tags `v0.2.0`–`v1.0.9` exist only in the maintainer's clone), `gh release list` is
> empty, and `gh run list` shows no run of `release.yml` or `docker.yml`. So everything
> below about what the workflows do is read from their files, not observed. Until a release
> happens, the container and PyPI sections of
> [`docs/user/install.md`](../user/install.md) describe an intended future state, and the
> source clone is the only working install.

## What the two workflows do

| How it is started | [`release.yml`](../../.github/workflows/release.yml) | [`docker.yml`](../../.github/workflows/docker.yml) |
|---|---|---|
| Push of one `v*` tag | builds, runs the install smoke, publishes to **PyPI** | builds both platforms and pushes the image to GHCR |
| Manual run, `target = testpypi` | builds, runs the install smoke, publishes to **TestPyPI** | not applicable |
| Manual run, default | builds and runs the install smoke; publishes nothing | builds both platforms; pushes nothing |

A manual run can never reach PyPI, and `latest` is applied to the image only for a final
release (a tag with no pre-release suffix). `tests/test_release_workflows.py` pins both.
Publishing uses **Trusted Publishing** (OIDC): no token is stored in the repo.

## One-time setup (`[HUMAN]`)

1. **TestPyPI** — [test.pypi.org](https://test.pypi.org) → *Your account → Publishing* → add
   a pending publisher: project `sartor`, owner `take-tempo-public`, repo `sartor`, workflow
   `release.yml`, environment `testpypi`. TestPyPI accounts are separate from PyPI accounts.
2. **PyPI** — [pypi.org](https://pypi.org) → *Your account → Publishing* → the same, with
   environment `pypi`. If the name `sartor` is already taken on either index, the pending
   publisher cannot be created; that was not checked from this repo.
3. **GitHub environments** — repo → *Settings → Environments* → create `testpypi` and `pypi`.
   On `pypi`, add yourself as a required reviewer, so a tag push waits for one click before
   anything is uploaded.
4. **GHCR** — after the first image push, set the package public and link it to the repo
   (org → Packages → package settings).

## Rehearse on TestPyPI first

A version number can never be reused on PyPI or on TestPyPI, even after a delete. Rehearse
with a pre-release version, and expect to spend one counter per attempt.

1. On a branch, set `version` in `pyproject.toml` to the next pre-release (for example
   `1.1.0a1`; the ladder is charter D-7) and land it through a pull request. The "Wheel build
   + install smoke" job in CI installs the built wheel into a fresh environment on that PR.
2. From the Actions tab, run **Release (PyPI)** on `main` with `target = testpypi`.
3. In a clean environment, install it from the practice index. TestPyPI does not carry most
   dependencies, so let pip fall back to PyPI for those:

   ```bash
   python -m pip install --index-url https://test.pypi.org/simple/ --extra-index-url https://pypi.org/simple/ sartor==1.1.0a1
   sartor --doctor
   ```

4. If it installs and starts, the same version can go to PyPI by tag (next section). If not,
   fix, bump the counter (`1.1.0a2`) and repeat.

## Each release

1. `version` in `pyproject.toml` is the release being cut, merged to `main`.
2. Tag that commit and push **that one tag by name**:

   ```bash
   git tag v1.1.0-alpha.1
   git push origin v1.1.0-alpha.1
   ```

   Never push every tag at once. This clone holds ten older local tags, and GitHub creates
   no workflow event when more than three tags are pushed together, so nothing would run. The
   tag is semver (`v1.1.0-alpha.1`); the package version is its PEP 440 form (`1.1.0a1`), and
   the workflow checks that the two agree.
3. Approve the `pypi` environment when the run asks.
4. Create the GitHub Release with notes (`release.yml` does not create one).

**A pre-release on PyPI is public.** `pip install sartor` skips pre-releases only when a
final release exists. Until `1.1.0` is published, an alpha is what a plain install gets.
