"""The Windows starter, against the stand-in engine and the contract page (item 145).

`docs/dev/starters.md` says what the starter does; `tests/starters/` gives it an engine that accepts
that page's calls and no others. The starter runs under Windows PowerShell 5.1, the one Windows
ships with, so on another system only the tests that read the script run.

A whole run costs several seconds here, so each one checks more than one thing.
"""

# ruff: noqa: S603 - the one program run here is Windows PowerShell, on this repo's own script
from __future__ import annotations

import os
import re
import shutil
import socket
import subprocess
from collections.abc import Iterator
from pathlib import Path

import pytest

from scripts import release_version
from tests.starters import contract
from tests.starters.harness import APP_EXITS, HEALTHZ, SECRET, StandIn, port_block

STARTER = contract.REPO_ROOT / "starters" / "sartor-windows.ps1"
REPOSITORY = "ghcr.io/take-tempo-public/sartor"
DOWNLOADS = "https://github.com/containers/podman/releases/latest"
WINDOWS_11 = "windows-amd64 10.0.26300"

#: What unit `backup` adds. It empties these two.
LATER_COMMANDS = {"backup", "restore", "update"}
LATER_MESSAGES = {name for name in contract.messages() if name.startswith(("backup-", "restore-"))}
LATER_MESSAGES -= {"backup-failed"}
#: For a system whose package manager installs the engine, or that the page does not list.
UNIX_MESSAGES = {"engine-failed", "engine-page-other"}


def _powershell() -> str | None:
    """Windows PowerShell 5.1, never `pwsh`: they quote arguments and read files differently."""
    return shutil.which("powershell") if os.name == "nt" else None


def text() -> str:
    return STARTER.read_text(encoding="ascii")


def version() -> str:
    found = re.findall(r"(?m)^\$Version = '([^']+)'$", text())
    assert len(found) == 1, "the version stands in one line of its own"
    return str(found[0])


def image() -> str:
    return f"{REPOSITORY}:{version()}"


# --- the script as text ---------------------------------------------------------------


class TestTheScript:
    def test_it_is_plain_ascii(self):
        """Without a byte-order mark, 5.1 reads a script in the computer's old code page."""
        assert STARTER.read_bytes().isascii()

    def test_its_version_is_the_packages(self):
        assert release_version.tag_matches_package(
            f"v{version()}", release_version.package_version()
        )

    def test_its_messages_are_the_pages(self):
        rows = re.findall(r"(?m)^    '([a-z-]+)' += @\((\d+), '([^']*)'\)$", text())
        found = {name: (int(code), words) for name, code, words in rows}
        assert len(found) == len(rows)
        assert found == {
            name: (message.exit_code or 0, message.words)
            for name, message in contract.messages().items()
            if name not in LATER_MESSAGES | UNIX_MESSAGES
        }

    def test_every_message_it_has_is_used(self):
        body = text().partition("\n# --- output")[2]
        listed = set(contract.messages()) - LATER_MESSAGES - UNIX_MESSAGES
        assert [name for name in sorted(listed) if f"'{name}'" not in body] == []


# --- the script, run --------------------------------------------------------------------


class Starter:
    """The starter with its stand-in engine, a free port remembered, and Windows 11 reported."""

    def __init__(self, tmp_path: Path) -> None:
        self.engine = StandIn(tmp_path)
        self.port = port_block()
        self.settings(port=self.port)

    def settings(self, **values: object) -> None:
        self.engine.home.mkdir(exist_ok=True)
        lines = [f"{name}={value}\n" for name, value in values.items()]
        (self.engine.home / "settings.txt").write_text("".join(lines), "utf-8")

    def saved(self) -> dict[str, str]:
        lines = (self.engine.home / "settings.txt").read_text("utf-8").splitlines()
        return dict(line.split("=", 1) for line in lines)

    def installed(self, *, status: str | None = None, key: bool = True) -> None:
        """As an earlier run left it: image, volume, key, and a container in `status`."""
        self.engine.set(images=[image()])
        self.engine.volume.mkdir()
        if key:
            (self.engine.volume / ".api_key").write_text(SECRET, "utf-8")
        if status:
            self.engine.set(containers={"sartor": self.container(status)})
        self.settings(port=self.port, image=image(), mode="key")

    def container(self, status: str, label: str = "app.sartor.starter") -> dict[str, object]:
        return {"status": status, "labels": {label: "1"}, "port": self.port, "image": image()}

    def run(
        self,
        *command: str,
        answers: str = "",
        engine: str | None = None,
        script: Path = STARTER,
        **env: str,
    ) -> subprocess.CompletedProcess[str]:
        program = _powershell()
        assert program is not None
        env.setdefault("SARTOR_STARTER_SYSTEM", WINDOWS_11)
        flags = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File"]
        done = subprocess.run(
            [program, *flags, str(script), *command],
            input=answers,
            text=True,
            capture_output=True,
            env=self.engine.env("powershell", engine=engine, **env),
            timeout=120,
            check=False,
        )
        # True of every run, whatever it was for.
        assert "REFUSED" not in self.engine.steps(), self.engine.calls()
        assert not self.engine.trapped() or engine == ""
        assert self.engine.secret_seen_in() == []
        assert SECRET not in done.stdout + done.stderr
        assert done.stderr == ""
        return done


