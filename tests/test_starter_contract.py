"""The starters' contract page, and the stand-in engine their tests use (item 145).

The starters themselves have their own tests. Here: the page can be read as data and keeps its own
rules; its calls reach a program intact from each shell; its two `tar` commands do what it says when
a real shell runs them; and the stand-in refuses what a real engine would.
"""

# ruff: noqa: S603 - every program run here is one this file wrote, or the system's own shell
from __future__ import annotations

import json
import os
import re
import shutil
import socket
import subprocess
import tarfile
import urllib.error
import urllib.request
from collections.abc import Iterator
from pathlib import Path

import pytest

import instance
import save_key
from tests.starters import contract
from tests.starters.harness import APP_EXITS, HEALTHZ, SECRET, StandIn, cannot_run, posix_shell

IMAGE = "ghcr.io/take-tempo-public/sartor:1.1.0-alpha.1"
SHELL = "powershell" if os.name == "nt" else "sh"


@pytest.fixture
def engine(tmp_path: Path) -> Iterator[StandIn]:
    stand_in = StandIn(tmp_path)
    yield stand_in
    stand_in.close()


def call(
    engine: StandIn, step: str, *, cwd: Path | None = None, stdin: bytes = b"", **fields: str
) -> subprocess.CompletedProcess[bytes]:
    """One call of the page, made as a starter makes it."""
    program = engine.cmd_program if os.name == "nt" else engine.sh_program
    if "{image}" in " ".join(contract.calls()[step]):
        fields.setdefault("image", IMAGE)
    return subprocess.run(
        [str(program), *contract.fill(step, **fields)],
        input=stdin,
        capture_output=True,
        cwd=cwd,
        env=engine.env(SHELL),
        timeout=60,
        check=False,
    )


def ok(engine: StandIn, step: str, **kwargs: object) -> str:
    done = call(engine, step, **kwargs)  # type: ignore[arg-type]
    assert done.returncode == 0, (step, done.stderr)
    return done.stdout.decode()


def free_port() -> str:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return str(sock.getsockname()[1])


# --- the page -------------------------------------------------------------------------


class TestThePage:
    def test_every_word_a_starter_prints_is_plain_ascii(self):
        assert [i for i, m in contract.messages().items() if not m.words.isascii()] == []

    def test_no_engine_argument_holds_a_double_quote(self):
        """Windows PowerShell 5.1 loses them on the way to a program."""
        assert [s for s, args in contract.calls().items() if '"' in " ".join(args)] == []

    def test_every_id_the_text_uses_is_in_a_table(self):
        """The steps name calls and messages by id, so a renamed row must not leave one behind."""
        text = contract.PAGE.read_text(encoding="utf-8").partition("\n## The steps\n")[2]
        text = text.partition("\n## Engine calls\n")[0]
        ids = {*contract.calls(), *contract.messages()}
        other = {"sartor", "port", "image", "mode", "key", "podman", "docker", "yes", "localhost"}
        used = set(re.findall(r"`([a-z]+(?:-[a-z]+)*)`", text)) - other
        assert used - ids == set()
        assert len(used) > 25  # the pattern still finds them

    def test_the_exit_codes_keep_clear_of_the_ones_with_another_meaning(self):
        """1 is anything unforeseen, 2 a wrong command, and 125 and above are the engine's own."""
        codes = [m.exit_code for m in contract.messages().values() if m.exit_code is not None]
        assert codes
        assert [code for code in codes if not 10 <= code < 100] == []

    def test_the_names_it_shares_with_the_app_are_the_apps(self):
        text = contract.PAGE.read_text(encoding="utf-8")
        assert f'`"app"` equal to `"{instance.APP_NAME}"`' in text
        assert f"--exclude=./{instance.INSTANCE_FILE}" in contract.calls()["backup"]
        assert f"On {save_key.NOT_A_KEY} it was not a key" in text


# --- the calls, through the shells the starters are written for -------------------------


def _powershell() -> str | None:
    """Windows PowerShell 5.1. `pwsh` quotes arguments differently, so it does not stand in."""
    return shutil.which("powershell") if os.name == "nt" else None


