"""The Windows starter, against the stand-in engine and the contract page (item 145).

`docs/dev/starters.md` says what the starter does; `tests/starters/` gives it an engine that accepts
that page's calls and no others, and the tests both starters share. The starter runs under Windows
PowerShell 5.1, the one Windows ships with, so on another system only the tests that read the script
run.
"""

from __future__ import annotations

import os
import shutil
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.starters import contract
from tests.starters.harness import cannot_run
from tests.starters.scenarios import Kind, Shared, Starter, ended, said

DOWNLOADS = "https://github.com/containers/podman/releases/latest"
#: For a system whose package manager installs the engine, or that the page does not list.
UNIX_MESSAGES = {"engine-failed", "engine-page-other"}


def check_icon(starter: Starter) -> None:
    icons = list(starter.engine.desktop.iterdir())
    assert [icon.name for icon in icons] == ["Sartor.lnk"]
    link = icons[0].read_bytes()
    copy = starter.engine.home / starter.kind.script.name
    assert str(copy).encode("utf-16-le") in link
    assert "menu".encode("utf-16-le") in link


#: Windows PowerShell 5.1, never `pwsh`: they quote arguments and read files differently.
PROGRAM = shutil.which("powershell") if os.name == "nt" else None
WINDOWS = Kind(
    script=contract.REPO_ROOT / "starters" / "sartor-windows.ps1",
    runs_in="powershell",
    command=(PROGRAM, "-NoProfile", "-ExecutionPolicy", "Bypass", "-File") if PROGRAM else None,
    system="windows-amd64 10.0.26300",
    version_line=r"(?m)^\$Version = '([^']+)'$",
    check_icon=check_icon,
)


@pytest.fixture
def starter(tmp_path: Path) -> Iterator[Starter]:
    if WINDOWS.command is None:
        cannot_run("needs Windows PowerShell")
    made = Starter(WINDOWS, tmp_path)
    yield made
    made.engine.close()


class TestTheScript:
    def test_it_is_plain_ascii(self):
        """Without a byte-order mark, 5.1 reads a script in the computer's old code page."""
        assert WINDOWS.script.read_bytes().isascii()

    def test_its_version_is_the_packages(self):
        WINDOWS.check_version()

    def test_its_messages_are_the_pages(self):
        row = r"(?m)^    '([a-z-]+)' += @\((\d+), '([^']*)'\)$"
        WINDOWS.check_messages(row, left_out=UNIX_MESSAGES)


class TestWhatBothDo(Shared):
    """The shared tests, on this starter."""


class TestTheEngine:
    @pytest.mark.parametrize("kind", ["amd64", "arm64"])
    def test_none_and_yes_opens_the_download_page(self, starter, kind):
        system = f"windows-{kind} 10.0.22000"
        done = starter.run(answers="y\n", engine="none", SARTOR_STARTER_SYSTEM=system)
        ended(done, "engine-page")
        assert f"podman-installer-windows-{kind}.msi" in done.stdout
        assert starter.engine.opened() == [DOWNLOADS]

    def test_windows_10_is_not_offered_one_but_uses_the_one_it_has(self, starter):
        old = f"windows-amd64 {contract.floors()['windows'][0]}"
        done = starter.run(engine="none", SARTOR_STARTER_SYSTEM=old)
        ended(done, "engine-old")
        assert "Windows 10" in done.stdout
        assert "engine-ask" not in said(done)
        starter.installed()
        assert starter.run(SARTOR_STARTER_SYSTEM=old).returncode == 0

    @pytest.mark.parametrize(
        ("command", "version"),
        [((), "10.0.19044.0"), (("update",), "10.0.19044.0"), ((), "6.3.9600.0")],
    )
    def test_below_the_floor(self, starter, command, version):
        """Windows itself gives its version in four parts."""
        done = starter.run(*command, SARTOR_STARTER_SYSTEM=f"windows-amd64 {version}")
        ended(done, "floor")
        words = contract.floors()["windows"][1]
        found = f"This computer has Windows version {version}."
        assert f"Sartor needs {words} or newer. {found}" in done.stdout
        assert starter.engine.steps() == []

    @pytest.mark.parametrize("answer", ["y", "n"])
    def test_no_wsl(self, starter, answer):
        starter.engine.set(machine="none")
        starter.engine.fail("machine-init", words="WSL is not installed")
        done = starter.run(answers=f"{answer}\n")
        assert "wsl-ask" in said(done)
        ended(done, "wsl-restart" if answer == "y" else "engine-down")
        assert starter.engine.opened() == (["wsl --install"] if answer == "y" else [])