@pytest.fixture
def starter(tmp_path: Path) -> Iterator[Starter]:
    if _powershell() is None:
        pytest.skip("needs Windows PowerShell")
    made = Starter(tmp_path)
    yield made
    made.engine.close()


def said(done: subprocess.CompletedProcess[str]) -> list[str]:
    """The ids of the page's messages in the output, in order."""
    hits = []
    for line in done.stdout.splitlines():
        for name, message in contract.messages().items():
            if message.pattern().fullmatch(line.strip()):
                hits.append(name)
    return hits


def ended(done: subprocess.CompletedProcess[str], message: str) -> None:
    """It said `message` and exited with that row's code."""
    assert message in said(done), done.stdout
    assert done.returncode == contract.messages()[message].exit_code, done.stdout


FRESH = (
    "info container-inspect image-inspect pull volume-inspect volume-create key-check save-key run"
).split()


def test_the_whole_way_from_nothing(starter):
    done = starter.run(answers=f"{SECRET}\n")
    assert done.returncode == 0, done.stdout
    assert said(done) == ["image-get", "key-ask", "key-saved", "starting", "ready"]
    assert starter.engine.steps() == FRESH
    assert (starter.engine.volume / ".api_key").read_text("utf-8").strip() == SECRET
    url = f"http://localhost:{starter.port}"
    assert starter.engine.opened() == [url]
    assert f"Sartor is ready at {url}" in done.stdout
    assert starter.saved() == {
        "version": version(),
        "image": image(),
        "port": str(starter.port),
        "mode": "key",
    }
    # The icon runs the saved copy, with `menu`.
    copy = starter.engine.home / STARTER.name
    assert copy.read_bytes() == STARTER.read_bytes()
    icons = list(starter.engine.desktop.iterdir())
    assert [icon.name for icon in icons] == ["Sartor.lnk"]
    link = icons[0].read_bytes()
    assert str(copy).encode("utf-16-le") in link
    assert "menu".encode("utf-16-le") in link

    # A second start finds it running, from the saved copy, and changes nothing. Then the menu.
    before = len(starter.engine.steps())
    again = starter.run("menu", answers="stop\nnonsense\n\n", script=copy)
    assert again.returncode == 0, again.stdout
    assert said(again)[:2] == ["running", "menu-ask"]
    assert starter.engine.steps()[before : before + 2] == ["info", "container-inspect"]
    assert starter.engine.opened() == [url, url]
    assert "stopped" in said(again)
    assert "  stop" in again.stdout  # the help, for the word it does not know
    assert starter.engine.state()["containers"]["sartor"]["status"] == "exited"


def test_three_words_that_are_no_key_then_a_retry(starter):
    starter.installed(key=False)
    done = starter.run(answers="not a key\nnor this\nor this\n")
    ended(done, "key-bad")
    assert said(done).count("key-ask") == 3
    assert "run" not in starter.engine.steps()
    # The same place again: the image and the volume are there, so only the key is asked for.
    before = len(starter.engine.steps())
    assert starter.run(answers=f"two words\n{SECRET}\n").returncode == 0
    steps = starter.engine.steps()[before:]
    assert "pull" not in steps and "volume-create" not in steps
    assert steps.count("save-key") == 2


def test_no_key_is_demo_mode_until_a_key_comes(starter):
    starter.installed(status="exited", key=False)
    done = starter.run(answers="\n")
    assert done.returncode == 0, done.stdout
    assert "demo" in said(done)
    assert starter.saved()["mode"] == "demo"
    assert starter.engine.steps()[-2:] == ["rm", "run-demo"]
    # `key` ends it, and the running app is made new without the demo setting.
    done = starter.run("key", answers=f"{SECRET}\n")
    assert done.returncode == 0, done.stdout
    assert starter.saved()["mode"] == "key"
    assert starter.engine.steps()[-4:] == ["save-key", "stop", "rm", "run"]
    assert starter.engine.state()["containers"]["sartor"]["demo"] is False
    assert starter.saved()["port"] == str(starter.port)  # its own port was not "taken"
    # With the app already on a key, a new key needs no restart.
    assert starter.run("key", answers=f"{SECRET}\n").returncode == 0
    assert starter.engine.steps()[-1] == "save-key"