@pytest.mark.parametrize("shell", ["powershell", "sh"])
def test_every_call_reaches_a_program_as_the_page_writes_it(engine, tmp_path, shell):
    program = _powershell() if shell == "powershell" else posix_shell()
    if program is None:
        if shell == SHELL:
            cannot_run(f"no {shell} on this system")
        pytest.skip(f"no {shell} on this system")
    engine.set(only_record=True)
    fields = {"image": IMAGE, "port": "5001", "file": "./sartor backup (1).tar"}
    lines = []
    for step in contract.calls():
        args = ["'" + a.replace("'", "''") + "'" for a in contract.fill(step, **fields)]
        if shell == "sh":
            args = ["'" + a.replace("'", "'\"'\"'") + "'" for a in contract.fill(step, **fields)]
        call_it = "& $env:SARTOR_STARTER_ENGINE" if shell == "powershell" else '"$ENGINE"'
        lines.append(f"{call_it} {' '.join(args)}")
    script = tmp_path / ("calls.ps1" if shell == "powershell" else "calls.sh")
    start = "" if shell == "powershell" else "ENGINE=$SARTOR_STARTER_ENGINE\n"
    script.write_text(start + "\n".join(lines) + "\n", encoding="ascii", newline="\n")
    how = ["-NoProfile", "-ExecutionPolicy", "Bypass", "-File"] if shell == "powershell" else []
    done = subprocess.run(
        [program, *how, str(script)],
        capture_output=True,
        env=engine.env(shell),
        timeout=120,
        check=False,
    )
    assert done.returncode == 0, done.stderr
    assert engine.steps() == list(contract.calls())
    assert [c["argv"] for c in engine.calls()] == [
        contract.fill(step, **fields) for step in contract.calls()
    ]
    assert not engine.trapped()


# --- the two tar commands, for real -----------------------------------------------------


@pytest.fixture
def in_a_real_shell(tmp_path: Path):
    """Run one command of the page with `/data` and `/tmp` as folders here."""
    sh = posix_shell()
    if sh is None:
        cannot_run("no sh on this system")

    # Git's own tools before Windows' `tar` and `find`, which are other programs.
    # A file, not `-c`: Git Bash misreads a double quote in its own arguments (item 157).
    (tmp_path / "run.sh").write_text('"$@"', encoding="ascii")
    path = os.pathsep.join([str(Path(sh).parent), os.environ["PATH"]])

    def run(command: list[str]) -> subprocess.CompletedProcess[bytes]:
        def here(text: str) -> str:
            return text.replace("/tmp/", "tmp/").replace("/data", "data")

        return subprocess.run(
            [sh, "run.sh", *map(here, command)],
            capture_output=True,
            cwd=tmp_path,
            env={**os.environ, "PATH": path},
            timeout=60,
            check=False,
        )

    version = run(["tar", "--version"])
    assert version.returncode == 0, version.stderr  # a broken shell is not a missing GNU tar
    if b"GNU tar" not in version.stdout:
        pytest.skip("the image has GNU tar; this system does not")
    (tmp_path / "tmp").mkdir()
    (tmp_path / "data" / "db").mkdir(parents=True)
    (tmp_path / "data" / "db" / "resume.sqlite").write_text("one", "utf-8")
    (tmp_path / "data" / "configs").mkdir()
    (tmp_path / "data" / "configs" / ".api_key").write_text("someone's own file", "utf-8")
    (tmp_path / "data" / ".api_key").write_text(SECRET, "utf-8")
    (tmp_path / "data" / instance.INSTANCE_FILE).write_text("{}", "utf-8")
    return run


def _after_image(step: str) -> list[str]:
    args = contract.fill(step, image=IMAGE)
    return args[args.index(IMAGE) + 1 :]


def test_the_backup_holds_the_data_but_not_the_key(in_a_real_shell, tmp_path):
    done = in_a_real_shell(_after_image("backup"))
    assert done.returncode == 0, done.stderr
    with tarfile.open(tmp_path / "tmp" / "sartor-backup.tar") as tar:
        names = set(tar.getnames())
    assert "./db/resume.sqlite" in names
    assert "./.api_key" not in names
    assert f"./{instance.INSTANCE_FILE}" not in names
    assert "./configs/.api_key" in names  # only the two files at the top are left out


