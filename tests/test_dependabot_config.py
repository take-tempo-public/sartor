"""`.github/dependabot.yml` covers the Docker base image (item 218).

`Dockerfile` pins its base image by digest and its comment says Dependabot bumps
that digest. Until item 218 nothing did: `dependabot.yml` had no `docker`
ecosystem, so the comment described something that never happened. This test
holds the comment true: every directory with a tracked `Dockerfile` has a
weekly `docker` entry.
"""

from __future__ import annotations

import subprocess
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
CONFIG = REPO / ".github" / "dependabot.yml"


def _updates() -> list[dict]:
    return yaml.safe_load(CONFIG.read_text(encoding="utf-8"))["updates"]


def _dockerfile_dirs() -> set[str]:
    # Tracked files only, from the index: a tree walk would descend node_modules,
    # output/ and every venv to find one file.
    listed = subprocess.run(
        ["git", "ls-files", "--", "Dockerfile", "**/Dockerfile"],
        cwd=REPO,
        capture_output=True,
        text=True,
        check=True,
    ).stdout.splitlines()
    dirs = set()
    for name in listed:
        parent = Path(name).parent.as_posix()
        dirs.add("/" if parent == "." else "/" + parent)
    return dirs


def test_repo_has_a_dockerfile():
    # Guards the test below against passing vacuously.
    assert "/" in _dockerfile_dirs()


def test_every_dockerfile_directory_has_a_weekly_docker_entry():
    docker = {u["directory"]: u for u in _updates() if u["package-ecosystem"] == "docker"}
    for directory in _dockerfile_dirs():
        assert directory in docker, f"no docker entry for {directory}"
        assert docker[directory]["schedule"]["interval"] == "weekly"


def test_dockerfile_base_image_is_pinned_by_tag_and_digest():
    # Dependabot's docker ecosystem reads the tag beside the digest to know the
    # current version; a bare digest gives it nothing to compare against.
    text = (REPO / "Dockerfile").read_text(encoding="utf-8")
    froms = [line for line in text.splitlines() if line.startswith("FROM ")]
    assert froms, "Dockerfile has no FROM line"
    for line in froms:
        image = line.split()[1]
        assert ":" in image.split("@")[0] and "@sha256:" in image, line


def test_docker_entry_holds_the_python_version_line():
    # The first docker PR proposed 3.13 -> 3.15, grouped as "minor-patch", while CI tests
    # 3.11-3.13 and no PR check builds the image. A Python line change is a decision, made
    # by editing the Dockerfile; Dependabot only refreshes the pinned line.
    root = next(
        u for u in _updates() if u["package-ecosystem"] == "docker" and u["directory"] == "/"
    )
    ignored = {i["dependency-name"]: set(i["update-types"]) for i in root.get("ignore", [])}
    assert ignored.get("python") == {
        "version-update:semver-major",
        "version-update:semver-minor",
    }
