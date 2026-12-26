"""The macOS and Linux starter, against the stand-in engine and the contract page (item 145).

`docs/dev/starters.md` says what the starter does; `tests/starters/` gives it an engine that accepts
that page's calls and no others, and the tests both starters share. It runs under the system's own
`sh`: bash 3.2 on macOS, dash on Debian and Ubuntu. On Windows it runs under the `dash` beside Git,
the stricter of the two there. That proves the script's logic, not that a Mac or a Linux computer
has what it calls, so CI runs this file on both.
"""

# ruff: noqa: S603 - the programs run here are the system's shell, on files this repo or test wrote
from __future__ import annotations

import os
import platform
import re
import shlex
import shutil
import subprocess
import time
from collections.abc import Iterator
from pathlib import Path

import pytest

from tests.starters import contract
from tests.starters.harness import SECRET, cannot_run, posix_shell
from tests.starters.scenarios import Kind, Shared, Starter, ended, said

DOWNLOADS = "https://github.com/containers/podman/releases/latest"
INSTALL_PAGE = "https://podman.io/docs/installation"
UBUNTU = "ubuntu-amd64 24.04"

not_on_windows = pytest.mark.skipif(os.name == "nt", reason="needs a macOS or Linux computer")


def check_icon(starter: Starter) -> None:
    icons = list(starter.engine.desktop.iterdir())
    assert [icon.name for icon in icons] == ["Sartor.command"]
    assert "Sartor Starter" not in icons[0].read_text(
        "utf-8"
    )  # the test's folder, not the real one


SH = posix_shell()
UNIX = Kind(
    script=contract.REPO_ROOT / "starters" / "sartor-unix.sh",
    runs_in="sh",
    command=(SH,) if SH else None,
    system="macos-arm64 15.1",
    version_line=r"(?m)^VERSION='([^']+)'$",
    check_icon=check_icon,
)


@pytest.fixture
def starter(tmp_path: Path) -> Iterator[Starter]:
    if UNIX.command is None:
        cannot_run("no sh on this system")
    made = Starter(UNIX, tmp_path)
    yield made
    made.engine.close()


class TestTheScript:
    def test_it_is_plain_ascii_with_unix_line_ends(self):
        data = UNIX.script.read_bytes()
        assert data.isascii()
        assert b"\r" not in data
        assert data.startswith(b"#!/bin/sh\n")

    def test_its_version_is_the_packages(self):
        UNIX.check_version()

    def test_its_messages_are_the_pages(self):
        row = r"(?m)^    ([a-z-]+)\) CODE=(\d+) WORDS='([^']*)' ;;$"
        UNIX.check_messages(row, left_out={"wsl-ask", "wsl-restart"})

    def test_a_download_cut_short_does_nothing(self, starter, tmp_path):
        """The whole script is functions; the last line starts it."""
        lines = UNIX.text().rstrip("\n").split("\n")
        part = tmp_path / "part.sh"
        part.write_text("\n".join(lines[:-1]) + "\n", "ascii", newline="\n")
        done = starter.run(script=part)
        assert (done.returncode, done.stdout) == (0, "")
        assert starter.engine.steps() == []


class TestWhatBothDo(Shared):
    """The shared tests, on this starter."""