def test_a_restore_replaces_everything(in_a_real_shell, tmp_path):
    assert in_a_real_shell(_after_image("backup")).returncode == 0
    (tmp_path / "tmp" / "sartor-backup.tar").rename(tmp_path / "tmp" / "sartor-restore.tar")
    (tmp_path / "data" / "db" / "resume.sqlite").write_text("two", "utf-8")
    (tmp_path / "data" / "db" / "resume.sqlite-wal").write_text("two's log", "utf-8")
    done = in_a_real_shell(_after_image("restore-create"))
    assert done.returncode == 0, done.stderr
    left = {p.relative_to(tmp_path / "data").as_posix() for p in (tmp_path / "data").rglob("*.*")}
    assert left == {"db/resume.sqlite", "configs/.api_key"}
    assert (tmp_path / "data" / "db" / "resume.sqlite").read_text("utf-8") == "one"


@pytest.mark.parametrize("whole", [True, False])
def test_a_key_in_a_backup_is_not_put_back(in_a_real_shell, tmp_path, whole):
    """A file from someone else could bring a key of theirs, and the starter would not ask."""
    with tarfile.open(tmp_path / "tmp" / "sartor-restore.tar", "w") as tar:
        tar.add(tmp_path / "data", arcname=".")
        assert "./.api_key" in tar.getnames()
        if not whole:  # it lists well, and cannot be unpacked to the end
            broken = tarfile.TarInfo("./link")
            broken.type, broken.linkname = tarfile.LNKTYPE, "./not there"
            tar.addfile(broken)
    done = in_a_real_shell(_after_image("restore-create"))
    # Never 3, which says that nothing was changed.
    assert done.returncode == (0 if whole else 4), done.stderr
    assert (tmp_path / "data" / "db" / "resume.sqlite").exists()
    assert not (tmp_path / "data" / ".api_key").exists()
    assert not (tmp_path / "data" / instance.INSTANCE_FILE).exists()


@pytest.mark.parametrize("damage", ["cut short", "not a backup"])
def test_a_bad_file_changes_nothing(in_a_real_shell, tmp_path, damage):
    (tmp_path / "data" / "large.bin").write_bytes(os.urandom(200_000))
    target = tmp_path / "tmp" / "sartor-restore.tar"
    if damage == "cut short":
        assert in_a_real_shell(_after_image("backup")).returncode == 0
        whole = (tmp_path / "tmp" / "sartor-backup.tar").read_bytes()
        target.write_bytes(whole[: len(whole) - 100_000])
    else:
        with tarfile.open(target, "w") as tar:
            tar.add(tmp_path / "data" / "large.bin", arcname="./large.bin")
    before = sorted(p.as_posix() for p in (tmp_path / "data").rglob("*"))
    done = in_a_real_shell(_after_image("restore-create"))
    assert (done.returncode, b"tar: " in done.stderr) == (3, True)
    assert sorted(p.as_posix() for p in (tmp_path / "data").rglob("*")) == before


# --- the stand-in -------------------------------------------------------------------------


