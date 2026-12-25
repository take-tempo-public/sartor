"""Set up the stand-in engine for one test, and read back what a starter did with it.

    engine = StandIn(tmp_path)
    engine.fail("pull", words="no route to host")
    done = subprocess.run([...the starter...], env=engine.env("sh"), input=b"n\n", ...)
    assert engine.steps() == ["info", ...]
    engine.close()

`env()` hides this computer from the starter: its own settings, Documents and desktop folders, no API
key, and a trap named `podman` and `docker` first on the `PATH`, so a starter that goes looking on
its own never reaches a real engine. `trapped()` says whether one did.
"""

from __future__ import annotations

import hashlib
import itertools
import json
import os
import re
import shutil
import socket
import sys
from pathlib import Path
from typing import Any, NoReturn

import pytest

from tests.starters import contract
from tests.starters.engine import port_taken, wait_until

#: Not key-shaped, for the reason `tests/test_setup_api_key.py` gives.
SECRET = "placeholder-credential-value"

_TRAP = "import sys; open(sys.argv[1], 'a').write('called '); sys.exit(97)"

#: `fail()` takes these besides the page's steps.
APP_EXITS = "app-exits"
HEALTHZ = "healthz"
EMPTY_COPY = "empty-copy"


def cannot_run(reason: str) -> NoReturn:
    """Skip the test, or fail it in the CI job that is there to run it: all skipped is green too."""
    if os.environ.get("SARTOR_TESTS_MUST_RUN"):
        pytest.fail(f"this job must run the starter: {reason}")
    pytest.skip(reason)


def posix_shell() -> str | None:
    """A POSIX shell. On Windows, `dash` or else `sh` beside Git, never WSL's."""
    if os.name != "nt":
        return shutil.which("sh")
    git = shutil.which("git")
    folders = [p / "usr" / "bin" for p in Path(git).resolve().parents] if git else []
    found = [folder / name for folder in folders for name in ("dash.exe", "sh.exe")]
    return next((str(p) for p in found if p.is_file()), None)


def bind(sock: socket.socket, host: str, port: int) -> None:
    """Take `port`, also when an earlier test's closed connections still wait on it.

    macOS and Linux keep those for up to a minute. Windows does not need the option, and there it
    would let two programs have one port.
    """
    if os.name != "nt":
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((host, port))


_blocks = itertools.count()


def port_block() -> int:
    """A free port, with the 24 after it left to this test: a starter moves on to the next ones.

    Not a port the system picks. Windows hands those out in a row (seen 2026-12-25), so the port
    after one test's is the one a test beside it was just given. These lie below the ranges that
    Windows, macOS and Linux pick from, and each xdist worker has its own 500.
    """
    worker = re.search(r"[0-9]+$", os.environ.get("PYTEST_XDIST_WORKER", ""))
    first = 20000 + 500 * (int(worker[0]) % 25 if worker else 0)
    for _ in range(20):
        port = first + 25 * (next(_blocks) % 20)
        with socket.socket() as sock:
            try:
                bind(sock, "127.0.0.1", port)
            except OSError:
                continue
            return port
    raise AssertionError(f"no free port between {first} and {first + 499}")


def _write_program(folder: Path, name: str, command: list[str]) -> tuple[Path, Path]:
    """`name` for `sh` and `name.cmd` for Windows; each runs `command` with its arguments added."""
    root = contract.REPO_ROOT
    as_cmd = folder / f"{name}.cmd"
    quoted = " ".join(f'"{part}"' for part in command)
    as_cmd.write_text(
        f'@set "PYTHONPATH={root}"\n@set PYTHONUTF8=1\n@{quoted} %*\n', encoding="utf-8"
    )
    as_sh = folder / name
    single = " ".join("'" + part.replace("'", "'\"'\"'") + "'" for part in command)
    as_sh.write_text(
        # The two MSYS settings stop Git Bash from rewriting /data into a Windows path.
        "#!/bin/sh\nexport MSYS_NO_PATHCONV=1 MSYS2_ARG_CONV_EXCL='*' PYTHONUTF8=1\n"
        f"export PYTHONPATH='{root.as_posix()}'\nexec {single} \"$@\"\n",
        encoding="utf-8",
        newline="\n",
    )
    as_sh.chmod(0o755)
    return as_sh, as_cmd