@pytest.mark.parametrize("family", ["ipv4", "ipv6"])
def test_a_taken_port_is_passed_over(starter, family):
    starter.installed()
    kind, host = (socket.AF_INET, "127.0.0.1") if family == "ipv4" else (socket.AF_INET6, "::1")
    with socket.socket(kind) as other:
        other.bind((host, starter.port))
        other.listen()
        done = starter.run()
    assert done.returncode == 0, done.stdout
    assert "port-moved" in said(done)
    assert int(starter.saved()["port"]) > starter.port


def test_a_port_the_engine_refuses_is_passed_over_once(starter):
    starter.installed()
    starter.engine.fail("run", code=126, words="Error: address already in use", times=1)
    done = starter.run()
    assert done.returncode == 0, done.stdout
    assert "port-moved" in said(done)
    assert starter.engine.steps().count("run") == 2
    # Refused twice, it stops.
    starter.run("stop")
    starter.engine.fail("run", code=126, words="Error: address already in use", times=2)
    ended(starter.run(), "start-failed")


def test_an_app_that_stops_or_never_answers(starter):
    starter.installed()
    starter.engine.fail(APP_EXITS)
    done = starter.run()
    ended(done, "start-failed")
    assert "stand-in log line" in done.stdout
    assert starter.engine.opened() == []
    starter.engine.fail(HEALTHZ)
    done = starter.run(SARTOR_STARTER_WAIT="2")
    ended(done, "start-slow")
    assert "within 2 seconds" in done.stdout
    assert starter.engine.steps()[-1] == "logs"


@pytest.mark.parametrize(
    ("step", "message"),
    [
        ("pull", "image-failed"),
        ("volume-create", "volume-failed"),
        ("key-check", "key-failed"),
        ("save-key", "key-failed"),
        ("run", "start-failed"),
    ],
)
def test_a_step_that_fails_says_what_the_engine_said(starter, step, message):
    starter.engine.fail(step, words=f"first line\nno {step} today")
    done = starter.run(answers=f"{SECRET}\n")
    ended(done, message)
    assert f": no {step} today" in done.stdout
    assert starter.engine.opened() == []
    assert not (starter.engine.home / STARTER.name).exists()


def test_someone_elses_container_is_not_touched(starter):
    starter.installed()
    theirs = starter.container("running", label="com.example.other")
    starter.engine.set(containers={"sartor": theirs})
    for command in ([], ["stop"], ["key"]):
        ended(starter.run(*command), "foreign")
    assert starter.engine.state()["containers"] == {"sartor": theirs}
    assert set(starter.engine.steps()) == {"info", "container-inspect"}


def test_a_local_image_is_never_downloaded_and_is_remembered(starter):
    ended(starter.run(SARTOR_IMAGE="sartor:mine"), "image-missing")
    starter.engine.set(images=["sartor:mine"])
    assert starter.run(answers="\n", SARTOR_IMAGE="sartor:mine").returncode == 0
    assert starter.saved()["override"] == "sartor:mine"
    # The icon starts without the setting.
    assert "running" in said(starter.run())
    assert "pull" not in starter.engine.steps()
    # `published` ends it, which is a change of image.
    done = starter.run(answers="n\n", SARTOR_IMAGE="published")
    assert "update-ask" in said(done)
    assert f"from sartor:mine to {version()}" in done.stdout


def test_a_no_to_an_update_goes_on_with_the_earlier_image(starter):
    old = f"{REPOSITORY}:0.0.1"
    starter.installed()
    starter.engine.set(images=[old])
    starter.settings(port=starter.port, version="0.0.1", image=old, mode="key")
    copy = starter.engine.home / STARTER.name
    copy.write_text("the earlier starter", "ascii")
    done = starter.run(answers="n\n")
    assert done.returncode == 0, done.stdout
    assert "Sartor will change from 0.0.1 to" in done.stdout
    assert starter.saved()["image"] == old
    assert starter.engine.state()["containers"]["sartor"]["image"] == old
    # The icon stays with the starter that goes with that image.
    assert copy.read_text("ascii") == "the earlier starter"
    starter.engine.set(images=[])
    ended(starter.run(answers="n\n"), "update-no")


def test_a_yes_to_an_update_changes_nothing_without_a_backup(starter):
    """Unit `backup` makes the backup; until then the starter must not go on without one."""
    old = f"{REPOSITORY}:0.0.1"
    starter.installed()
    starter.settings(port=starter.port, image=old, mode="key")
    ended(starter.run(answers="y\n"), "backup-failed")
    assert starter.saved()["image"] == old
    assert "run" not in starter.engine.steps()