class TestTheStandIn:
    def test_a_whole_life(self, engine, tmp_path):
        """Install, key, start, backup, restore: each step works in the page's order."""
        port = free_port()
        ok(engine, "info")
        assert call(engine, "container-inspect").returncode != 0
        assert call(engine, "image-inspect").returncode != 0
        ok(engine, "pull")
        assert call(engine, "volume-inspect").returncode != 0
        ok(engine, "volume-create")
        assert call(engine, "key-check").returncode == 1
        assert call(engine, "save-key", stdin=b"two words\r\n").returncode == save_key.NOT_A_KEY
        ok(engine, "save-key", stdin=SECRET.encode() + b"\r\n")
        ok(engine, "key-check")
        ok(engine, "run", port=port)
        assert ok(engine, "container-inspect").startswith("running/map[app.sartor.starter:1 ")
        with urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5) as answer:
            assert json.load(answer)["app"] == instance.APP_NAME
        assert b"running" in call(engine, "backup").stderr  # the app must be stopped first
        ok(engine, "stop")
        with pytest.raises(OSError):
            urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5)
        call(engine, "helper-rm")
        ok(engine, "backup")
        ok(engine, "copy-out", cwd=tmp_path, file="./made.tar")
        ok(engine, "helper-rm")
        (engine.volume / "db" / "resume.sqlite").write_text("changed", "utf-8")
        ok(engine, "restore-create")
        ok(engine, "copy-in", cwd=tmp_path, file="./made.tar")
        ok(engine, "restore")
        assert (engine.volume / "db" / "resume.sqlite").read_text("utf-8") != "changed"
        assert call(engine, "key-check").returncode == 1  # the key was not in the backup
        ok(engine, "rm")
        ok(engine, "run-demo", port=port)
        assert engine.state()["containers"]["sartor"]["demo"] is True
        assert engine.secret_seen_in() == []

    def test_every_step_can_be_told_to_fail_and_then_recovers(self, engine):
        for step in contract.calls():
            engine.fail(step, code=42, words=f"no {step} today")
            fields = {
                name: value
                for name, value in (("port", "1"), ("file", "./x"))
                if "{" + name + "}" in " ".join(contract.calls()[step])
            }
            done = call(engine, step, **fields)
            assert (done.returncode, done.stderr.decode().strip()) == (42, f"no {step} today")
        ok(engine, "info")
        with pytest.raises(AssertionError):
            engine.fail("no-such-step")

    def test_a_call_the_page_does_not_list_is_refused_and_recorded(self, engine):
        program = engine.cmd_program if os.name == "nt" else engine.sh_program
        argv = ["run", "-d", "--name", "sartor", "-p", "0.0.0.0:5000:5000", IMAGE]
        done = subprocess.run([str(program), *argv], capture_output=True, timeout=60, check=False)
        assert done.returncode == 125
        assert engine.steps() == ["REFUSED"]
        assert engine.calls()[0]["argv"] == argv

    def test_the_virtual_machine_must_be_made_and_started(self, engine):
        engine.set(machine="none")
        assert call(engine, "info").returncode != 0
        assert call(engine, "pull").returncode != 0
        assert ok(engine, "machine-list").strip() == ""
        assert call(engine, "machine-start").returncode != 0
        ok(engine, "machine-init")
        assert ok(engine, "machine-list").strip() != ""
        assert call(engine, "info").returncode != 0
        ok(engine, "machine-start")
        ok(engine, "info")

    def test_an_app_can_stop_at_once_or_never_be_ready(self, engine):
        ok(engine, "pull")
        ok(engine, "volume-create")
        port = free_port()
        engine.fail(APP_EXITS)
        ok(engine, "run", port=port)
        assert ok(engine, "container-inspect").startswith("exited/")
        ok(engine, "rm")
        engine.fail(HEALTHZ)
        ok(engine, "run", port=port)
        assert ok(engine, "container-inspect").startswith("running/")
        with pytest.raises(urllib.error.HTTPError):
            urllib.request.urlopen(f"http://127.0.0.1:{port}/healthz", timeout=5)

    def test_a_taken_port_is_refused(self, engine):
        ok(engine, "pull")
        ok(engine, "volume-create")
        with socket.socket() as other:
            other.bind(("127.0.0.1", 0))
            other.listen()
            done = call(engine, "run", port=str(other.getsockname()[1]))
        assert done.returncode == 126
        assert call(engine, "container-inspect").returncode != 0

    def test_a_key_in_an_argument_or_a_setting_is_noticed(self, engine):
        program = engine.cmd_program if os.name == "nt" else engine.sh_program
        subprocess.run([str(program), "info", SECRET], capture_output=True, check=False)
        env = {**os.environ, "SOME_SETTING": SECRET}
        subprocess.run([str(program), "info"], env=env, capture_output=True, check=False)
        assert engine.secret_seen_in() == ["environment of info", "engine/calls.jsonl"]

    @pytest.mark.parametrize("name", ["podman", "docker"])
    def test_a_search_of_the_path_meets_a_trap_unless_the_test_puts_an_engine_there(
        self, engine, name
    ):
        env = engine.env(SHELL, engine="")
        assert "SARTOR_STARTER_ENGINE" not in env
        found = shutil.which(name, path=env["PATH"])
        assert found is not None
        assert subprocess.run([found, "info"], env=env, check=False).returncode == 97
        assert engine.trapped()
        engine.put_on_path(name)
        assert subprocess.run([found, "info"], env=env, check=False).returncode == 0
        assert engine.steps() == ["info"]
