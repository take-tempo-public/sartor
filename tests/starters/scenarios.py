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
import tarfile
from collections.abc import Callable
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path

import pytest

from scripts import release_version
from tests.starters import contract
from tests.starters.harness import APP_EXITS, EMPTY_COPY, HEALTHZ, SECRET, StandIn, bind, port_block

REPOSITORY = "ghcr.io/take-tempo-public/sartor"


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
            if name not in left_out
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

    def with_data(self, words: str, *, status: str | None = None, image: str = "") -> None:
        """Installed, with `words` as the database, and `image` as the one that last ran."""
        image = image or self.image
        self.engine.lose_volume()
        self.installed(status=status)
        (self.engine.volume / "db").mkdir()
        (self.engine.volume / "db" / "resume.sqlite").write_text(words, "utf-8")
        self.engine.set(images=[image])
        self.settings(port=self.port, image=image, mode="key")

    def data(self) -> str:
        return (self.engine.volume / "db" / "resume.sqlite").read_text("utf-8")

    def backups(self) -> list[Path]:
        """Everything in the backup folder, half-made files too."""
        return sorted((self.engine.documents / "Sartor backups").glob("*"))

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
            bind(other, host, starter.port)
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
        (starter.engine.root / "some.tar").write_bytes(b"x")
        some = ["restore", (starter.engine.root / "some.tar").as_posix()]
        for command in ([], ["stop"], ["key"], ["backup"], ["update"], some):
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

    def test_a_yes_to_an_update_backs_up_first(self, starter):
        old = f"{REPOSITORY}:0.0.1"
        starter.with_data("one", status="running", image=old)
        copy = starter.engine.home / starter.kind.script.name
        copy.write_text("the earlier starter", "ascii")

        # A download that fails stops nothing.
        starter.engine.fail("pull", words="no network")
        ended(starter.run(answers="y\n"), "image-failed")
        assert starter.engine.state()["containers"]["sartor"]["status"] == "running"
        assert starter.backups() == []

        # A backup that fails: the earlier app runs again, and nothing else changed.
        starter.engine.fail(
            "backup", words="tar: no room\ntar: Error is not recoverable: exiting now"
        )
        done = starter.run(answers="y\n")
        assert "The backup was not made: tar: no room\n" in done.stdout
        assert said(done)[-2:] == ["starting", "ready"]
        assert done.returncode == 21
        assert starter.saved()["image"] == old
        assert starter.engine.state()["containers"]["sartor"]["image"] == old
        assert copy.read_text("ascii") == "the earlier starter"
        assert starter.backups() == []

        before = len(starter.engine.steps())
        done = starter.run(answers="y\n")
        assert done.returncode == 0, done.stdout
        assert (
            starter.engine.steps()[before:]
            == (
                "info container-inspect image-inspect volume-inspect image-inspect stop"
                " helper-rm backup copy-out helper-rm key-check rm run"
            ).split()
        )
        assert starter.engine.called("backup")[-1][5] == old
        assert len(starter.backups()) == 1
        assert starter.saved()["image"] == starter.image
        assert starter.engine.state()["containers"]["sartor"]["image"] == starter.image
        assert copy.read_bytes() == starter.kind.script.read_bytes()

    def test_an_update_whose_old_image_and_data_are_gone(self, starter):
        """The image is only lent for its `tar`, and with no data there is nothing to back up."""
        starter.with_data("one", image="sartor:gone")
        starter.engine.set(images=[])
        done = starter.run(answers="y\n")
        assert done.returncode == 0, done.stdout
        assert starter.engine.called("backup")[-1][5] == starter.image
        starter.run("stop")
        starter.engine.lose_volume()
        starter.settings(port=starter.port, image="sartor:gone", mode="demo")
        before = len(starter.engine.steps())
        done = starter.run(answers="y\n")
        assert done.returncode == 0, done.stdout
        assert "backup" not in starter.engine.steps()[before:]
        assert "volume-create" in starter.engine.steps()[before:]

    def test_the_update_command_backs_up_and_asks_nothing(self, starter):
        starter.with_data("one", status="running")
        done = starter.run("update")
        assert done.returncode == 0, done.stdout
        assert said(done) == ["backup-start", "backup-done", "starting", "ready"]
        assert starter.engine.steps().count("run") == 1
        assert len(starter.backups()) == 1

    def test_a_backup_is_a_dated_file_without_the_key(self, starter):
        starter.with_data("one", status="running")
        done = starter.run("backup")
        assert done.returncode == 0, done.stdout
        assert said(done) == ["backup-start", "backup-done", "starting", "ready"]
        (made,) = starter.backups()
        assert re.fullmatch(r"sartor-backup-\d{4}-\d\d-\d\d-\d{6}\.tar", made.name)
        assert str(made) in done.stdout or made.as_posix() in done.stdout
        with tarfile.open(made) as tar:
            names = tar.getnames()
        assert "./db/resume.sqlite" in names and "./.api_key" not in names
        # From inside the folder: an engine can read the colon of a full path as something else.
        assert starter.engine.called("copy-out")[0][2] == f"./{made.name}.partial"
        # An app that did not run is not started.
        starter.run("stop")
        before = len(starter.engine.steps())
        done = starter.run("backup")
        assert (done.returncode, said(done)) == (0, ["backup-start", "backup-done"])
        assert not {"stop", "rm", "run"} & set(starter.engine.steps()[before:])
        assert len(starter.backups()) == 2

    def test_a_backup_never_takes_the_place_of_another(self, starter):
        """Two in one second have one name. A restore could so lose the very file it was given."""
        starter.with_data("one")
        folder = starter.engine.documents / "Sartor backups"
        folder.mkdir()
        now = datetime.now()
        names = [f"{now + timedelta(seconds=n):%Y-%m-%d-%H%M%S}" for n in range(8)]
        taken = [folder / f"sartor-backup-{name}.tar" for name in names]
        for file in taken:
            file.write_text("an earlier one", "ascii")
        done = starter.run("backup")
        assert done.returncode == 0, done.stdout
        assert {file.read_bytes() for file in taken} == {b"an earlier one"}
        (made,) = set(starter.backups()) - set(taken)
        assert made.name in done.stdout

    def test_nothing_to_back_up(self, starter):
        ended(starter.run("backup"), "backup-nothing")
        assert set(starter.engine.steps()) == {"info", "container-inspect", "volume-inspect"}

    @pytest.mark.parametrize(
        ("step", "code"), [("copy-out", 125), ("copy-out", 0), (EMPTY_COPY, 0)]
    )
    def test_a_backup_that_was_not_copied_out(self, starter, step, code):
        """With 0 the engine says it is done, and there is no file."""
        starter.with_data("one", status="running")
        starter.engine.fail(step, code=code, words="no room here")
        done = starter.run("backup")
        assert "backup-failed" in said(done)
        assert ("The backup was not made: no room here" in done.stdout) == (code == 125)
        assert "backup-done" not in said(done)
        assert (done.returncode, said(done)[-1]) == (21, "ready")
        assert starter.backups() == []
        assert starter.engine.steps().count("helper-rm") == 2

    def test_a_restore_puts_everything_back_but_the_key(self, starter):
        starter.with_data("one")
        starter.run("backup")
        (made,) = starter.backups()
        starter.with_data("two", status="running")
        (starter.engine.volume / "new.txt").write_text("not in the backup", "utf-8")
        before = len(starter.engine.steps())
        # By its name alone, from the backup folder.
        done = starter.run("restore", made.name, answers=f"yes\n{SECRET}\n")
        assert done.returncode == 0, done.stdout
        assert (
            said(done)
            == (
                "restore-ask backup-start backup-done restore-done restore-key key-ask key-saved"
                " starting ready"
            ).split()
        )
        assert (
            starter.engine.steps()[before:]
            == (
                "info container-inspect volume-inspect image-inspect image-inspect stop"
                " helper-rm backup copy-out helper-rm"
                " helper-rm restore-create copy-in restore helper-rm key-check save-key rm run"
            ).split()
        )
        assert starter.engine.called("copy-in")[0][1] == f"./{made.name}"
        assert starter.data() == "one"
        assert not (starter.engine.volume / "new.txt").exists()
        (safe,) = set(starter.backups()) - {made}
        with tarfile.open(safe) as tar:
            assert "./new.txt" in tar.getnames()

    @pytest.mark.parametrize("answer", ["y", ""])
    def test_a_restore_needs_the_whole_word(self, starter, answer):
        starter.with_data("one", status="running")
        file = starter.engine.root / "some.tar"
        file.write_bytes(b"x")
        ended(starter.run("restore", file.as_posix(), answers=f"{answer}\n"), "restore-no")
        assert set(starter.engine.steps()) == {"info", "container-inspect", "volume-inspect"}

    def test_a_restore_without_a_file(self, starter):
        done = starter.run("restore", "no", "such.tar")  # a space, without quotes
        ended(done, "restore-missing")
        assert "no such.tar" in done.stdout
        assert starter.run("restore").returncode == 2
        assert starter.run("backup", "here").returncode == 2
        assert starter.engine.steps() == []

    def test_a_file_that_is_no_backup_changes_nothing(self, starter):
        starter.with_data("one", status="running")
        file = starter.engine.root / "some.tar"
        with tarfile.open(file, "w") as tar:
            tar.add(starter.engine.home / "settings.txt", arcname="./settings.txt")
        done = starter.run("restore", file.as_posix(), answers="yes\n")
        assert (
            "could not be restored: tar: ./db/resume.sqlite: Not found in archive\n" in done.stdout
        )
        assert said(done)[-3:] == ["restore-bad", "starting", "ready"]
        assert done.returncode == 22
        assert starter.data() == "one"
        assert (starter.engine.volume / ".api_key").exists()

    def test_a_restore_that_stops_partway_does_not_start_the_app(self, starter):
        starter.with_data("one", status="running")
        file = starter.engine.root / "some.tar"
        file.write_bytes(b"x")
        starter.engine.fail("restore", code=2, words="tar: no room")
        done = starter.run("restore", file.as_posix(), answers="yes\n")
        ended(done, "restore-half")
        (safe,) = starter.backups()
        assert safe.name in done.stdout.splitlines()[-1]
        assert "run" not in starter.engine.steps()

    def test_a_restore_on_a_new_computer_from_the_menu(self, starter):
        """No data there: nothing to ask, and nothing to back up. The path has a space in it."""
        starter.with_data("one")
        starter.run("backup")
        (made,) = starter.backups()
        starter.engine.lose_volume()
        starter.engine.set(images=[])
        starter.settings(port=starter.port, mode="demo")
        starter.engine.fail("pull", words="no network")  # the start that comes before the menu
        before = len(starter.engine.steps())
        done = starter.run("menu", answers=f'restore "{made.as_posix()}"\n\n')
        words = ["image-get", "restore-done", "demo", "starting", "ready", "menu-ask"]
        assert said(done)[-6:] == words, done.stdout
        assert "backup" not in starter.engine.steps()[before:]
        assert starter.data() == "one"
        assert starter.saved()["image"] == starter.image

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
        commands = set(re.findall(r"(?m)^\| `([a-z]+)", rows))
        assert commands == {*"menu stop key backup restore update help".split()}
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