def test_settings_nobody_can_read_mean_the_defaults(starter):
    starter.installed(status="exited")
    good = f"\nport={starter.port}".encode()
    file = starter.engine.home / "settings.txt"
    file.write_bytes(b"\xff\xfe no\nport\n=\nimage=\nmode=sometimes\nunknown=1" + good)
    done = starter.run()
    assert done.returncode == 0, done.stdout
    assert said(done) == ["starting", "ready"]
    assert starter.saved()["mode"] == "key"
    assert starter.saved()["port"] == str(starter.port)  # one bad line spoils no other
    assert "unknown" not in starter.saved()


class TestTheEngine:
    def test_none_and_no(self, starter):
        done = starter.run(answers="n\n", engine="none")
        ended(done, "engine-none")
        assert starter.engine.opened() == []

    @pytest.mark.parametrize("kind", ["amd64", "arm64"])
    def test_none_and_yes_opens_the_download_page(self, starter, kind):
        system = f"windows-{kind} 10.0.22000"
        done = starter.run(answers="y\n", engine="none", SARTOR_STARTER_SYSTEM=system)
        ended(done, "engine-page")
        assert f"podman-installer-windows-{kind}.msi" in done.stdout
        assert starter.engine.opened() == [DOWNLOADS]

    def test_windows_10_is_not_offered_one_but_uses_the_one_it_has(self, starter):
        old = "windows-amd64 10.0.19045"
        done = starter.run(engine="none", SARTOR_STARTER_SYSTEM=old)
        ended(done, "engine-old")
        assert "Windows 10" in done.stdout
        assert "engine-ask" not in said(done)
        starter.installed()
        assert starter.run(SARTOR_STARTER_SYSTEM=old).returncode == 0

    def test_below_the_floor(self, starter):
        done = starter.run(SARTOR_STARTER_SYSTEM="windows-amd64 6.3.9600")
        ended(done, "floor")
        assert starter.engine.steps() == []

    def test_the_path_is_searched_and_the_one_that_answers_is_used(self, starter):
        """`podman` is the trap here, which does not answer; `docker` does."""
        starter.installed()
        starter.engine.put_on_path("docker")
        done = starter.run(engine="")
        assert done.returncode == 0, done.stdout
        assert "machine-list" not in starter.engine.steps()

    def test_the_virtual_machine_is_made_and_started(self, starter):
        starter.engine.set(machine="none")
        done = starter.run(answers="\n")
        assert done.returncode == 0, done.stdout
        assert said(done)[:2] == ["machine-new", "machine-up"]
        made = ["info", "machine-list", "machine-init", "machine-start", "info"]
        assert starter.engine.steps()[:5] == made

    def test_a_stopped_machine_that_does_not_start(self, starter):
        starter.engine.set(machine="stopped")
        starter.engine.fail("machine-start", words="no memory for it")
        done = starter.run()
        ended(done, "engine-down")
        assert "Podman is installed but does not answer: no memory for it" in done.stdout
        assert "machine-init" not in starter.engine.steps()

    @pytest.mark.parametrize("answer", ["y", "n"])
    def test_no_wsl(self, starter, answer):
        starter.engine.set(machine="none")
        starter.engine.fail("machine-init", words="WSL is not installed")
        done = starter.run(answers=f"{answer}\n")
        assert "wsl-ask" in said(done)
        ended(done, "wsl-restart" if answer == "y" else "engine-down")
        assert starter.engine.opened() == (["wsl --install"] if answer == "y" else [])


class TestTheOtherCommands:
    def test_stop_with_nothing_to_stop(self, starter):
        assert said(starter.run("stop")) == ["not-running"]
        starter.engine.set(machine="stopped")
        done = starter.run("stop")
        assert (done.returncode, said(done)) == (0, ["not-running"])
        assert "machine-start" not in starter.engine.steps()

    def test_help_lists_the_pages_commands(self, starter):
        page = contract.PAGE.read_text("utf-8").partition("\n## Running a starter\n")[2]
        rows = page.partition("\n## ")[0]
        commands = set(re.findall(r"(?m)^\| `([a-z]+)", rows)) - LATER_COMMANDS
        assert commands >= {"menu", "stop", "key", "help"}
        done = starter.run("help")
        assert done.returncode == 0
        listed = set(re.findall(r"(?m)^  ([a-z]+) ", done.stdout))
        assert listed == commands
        wrong = starter.run("sotp")
        assert (wrong.returncode, wrong.stdout) == (2, done.stdout)
        assert starter.engine.steps() == []

    def test_a_menu_whose_start_failed_stays_open_and_keeps_the_exit_code(self, starter):
        """The icon's window would close on the message otherwise."""
        starter.engine.fail("pull", words="no network")
        done = starter.run("menu", answers="\n")
        ended(done, "image-failed")
        assert said(done)[-1] == "menu-ask"
