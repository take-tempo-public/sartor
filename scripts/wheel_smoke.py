"""Does the built wheel actually work once it is installed? (item 198)

`sartor --help` proves the entry point resolves and nothing else. This smoke proves the three
things a fresh install needs before any page can load, from OUTSIDE the source tree:

* the database can be created and migrated (`db.session.init_db`);
* the cover-letter shell the preview and the PDF read is present;
* the app factory builds and serves `/` and `/healthz`.

It also reads the package metadata and fails on a requirement with a direct URL, because
PyPI's upload server refuses those.

Two ways to run it:

    python -m scripts.wheel_smoke --installed     the package importable in THIS interpreter
    python -m scripts.wheel_smoke                 build a wheel from the checkout, unpack, check

`--installed` is what CI runs after `pip install dist/*.whl` in a fresh environment, from a
directory outside the repo. The bare form is what `tests/test_wheel_install.py` runs: it copies
the tracked files to a temporary directory (so no `build/` litter lands in the checkout), builds
there, unpacks the wheel and runs the same checks in a subprocess whose working directory is
outside the repo. It builds with `--no-build-isolation` so no network is needed; the price is
that `setuptools` must already be importable.

Stdlib only at import time: the checks import the app lazily, inside `run_checks`.
"""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import zipfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent

#: The only files allowed under `personas/` in a wheel besides `personas/bundled/`. A real
#: per-user upload directory sits beside it in a maintainer's checkout and must never ship.
PERSONAS_ALLOWED = frozenset({"personas/cover_letter.html"})


def run_checks(expect_root: Path | None = None) -> list[str]:
    """Run the install checks against whatever `db`, `config` and `app` import as.

    Returns the list of failures (empty means the install works). `expect_root`, when given,
    is the directory the modules must have been imported from: it stops the smoke from
    passing against the source checkout by accident.
    """
    failures: list[str] = []

    import db.session as db_session

    origin = Path(db_session.__file__).resolve()
    if expect_root is not None and expect_root.resolve() not in origin.parents:
        return [f"db.session was imported from {origin}, not from under {expect_root}"]

    try:
        db_session.init_db()
    except Exception as exc:
        failures.append(f"init_db failed: {type(exc).__name__}: {exc}")

    from config import Config

    shell = Config().cover_letter_shell
    if not shell.is_file():
        failures.append(f"cover-letter shell is missing: {shell}")

    if not failures:
        from app import create_app

        client = create_app().test_client()
        for path in ("/", "/healthz"):
            status = client.get(path).status_code
            if status != 200:
                failures.append(f"GET {path} returned {status}")
    return failures


def url_requirements(requires: list[str]) -> list[str]:
    """The requirement strings that carry a direct URL (`name @ url`)."""
    return [r for r in requires if " @ " in r.split(";", 1)[0]]


def _installed_requires() -> list[str]:
    from importlib.metadata import requires

    return list(requires("sartor") or [])


def wheel_requires(wheel: Path) -> list[str]:
    """`Requires-Dist` values from a wheel file's METADATA."""
    with zipfile.ZipFile(wheel) as zf:
        name = next(n for n in zf.namelist() if n.endswith(".dist-info/METADATA"))
        text = zf.read(name).decode("utf-8")
    prefix = "Requires-Dist: "
    return [line[len(prefix) :] for line in text.splitlines() if line.startswith(prefix)]


def stray_personas(wheel: Path) -> list[str]:
    """Files under `personas/` in the wheel that are neither bundled nor explicitly allowed."""
    with zipfile.ZipFile(wheel) as zf:
        names = zf.namelist()
    return sorted(
        n
        for n in names
        if n.startswith("personas/")
        and not n.startswith("personas/bundled/")
        and n not in PERSONAS_ALLOWED
    )


def _tracked_files() -> list[str]:
    out = subprocess.run(
        ["git", "ls-files", "-z"],  # noqa: S607 - `git` intentionally resolved from PATH
        cwd=REPO_ROOT,
        capture_output=True,
        check=True,
    ).stdout
    return [p for p in out.decode("utf-8").split("\0") if p]