class StandIn:
    """One engine: running, with no image, no volume and no container, unless told otherwise."""

    def __init__(self, tmp_path: Path) -> None:
        self.root = tmp_path
        self.folder = tmp_path / "engine"
        self.home = tmp_path / "home"
        self.documents = tmp_path / "Documents"
        self.desktop = tmp_path / "Desktop"
        self.opened_file = tmp_path / "opened.txt"
        self.path = tmp_path / "path"
        for folder in (self.folder, self.documents, self.desktop, self.path):
            folder.mkdir()
        self.set(
            machine="running",
            images=[],
            containers={},
            fail={},
            only_record=False,
            secret_sha256=hashlib.sha256(SECRET.encode()).hexdigest(),
        )
        # `-S`: the stand-in needs no installed package, and a starter calls it about ten times.
        engine = ["-S", "-m", "tests.starters.engine", self.folder.as_posix()]
        self._run = [sys.executable, *engine]
        self.sh_program, self.cmd_program = _write_program(self.folder, "podman", self._run)
        for name in ("podman", "docker"):
            trap = [sys.executable, "-c", _TRAP, (tmp_path / "trapped.txt").as_posix()]
            _write_program(self.path, name, trap)

    # --- before the starter runs

    def set(self, **facts: Any) -> None:
        """Change the engine: `machine` (running, stopped or none), `images`, `containers`."""
        state = {**(self.state() if (self.folder / "state.json").exists() else {}), **facts}
        (self.folder / "state.json").write_text(json.dumps(state, indent=1), "utf-8")

    def put_on_path(self, name: str) -> None:
        """Make this engine the `podman` or `docker` that a search of the `PATH` finds."""
        _write_program(self.path, name, self._run)

    def fail(
        self, step: str, *, code: int = 125, words: str = "told to fail", times: int = 1
    ) -> None:
        """Make `step` fail the next `times` times.

        `APP_EXITS` makes the next container stop at once; `HEALTHZ` makes it run and never be ready.
        `EMPTY_COPY` makes the next copied-out backup a file with nothing in it.
        """
        if step not in {*contract.calls(), APP_EXITS, HEALTHZ, EMPTY_COPY}:
            raise AssertionError(f"no such step: {step}")
        told = {"exit": code, "words": words, "times": times}
        self.set(fail={**self.state()["fail"], step: told})

    def env(self, shell: str, *, engine: str | None = None, **more: str) -> dict[str, str]:
        """The environment for a starter that `shell` (`sh` or `powershell`) runs.

        `engine` replaces the program handed to it: `none`, or an empty string to make it search.
        """
        hidden = ("ANTHROPIC_API_KEY", "SARTOR_", "PYTHONPATH")
        kept = {k: v for k, v in os.environ.items() if not k.upper().startswith(hidden)}
        # Windows spells it `Path`, and two spellings in one environment would be two settings.
        path = next((kept.pop(k) for k in list(kept) if k.upper() == "PATH"), "")
        program = self.cmd_program if shell == "powershell" else self.sh_program
        chosen = program.as_posix() if engine is None else engine
        # Git's own tools go before Windows' `sort` and `find`, which are other programs.
        git_sh = posix_shell() if shell == "sh" and os.name == "nt" else None
        tools = [str(Path(git_sh).parent)] if git_sh else []
        return {
            **kept,
            "PATH": os.pathsep.join([str(self.path), *tools, path]),
            **({"SARTOR_STARTER_ENGINE": chosen} if chosen else {}),
            "SARTOR_STARTER_HOME": self.home.as_posix(),
            "SARTOR_STARTER_DOCUMENTS": self.documents.as_posix(),
            "SARTOR_STARTER_DESKTOP": self.desktop.as_posix(),
            "SARTOR_STARTER_OPEN": self.opened_file.as_posix(),
            "SARTOR_STARTER_WAIT": "10",
            **more,
        }

    # --- after it

    def calls(self) -> list[dict[str, Any]]:
        """Every call, in order: `step` (or `REFUSED`), `argv`, `secret_in_env`."""
        log = self.folder / "calls.jsonl"
        lines = log.read_text("utf-8").splitlines() if log.exists() else []
        return [json.loads(line) for line in lines]

    def steps(self) -> list[str]:
        """The step of every call, in order."""
        return [call["step"] for call in self.calls()]

    def called(self, step: str) -> list[list[str]]:
        """The arguments of each call of `step`."""
        return [call["argv"] for call in self.calls() if call["step"] == step]

    def state(self) -> dict[str, Any]:
        """The engine's state as it is now."""
        return dict(json.loads((self.folder / "state.json").read_text("utf-8")))

    @property
    def volume(self) -> Path:
        """The data volume's folder; it exists only once the volume was made."""
        return self.folder / "volume"

    def lose_volume(self) -> None:
        """As on a computer that never had the data."""
        shutil.rmtree(self.volume, ignore_errors=True)

    def opened(self) -> list[str]:
        """Each page the starter would have opened, and each command run as administrator."""
        file = self.opened_file
        return file.read_text("utf-8-sig").splitlines() if file.exists() else []

    def trapped(self) -> bool:
        """Did the starter call a `podman` or `docker` that it was not given?"""
        return (self.root / "trapped.txt").exists()

    def secret_seen_in(self) -> list[str]:
        """Where `SECRET` can be read back, other than in the volume's key file."""
        seen = [f"environment of {c['step']}" for c in self.calls() if c["secret_in_env"]]
        for file in self.root.rglob("*"):
            # A link here is a test's own, to a system program: large, and not always readable.
            if file.is_symlink():
                continue
            if file.is_file() and file != self.volume / ".api_key":
                data = file.read_bytes()
                if SECRET.encode() in data or SECRET.encode("utf-16-le") in data:
                    seen.append(file.relative_to(self.root).as_posix())
        return seen

    def close(self) -> None:
        """End the app's stand-in, if it still runs, and wait until its port is free."""
        serving = self.folder / "serving"
        if serving.exists():
            port = int(serving.read_text("utf-8"))
            serving.unlink()
            wait_until(lambda: not port_taken(port), "the server's stop")
