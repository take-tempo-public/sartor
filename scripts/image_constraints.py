"""Rebuild `image-constraints.lock` from the log of a CI image build (item 255).

    python -m scripts.image_constraints <run id>

The container image installs exactly the versions in that file, so the same commit installs the
same Python packages later. Nothing runs this script automatically.

**To move to newer versions,** a build has to choose them first, and a build that uses the file
only repeats it. So, on a branch: delete the pins to move (or all of them), open a pull request, let
the job `Container image: build, start, PDF, data` finish, and run this with that run's id. The
job is red at that point, because it refuses an image holding a package the file does not name. Its
log still has the versions, which is all this reads.

Not pinned: `setuptools` and `wheel`, which pip fetches into a temporary build folder. The log does
not name their versions and they are not in the image.

Stdlib only: `tests/image_check.py` imports `read_pins` on a CI runner with nothing installed.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

CONSTRAINTS = Path(__file__).resolve().parent.parent / "image-constraints.lock"
#: The job's name in `.github/workflows/ci.yml`; a test holds the two together.
IMAGE_JOB = "Container image: build, start, PDF, data"
#: Installed from the source tree, so it has no version to pin.
APP = "sartor"

_INSTALLED = re.compile(r"Successfully installed (.+)")
_PIP_KEPT = re.compile(r"Requirement already satisfied: pip in \S+ \(([^)]+)\)")


class ConstraintsError(Exception):
    """The log or the file is not what this script can use."""


def canonical(name: str) -> str:
    """The one spelling of a package name (PEP 503): pip prints `Pillow` and `pydantic_core`."""
    return re.sub(r"[-_.]+", "-", name).lower()


def read_pins(path: Path = CONSTRAINTS) -> dict[str, str]:
    """The file's versions by canonical name. Any line that is not `name==version` is refused."""
    pins: dict[str, str] = {}
    for raw in path.read_text("utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        found = re.fullmatch(r"([A-Za-z0-9._-]+)==([A-Za-z0-9.!+]+)", line)
        if not found:
            raise ConstraintsError(f"{path.name}: not an exact version: {line!r}")
        name = canonical(found[1])
        if name in pins:
            raise ConstraintsError(f"{path.name}: {name} is there twice")
        pins[name] = found[2]
    return pins


def pins_from_log(log: str) -> dict[str, str]:
    """Every version the image build installed, `pip` included and the app itself left out."""
    pins: dict[str, str] = {}
    # The base image's own pip, for a build in which it was already the pinned one. The
    # "Successfully installed pip-…" line of an upgrade then replaces it below.
    if kept := _PIP_KEPT.search(log):
        pins["pip"] = kept[1]
    app_seen = False
    for found in _INSTALLED.finditer(log):
        for word in found[1].split():
            name, _, version = word.rpartition("-")
            if canonical(name) == APP:
                app_seen = True
            else:
                pins[canonical(name)] = version
    if not app_seen:
        raise ConstraintsError(f"the log has no line that installs {APP}; did the build get there?")
    if "pip" not in pins:
        raise ConstraintsError("the log does not say which pip the build used")
    return pins


def render(pins: dict[str, str], source: str) -> str:
    """The file's text."""
    head = (
        "# The exact package versions the container image installs (item 255). The Dockerfile's",
        "# pip commands read this file; a source install does not.",
        f"# Written by scripts/image_constraints.py from {source}.",
        "# That script says how to move to newer versions. The name ends in .lock because",
        "# Dependabot reads every .txt here as a requirements file, and keeping this one current",
        "# automatically is undecided (item 171).",
    )
    return "\n".join([*head, *(f"{name}=={pins[name]}" for name in sorted(pins))]) + "\n"


def _gh(*args: str) -> str:
    done = subprocess.run(  # noqa: S603 - fixed program, no shell
        ["gh", *args],  # noqa: S607 - gh is found on PATH, as in ci_wait
        capture_output=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    if done.returncode != 0:
        raise ConstraintsError(f"gh {args[0]} exited {done.returncode}: {done.stderr.strip()}")
    return done.stdout


def fetch_log(run_id: str) -> tuple[str, str]:
    """The image job's log in one CI run, and the words that say where it came from."""
    jobs = json.loads(_gh("run", "view", run_id, "--json", "jobs"))["jobs"]
    ids = [str(job["databaseId"]) for job in jobs if job["name"] == IMAGE_JOB]
    if len(ids) != 1:
        raise ConstraintsError(f"run {run_id} has {len(ids)} jobs named {IMAGE_JOB!r}, not 1")
    return _gh("run", "view", "--job", ids[0], "--log"), f"CI run {run_id}, job {ids[0]}"


def main(argv: list[str] | None = None) -> int:
    """Rewrite the file. It is left alone when the log cannot be used."""
    parser = argparse.ArgumentParser(description="Rebuild image-constraints.lock (item 255).")
    parser.add_argument("run_id", help="a CI run whose image job got through the install")
    args = parser.parse_args(argv)
    try:
        log, source = fetch_log(args.run_id)
        pins = pins_from_log(log)
    except ConstraintsError as exc:
        print(f"image_constraints: FAIL: {exc}", file=sys.stderr)
        return 1
    CONSTRAINTS.write_text(render(pins, source), encoding="utf-8", newline="\n")
    print(f"image_constraints: wrote {len(pins)} versions to {CONSTRAINTS.name}, from {source}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