def build_wheel(work: Path) -> Path:
    """Copy the tracked files to `work/src`, build a wheel into `work/dist`, return its path."""
    src, dist = work / "src", work / "dist"
    for rel in _tracked_files():
        source = REPO_ROOT / rel
        if not source.is_file():
            continue  # deleted in the working tree but not yet committed
        target = src / rel
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    dist.mkdir(parents=True, exist_ok=True)
    cmd = [sys.executable, "-m", "pip", "wheel", str(src), "--no-deps", "--no-build-isolation"]
    cmd += ["--quiet", "-w", str(dist)]
    subprocess.run(cmd, check=True, cwd=work)  # noqa: S603 - fixed argv, no shell
    wheels = sorted(dist.glob("sartor-*.whl"))
    if len(wheels) != 1:
        raise RuntimeError(f"expected one sartor wheel in {dist}, found {[w.name for w in wheels]}")
    return wheels[0]


def check_unpacked(wheel: Path, work: Path) -> list[str]:
    """Unpack `wheel` and run `run_checks` against it in a subprocess outside the repo."""
    site, home, cwd = work / "site", work / "home", work / "cwd"
    for d in (site, home, cwd):
        d.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(wheel) as zf:
        zf.extractall(site)
    code = (
        "import json, sys\n"
        "from pathlib import Path\n"
        "sys.path.insert(0, sys.argv[1])\n"
        "from scripts.wheel_smoke import run_checks\n"
        "print('WHEEL_SMOKE=' + json.dumps(run_checks(Path(sys.argv[1]))))\n"
    )
    env = {**os.environ, "SARTOR_HOME": str(home), "SARTOR_NO_BROWSER": "1"}
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    env.pop("PYTHONPATH", None)
    proc = subprocess.run(  # noqa: S603 - this interpreter, a literal program, no shell
        [sys.executable, "-c", code, str(site)],
        cwd=cwd,
        env=env,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    for line in proc.stdout.splitlines():
        if line.startswith("WHEEL_SMOKE="):
            return [str(f) for f in json.loads(line.removeprefix("WHEEL_SMOKE="))]
    tail = (proc.stderr or proc.stdout).strip().splitlines()[-6:]
    return [f"the check process exited {proc.returncode} with no result: " + " | ".join(tail)]


def smoke_from_checkout() -> list[str]:
    """Build, unpack and check. Returns every failure found."""
    with tempfile.TemporaryDirectory(prefix="sartor-wheel-smoke-") as tmp:
        work = Path(tmp)
        wheel = build_wheel(work)
        failures = [
            f"requirement with a direct URL: {r}" for r in url_requirements(wheel_requires(wheel))
        ]
        failures += [f"unexpected file under personas/: {n}" for n in stray_personas(wheel)]
        failures += check_unpacked(wheel, work)
    return failures


def main(argv: list[str] | None = None) -> int:
    """Entry point. Exit 0 when the install works, 1 with one line per failure otherwise."""
    parser = argparse.ArgumentParser(description="Check that the built wheel works once installed.")
    parser.add_argument(
        "--installed",
        action="store_true",
        help="check the package importable in this interpreter instead of building one",
    )
    args = parser.parse_args(argv)

    if args.installed:
        if (Path.cwd() / "pyproject.toml").is_file():
            print(
                "wheel_smoke: run --installed from a directory outside the source tree",
                file=sys.stderr,
            )
            return 2
        os.environ.setdefault("SARTOR_NO_BROWSER", "1")
        with tempfile.TemporaryDirectory(prefix="sartor-wheel-home-") as home:
            os.environ["SARTOR_HOME"] = home
            failures = [
                f"requirement with a direct URL: {r}"
                for r in url_requirements(_installed_requires())
            ]
            failures += run_checks()
    else:
        failures = smoke_from_checkout()

    for failure in failures:
        print(f"wheel_smoke: FAIL: {failure}", file=sys.stderr)
    if not failures:
        print(
            "wheel_smoke: OK (database set up, cover-letter shell present, / and /healthz served)"
        )
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
