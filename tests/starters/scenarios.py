"""What both starters do, as tests, and what it takes to run a starter in one (item 145).

`tests/test_starter_windows.py` and `tests/test_starter_unix.py` each have a `Kind`, a `starter`
fixture made from it, and a class made from `Shared`, whose tests then run on that starter. What only
one system has is tested in that system's own file.

A whole run costs several seconds on Windows, so each test checks more than one thing.
"""

# ruff: noqa: S603 - the one program run here is a system shell, on this repo's own script
from __future__ import annotations

import re
import socket
import subprocess
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

import pytest

from scripts import release_version
from tests.starters import contract
from tests.starters.harness import APP_EXITS, HEALTHZ, SECRET, StandIn, port_block

REPOSITORY = "ghcr.io/take-tempo-public/sartor"

#: What unit `backup` adds. It empties these two.
LATER_COMMANDS = {"backup", "restore", "update"}
LATER_MESSAGES = {name for name in contract.messages() if name.startswith(("backup-", "restore-"))}
LATER_MESSAGES -= {"backup-failed"}


@dataclass(frozen=True)
class Kind:
    """One of the two starters, and how a test runs it."""

    script: Path
    #: `sh` or `powershell`, as `StandIn.env` names it.
    runs_in: str
    #: The program and its flags, up to the script; None when this system has no such program.
    command: tuple[str, ...] | None
    #: What it is told the system is, unless a test says otherwise.
    system: str
    #: The one line that holds the version.
    version_line: str
    #: Checks the icon in the test's desktop folder.
    check_icon: Callable[[Starter], None]

    def text(self) -> str:
        return self.script.read_text(encoding="ascii")

    def version(self) -> str:
        found = re.findall(self.version_line, self.text())
        assert len(found) == 1, "the version stands in one line of its own"
        return str(found[0])

    def check_version(self) -> None:
        assert release_version.tag_matches_package(
            f"v{self.version()}", release_version.package_version()
        )

    def check_messages(self, row: str, *, left_out: set[str]) -> None:
        """Its messages are the page's, but for `left_out`, and each one is used."""
        rows = re.findall(row, self.text())
        found = {name: (int(code), words) for name, code, words in rows}
        assert len(found) == len(rows)
        assert found == {
            name: (message.exit_code or 0, message.words)
            for name, message in contract.messages().items()
            if name not in LATER_MESSAGES | left_out
        }
        body = self.text().partition("\n# --- output")[2]
        used = set(re.findall(r"[a-z]+(?:-[a-z]+)*", body))
        assert set(found) - used == set()


class Starter:
    """A starter with its stand-in engine and a free port remembered."""

    def __init__(self, kind: Kind, tmp_path: Path) -> None:
        self.kind = kind
        self.image = f"{REPOSITORY}:{kind.version()}"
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
        self.engine.set(images=[self.image])
        self.engine.volume.mkdir()
        if key:
            (self.engine.volume / ".api_key").write_text(SECRET, "utf-8")
        if status:
            self.engine.set(containers={"sartor": self.container(status)})
        self.settings(port=self.port, image=self.image, mode="key")

    def container(self, status: str, label: str = "app.sartor.starter") -> dict[str, object]:
        return {"status": status, "labels": {label: "1"}, "port": self.port, "image": self.image}

    def run(
        self,
        *command: str,
        answers: str = "",
        engine: str | None = None,
        script: Path | None = None,
        **env: str,
    ) -> subprocess.CompletedProcess[str]:
        assert self.kind.command is not None
        env.setdefault("SARTOR_STARTER_SYSTEM", self.kind.system)
        done = subprocess.run(
            [*self.kind.command, str(script or self.kind.script), *command],
            input=answers,
            text=True,
            capture_output=True,
            env=self.engine.env(self.kind.runs_in, engine=engine, **env),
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


class Shared:
    """The tests. Each system's file runs them on its own starter."""

    def test_the_whole_way_from_nothing(self, starter):
        done = starter.run(answers=f"{SECRET}\n")
        assert done.returncode == 0, done.stdout
        assert said(done) == ["image-get", "key-ask", "key-saved", "starting", "ready"]
        assert starter.engine.steps() == FRESH
        assert (starter.engine.volume / ".api_key").read_text("utf-8").strip() == SECRET
        url = f"http://localhost:{starter.port}"
        assert starter.engine.opened() == [url]
        assert f"Sartor is ready at {url}" in done.stdout
        assert starter.saved() == {
            "version": starter.kind.version(),
            "image": starter.image,
            "port": str(starter.port),
            "mode": "key",
        }
        # The icon runs the saved copy, with `menu`.
        copy = starter.engine.home / starter.kind.script.name
        assert copy.read_bytes() == starter.kind.script.read_bytes()
        starter.kind.check_icon(starter)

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

    def test_three_words_that_are_no_key_then_a_retry(self, starter):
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

    def test_no_key_is_demo_mode_until_a_key_comes(self, starter):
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
    def test_a_taken_port_is_passed_over(self, starter, family):
        starter.installed()
        kind, host = (socket.AF_INET, "127.0.0.1") if family == "ipv4" else (socket.AF_INET6, "::1")
        with socket.socket(kind) as other:
            other.bind((host, starter.port))
            other.listen()
            done = starter.run()
        assert done.returncode == 0, done.stdout
        assert "port-moved" in said(done)
        assert int(starter.saved()["port"]) > starter.port

    def test_a_port_the_engine_refuses_is_passed_over_once(self, starter):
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

    def test_an_app_that_stops_or_never_answers(self, starter):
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
    def test_a_step_that_fails_says_what_the_engine_said(self, starter, step, message):
        starter.engine.fail(step, words=f"first line\nno {step} today")
        done = starter.run(answers=f"{SECRET}\n")
        ended(done, message)
        assert f": no {step} today" in done.stdout
        assert starter.engine.opened() == []
        assert not (starter.engine.home / starter.kind.script.name).exists()

    def test_someone_elses_container_is_not_touched(self, starter):
        starter.installed()
        theirs = starter.container("running", label="com.example.other")
        starter.engine.set(containers={"sartor": theirs})
        for command in ([], ["stop"], ["key"]):
            ended(starter.run(*command), "foreign")
        assert starter.engine.state()["containers"] == {"sartor": theirs}
        assert set(starter.engine.steps()) == {"info", "container-inspect"}

    def test_a_local_image_is_never_downloaded_and_is_remembered(self, starter):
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
        assert f"from sartor:mine to {starter.kind.version()}" in done.stdout

    def test_a_no_to_an_update_goes_on_with_the_earlier_image(self, starter):
        old = f"{REPOSITORY}:0.0.1"
        starter.installed()
        starter.engine.set(images=[old])
        starter.settings(port=starter.port, version="0.0.1", image=old, mode="key")
        copy = starter.engine.home / starter.kind.script.name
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

    def test_a_yes_to_an_update_changes_nothing_without_a_backup(self, starter):
        """Unit `backup` makes the backup; until then the starter must not go on without one."""
        old = f"{REPOSITORY}:0.0.1"
        starter.installed()
        starter.settings(port=starter.port, image=old, mode="key")
        ended(starter.run(answers="y\n"), "backup-failed")
        assert starter.saved()["image"] == old
        assert "run" not in starter.engine.steps()

    def test_settings_nobody_can_read_mean_the_defaults(self, starter):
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

    def test_none_and_no(self, starter):
        done = starter.run(answers="n\n", engine="none")
        ended(done, "engine-none")
        assert starter.engine.opened() == []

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