class TestTheEngine:
    @pytest.mark.parametrize("command", [(), ("update",)])
    def test_below_the_floor(self, starter, command):
        done = starter.run(*command, SARTOR_STARTER_SYSTEM="macos-arm64 13.7.8")
        ended(done, "floor")
        words = contract.floors()["macos"][1]
        assert f"Sartor needs {words} or newer. This computer has macOS 13.7.8." in done.stdout
        assert starter.engine.steps() == []

    def test_the_floor_itself_is_new_enough(self, starter):
        """With the engine that is there already, on both kinds of Mac."""
        oldest = contract.floors()["macos"][0]
        starter.installed()
        for kind in ("arm64", "amd64"):
            assert starter.run(SARTOR_STARTER_SYSTEM=f"macos-{kind} {oldest}").returncode == 0

    def test_a_mac_gets_the_download_page(self, starter):
        done = starter.run(answers="y\n", engine="none")
        ended(done, "engine-page")
        assert "podman-installer-macos-arm64.pkg" in done.stdout
        assert starter.engine.opened() == [DOWNLOADS]

    def test_an_intel_mac_is_not_offered_one_but_uses_the_one_it_has(self, starter):
        intel = "macos-amd64 15.1"
        done = starter.run(engine="none", SARTOR_STARTER_SYSTEM=intel)
        ended(done, "engine-old")
        assert "engine-ask" not in said(done)
        starter.installed()
        assert starter.run(SARTOR_STARTER_SYSTEM=intel).returncode == 0

    @pytest.mark.parametrize(
        "system",
        ["gentoo-amd64 2.17", "debian-amd64 10", "ubuntu-amd64 20.04", "centos-amd64 8"],
    )
    def test_a_linux_the_page_has_no_command_for(self, starter, system):
        done = starter.run(answers="yes\n", engine="none", SARTOR_STARTER_SYSTEM=system)
        ended(done, "engine-page-other")
        assert starter.engine.opened() == [INSTALL_PAGE]

    @pytest.mark.parametrize(
        ("system", "commands"),
        [
            ("debian-arm64 11", ["apt-get update", "apt-get -y install podman"]),
            # A Debian between releases has no number.
            ("debian-amd64", ["apt-get update", "apt-get -y install podman"]),
            ("linuxmint-amd64 22", ["apt-get update", "apt-get -y install podman"]),
            ("fedora-amd64 43", ["dnf -y install podman"]),
            ("centos-amd64 9", ["dnf -y install podman"]),
            ("arch-amd64", ["pacman -S podman"]),
            ("manjaro-amd64", ["pacman -S podman"]),
            ("alpine-amd64 3.22.1", ["apk add podman"]),
            ("opensuse-tumbleweed-amd64 20261201", ["zypper install podman"]),
        ],
    )
    def test_the_package_commands_are_the_pages(self, starter, system, commands):
        for name in ("podman", "docker"):
            starter.engine.put_on_path(name)
        starter.engine.fail("info", words="told to stop here", times=2)
        done = starter.run(answers="y\n", engine="none", SARTOR_STARTER_SYSTEM=system)
        ended(done, "engine-down")
        assert starter.engine.opened() == [f"sudo {command}" for command in commands]
        rows = contract.PAGE.read_text("utf-8").partition("\n## The engine\n")[2]
        assert all(f"`sudo {command}`" in rows for command in commands)
        # An engine on Linux has no virtual machine to start.
        assert set(starter.engine.steps()) == {"info"}

    def test_after_the_package_it_goes_on(self, starter):
        starter.engine.put_on_path("podman")
        done = starter.run(answers="y\n\n", engine="none", SARTOR_STARTER_SYSTEM=UBUNTU)
        assert done.returncode == 0, done.stdout
        assert said(done)[0] == "engine-ask"
        assert said(done)[-1] == "ready"
        assert starter.engine.opened() == [
            "sudo apt-get update",
            "sudo apt-get -y install podman",
            f"http://localhost:{starter.port}",
        ]

    def test_a_package_that_does_not_install(self, starter, tmp_path):
        """A `sudo` of the test's own: here the commands are run, not written down."""
        ran = tmp_path / "ran.txt"
        sudo = starter.engine.path / "sudo"
        sudo.write_text(
            f"#!/bin/sh\necho \"$*\" >> '{ran.as_posix()}'\necho 'no such package' >&2\n"
            '[ "$2" = update ]\n',
            "ascii",
            newline="\n",
        )
        sudo.chmod(0o755)
        done = starter.run(
            answers="y\n", engine="none", SARTOR_STARTER_SYSTEM=UBUNTU, SARTOR_STARTER_OPEN=""
        )
        ended(done, "engine-failed")
        assert "no such package" in done.stdout
        assert "did not install: sudo apt-get -y install podman ended with exit code 1" in (
            done.stdout
        )
        assert ran.read_text("ascii").splitlines() == [
            "apt-get update",
            "apt-get -y install podman",
        ]
        assert starter.engine.steps() == []


class TestBackups:
    def test_a_file_dropped_into_a_macs_terminal(self, starter):
        """It comes with a backslash before each space and quote."""
        starter.with_data("one")
        folder = starter.engine.root / "it's a folder"
        folder.mkdir()
        file = folder / "no backup.tar"
        file.write_bytes(b"x")
        dropped = re.sub(r"([ '])", r"\\\1", file.as_posix())
        assert "it\\'s\\ a\\ folder/no\\ backup.tar" in dropped
        done = starter.run("restore", dropped, answers="yes\n")
        ended(done, "restore-bad")
        assert starter.engine.called("copy-in")[0][1] == "./no backup.tar"

    def test_a_linux_without_a_documents_folder(self, starter, tmp_path):
        """`xdg-user-dir` answers with the home folder there."""
        starter.with_data("one")
        person = tmp_path / "person"
        person.mkdir()
        ask = starter.engine.path / "xdg-user-dir"
        ask.write_text('#!/bin/sh\necho "$HOME"\n', "ascii", newline="\n")
        ask.chmod(0o755)
        done = starter.run(
            "backup",
            SARTOR_STARTER_SYSTEM=UBUNTU,
            SARTOR_STARTER_DOCUMENTS="",
            HOME=person.as_posix(),
        )
        assert done.returncode == 0, done.stdout
        (made,) = (person / "Documents" / "Sartor backups").iterdir()
        if os.name != "nt":
            assert made.stat().st_mode & 0o777 == 0o600


class TestTheIcon:
    def test_a_macs_icon_runs_the_saved_copy(self, starter, tmp_path):
        """Run for real, from a folder whose name needs care."""
        starter.installed()
        home = tmp_path / "it's $HOME here"
        shutil.copytree(starter.engine.home, home)
        place = {"SARTOR_STARTER_HOME": home.as_posix()}
        assert starter.run(**place).returncode == 0
        icon = starter.engine.desktop / "Sartor.command"
        if os.name != "nt":
            assert os.access(icon, os.X_OK)
        done = starter.run(answers="\n", script=icon, **place)
        assert done.returncode == 0, done.stdout
        assert said(done) == ["running", "menu-ask"]
        # One that is there is left alone.
        icon.write_text("the person's own", "ascii")
        starter.run("stop", **place)
        assert starter.run(**place).returncode == 0
        assert icon.read_text("ascii") == "the person's own"

    def test_linux_gets_one_on_the_desktop_and_one_in_the_menu(self, starter, tmp_path):
        starter.installed()
        person = tmp_path / "person"
        (person / "Desktop").mkdir(parents=True)
        done = starter.run(
            SARTOR_STARTER_SYSTEM=UBUNTU,
            SARTOR_STARTER_DESKTOP="",
            HOME=person.as_posix(),
            XDG_DATA_HOME="",
            XDG_CONFIG_HOME=(person / "config").as_posix(),
        )
        assert done.returncode == 0, done.stdout
        assert "icon-failed" not in said(done)
        menu = person / ".local" / "share" / "applications" / "sartor.desktop"
        desktop = person / "Desktop" / "sartor.desktop"
        assert desktop.read_text("utf-8") == menu.read_text("utf-8")
        lines = menu.read_text("utf-8").splitlines()
        assert lines[0] == "[Desktop Entry]"
        entry = dict(line.split("=", 1) for line in lines[1:])
        copy = (starter.engine.home / UNIX.script.name).as_posix()
        assert shlex.split(entry["Exec"]) == ["sh", copy, "menu"]
        assert (entry["Type"], entry["Terminal"]) == ("Application", "true")

    def test_an_icon_that_cannot_be_made_stops_nothing(self, starter):
        starter.installed()
        gone = (starter.engine.root / "opened.txt" / "no folder").as_posix()
        done = starter.run(SARTOR_STARTER_DESKTOP=gone)
        assert done.returncode == 0, done.stdout
        assert said(done) == ["starting", "icon-failed", "ready"]


def test_the_key_is_not_in_a_name_the_person_exported(starter):
    """A shell keeps a name exported when it sets it; the harness looks at every engine call."""
    starter.installed(key=False)
    done = starter.run(answers=f"{SECRET}\n", ANSWER="exported before")
    assert done.returncode == 0, done.stdout
    assert "key-saved" in said(done)


@not_on_windows
class TestOnARealSystem:
    """What Git's shell on Windows cannot show."""

    def test_it_knows_this_system(self, tmp_path):
        """Every other test tells it one."""
        assert SH is not None
        ask = 'find_system; echo "$KIND/$ARCH/$SYSTEM_VERSION"'
        part = tmp_path / "part.sh"
        part.write_text(UNIX.text().replace('\nmain "$@"\n', f"\n{ask}\n"), "ascii")
        done = subprocess.run([SH, str(part)], capture_output=True, text=True, check=True)
        kind, arch, version = done.stdout.strip().split("/")
        if platform.system() == "Darwin":
            assert (kind, version) == ("macos", platform.mac_ver()[0])
        else:
            system = platform.freedesktop_os_release()
            assert (kind, version) == (system["ID"], system.get("VERSION_ID", ""))
        assert arch == platform.machine()

    def test_a_typed_key_is_not_shown(self, starter):
        import pty
        import termios

        starter.installed(key=False)
        assert UNIX.command is not None
        main, side = pty.openpty()
        env = starter.engine.env("sh", SARTOR_STARTER_SYSTEM=UNIX.system)
        running = subprocess.Popen(
            [*UNIX.command, str(UNIX.script)], stdin=side, stdout=side, stderr=side, env=env
        )
        os.close(side)
        seen = b""
        typed = False
        until = time.monotonic() + 60
        while time.monotonic() < until:
            try:
                chunk = os.read(main, 1024)
            except OSError:  # Linux: the other side is closed
                break
            if not chunk:
                break
            seen += chunk
            if not typed and b"It stays hidden." in seen and b"without one." in seen:
                # It turns the echo off after the words.
                while termios.tcgetattr(main)[3] & termios.ECHO and time.monotonic() < until:
                    time.sleep(0.02)
                os.write(main, SECRET.encode() + b"\n")
                typed = True
        assert running.wait(timeout=30) == 0, seen
        os.close(main)
        assert typed
        assert SECRET.encode() not in seen
        assert (starter.engine.volume / ".api_key").read_text("utf-8").strip() == SECRET

    @pytest.mark.skipif(shutil.which("wget") is None, reason="no wget here")
    def test_wget_does_where_there_is_no_curl(self, starter, tmp_path):
        """Ubuntu's desktop has `wget` and not `curl`."""
        tools = tmp_path / "tools"
        tools.mkdir()
        for folder in os.environ["PATH"].split(os.pathsep):
            for program in Path(folder).glob("*"):
                link = tools / program.name
                if program.name != "curl" and not link.is_symlink():
                    link.symlink_to(program)
        starter.installed()
        path = os.pathsep.join([str(starter.engine.path), str(tools)])
        # Its own port is free, then taken by an app that is not Sartor's.
        assert starter.run(PATH=path).returncode == 0
        assert starter.saved()["port"] == str(starter.port)
        starter.engine.set(containers={})
        done = starter.run(PATH=path)
        assert done.returncode == 0, done.stdout
        assert "port-moved" in said(done)


def test_the_words_of_the_script_name_no_other_shell():
    """`local`, `[[`, arrays and `echo -n` work in some of the shells called `sh` and not in others."""
    code = re.sub(r"(?m)^\s*#.*$", "", UNIX.text())
    found = re.findall(r"(?m)^\s*local\b|\[\[ |\+=\(|echo -[ne]|<<<|&>|\$'|function ", code)
    assert found == []
